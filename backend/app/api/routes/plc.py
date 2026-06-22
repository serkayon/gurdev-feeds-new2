# PLC monitoring and machine control routes.

from datetime import timedelta

from ..blueprint_compat import Blueprint, jsonify, request
from sqlalchemy import select

from ..common import db_session, dt, dt_machine, error, serialize_batch
from app.models.plc import PLCBatchData, PLCProcessData, PLCRawData, PLCRawMonitoring1Hr
from app.services.plc.monitoring import (
    RAW_MONITORING_ZERO_FILTER,
    serialize_raw_monitoring_row,
)
from app.models.production import ProductionBatch
from app.services.material_row_helpers import batch_material_rows
from ...services.plc.state import (
    get_or_create_machine_state,
    set_machine_running)
from ...services.production_runtime import (
    RUN_STATUS_COMPLETED,
    RUN_STATUS_RUNNING,
    RUN_STATUS_STOPPED,
    normalize_batch_count,
    sync_active_batch_progress)
from ...services.stock import collect_rm_shortages, format_rm_shortage_message
from ...utils.timezone import utc_now

plc_bp = Blueprint("plc", __name__, url_prefix="/api/plc")

PLC_STATUS_RUNNING = 100
PLC_STATUS_STOPPED = 0
MACHINE_DATA_IDLE_MINUTES = 5


def _serialize_batch_row(row: PLCBatchData | None) -> dict:
    """Serialize batch row."""
    batch_status = row.batch_status if row else None
    return {
        "id": row.id if row else None,
        "batch_id": row.batch_id if row else None,
        "batch_status": batch_status,
        "is_running": batch_status == PLC_STATUS_RUNNING,
        "batch_switch": row.batch_switch if row else None,
        "batch_product": row.batch_product if row else None,
        "set_batch": row.set_batch if row else None,
        "current_batch": row.current_batch if row else None,
        "recorded_at": dt_machine(row.recorded_at) if row else None,
    }


def _serialize_process_row(row: PLCProcessData | None) -> dict:
    """Serialize process row."""
    process_status = row.process_status if row else None
    return {
        "id": row.id if row else None,
        "batch_id": row.batch_id if row else None,
        "process_status": process_status,
        "is_running": process_status == PLC_STATUS_RUNNING,
        "process_switch": row.process_switch if row else None,
        "process_product": row.process_product if row else None,
        "bag_count": row.bag_count if row else None,
        "conditioner_temp": row.conditioner_temp if row else None,
        "bagging_temp": row.bagging_temp if row else None,
        "cooler_room_temp": row.cooler_room_temp if row else None,
        "ambient_temp": row.ambient_temp if row else None,
        "room_temp": row.room_temp if row else None,
        "humidity": row.humidity if row else None,
        "pressure_before": row.pressure_before if row else None,
        "pressure_after": row.pressure_after if row else None,
        "motor_speed": row.motor_speed if row else None,
        "motor_current": row.motor_current if row else None,
        "pellet_feeder_speed": row.pellet_feeder_speed if row else None,
        "pellet_motor_load": row.pellet_motor_load if row else None,
        "alarm_timer": row.alarm_timer if row else None,
        "process_activation_hmi": row.process_activation_hmi if row else None,
        "recorded_at": dt_machine(row.recorded_at) if row else None,
    }


def _active_batch_payload(db, machine_state) -> dict | None:
    """Active batch payload."""
    if not machine_state.active_batch_id:
        return None

    batch = (
        db.execute(
            select(ProductionBatch).where(
                ProductionBatch.id == machine_state.active_batch_id)
        )
        .scalars()
        .one_or_none()
    )
    if not batch:
        return None

    has_report = any(
        getattr(batch, field, None) is not None
        for field in (
            "protein",
            "fat",
            "fiber",
            "ash",
            "calcium",
            "phosphorus",
            "salt",
            "hm_retention",
            "mixer_moisture",
            "conditioner_moisture",
            "moisture_addition",
            "final_feed_moisture",
            "water_activity",
            "hardness",
            "pellet_diameter",
            "fines",
        )
    )
    payload = serialize_batch(
        batch,
        has_report=has_report,
        is_active=bool(machine_state.is_running and machine_state.active_batch_id == batch.id))
    payload["materials"] = [
        {
            "id": row.id,
            "rm_name": row.rm_name,
            "quantity": row.quantity,
            "total_quantity": row.total_quantity,
        }
        for row in batch_material_rows(batch)
    ]
    return payload


def _machine_status_payload(
    db,
    machine_state,
    latest_batch: PLCBatchData | None,
    latest_process: PLCProcessData | None,
    active_batch: dict | None,
) -> dict:
    """Machine status payload."""
    machine_data = _machine_data_payload(db)
    batch_status = latest_batch.batch_status if latest_batch else None
    process_status = latest_process.process_status if latest_process else None
    return {
        "is_running": machine_data["is_running"],
        "machine": machine_data,
        "batch_is_running": batch_status == PLC_STATUS_RUNNING,
        "process_is_running": process_status == PLC_STATUS_RUNNING,
        "batch_status": batch_status,
        "process_status": process_status,
        "status": process_status if process_status is not None else PLC_STATUS_STOPPED,
        "process_product": latest_process.process_product if latest_process else None,
        "active_batch_id": machine_state.active_batch_id,
        "active_batch": active_batch,
        "idle_timeout_minutes": MACHINE_DATA_IDLE_MINUTES,
        "updated_at": dt(machine_state.updated_at),
        "last_snapshot_at": machine_data["last_raw_at"],
        "last_process_at": dt_machine(latest_process.recorded_at) if latest_process else None,
    }


def _latest_batch_row(db) -> PLCBatchData | None:
    """Latest batch row."""
    return db.execute(
        select(PLCBatchData).order_by(PLCBatchData.recorded_at.desc()).limit(1)
    ).scalars().one_or_none()


def _latest_process_row(db) -> PLCProcessData | None:
    """Latest process row."""
    return db.execute(
        select(PLCProcessData).order_by(PLCProcessData.recorded_at.desc()).limit(1)
    ).scalars().one_or_none()


def _latest_raw_row(db) -> PLCRawData | None:
    """Latest raw row."""
    return db.execute(
        select(PLCRawData).order_by(PLCRawData.inserted_at.desc()).limit(1)
    ).scalars().one_or_none()


def _machine_data_payload(db) -> dict:
    """Machine data payload."""
    latest_raw = _latest_raw_row(db)
    last_raw_at = None
    if latest_raw is not None:
        # Use server insert time for idle detection; recorded_at is machine time from EMQX JSON.
        last_raw_at = latest_raw.inserted_at

    is_running = False
    if last_raw_at is not None:
        is_running = (utc_now() - last_raw_at) <= timedelta(
            minutes=MACHINE_DATA_IDLE_MINUTES
        )

    return {
        "is_running": is_running,
        "last_raw_at": dt(last_raw_at) if last_raw_at else None,
        "idle_timeout_minutes": MACHINE_DATA_IDLE_MINUTES,
    }


@plc_bp.get("/latest")
def plc_latest():
    """Plc latest."""
    with db_session() as db:
        latest_batch = _latest_batch_row(db)
        latest_process = _latest_process_row(db)
        return jsonify(
            {
                "batch": _serialize_batch_row(latest_batch),
                "process": _serialize_process_row(latest_process),
                "machine": _machine_data_payload(db),
            }
        )


@plc_bp.get("/history")
def plc_history():
    """Plc history."""
    try:
        minutes = int(request.args.get("minutes", 60))
    except ValueError:
        return error("minutes must be an integer")

    if minutes <= 0:
        return error("minutes must be greater than 0")

    with db_session() as db:
        if minutes == 60:
            rows = (
                db.execute(
                    select(PLCRawMonitoring1Hr).order_by(
                        PLCRawMonitoring1Hr.inserted_at.asc()
                    )
                )
                .scalars()
                .all()
            )
        else:
            since = utc_now() - timedelta(minutes=minutes)
            rows = (
                db.execute(
                    select(PLCRawData)
                    .where(
                        PLCRawData.inserted_at >= since,
                        RAW_MONITORING_ZERO_FILTER,
                    )
                    .order_by(PLCRawData.inserted_at.asc())
                )
                .scalars()
                .all()
            )

    return jsonify([serialize_raw_monitoring_row(row) for row in rows])


@plc_bp.get("/machine/status")
def machine_status():
    """Machine status."""
    with db_session() as db:
        machine_state = get_or_create_machine_state(db)
        sync_active_batch_progress(db, machine_state=machine_state)
        latest_batch = _latest_batch_row(db)
        latest_process = _latest_process_row(db)
        active_batch = _active_batch_payload(db, machine_state)
        return jsonify(
            _machine_status_payload(
                db,
                machine_state,
                latest_batch,
                latest_process,
                active_batch,
            )
        )


@plc_bp.post("/machine/start")
def machine_start():
    """Machine start."""
    payload = request.get_json(silent=True) or {}
    batch_id_raw = payload.get("batch_id")
    batch_id: int | None = None
    if batch_id_raw not in (None, ""):
        try:
            batch_id = int(batch_id_raw)
        except (TypeError, ValueError):
            return error("batch_id must be an integer")

    with db_session() as db:
        machine_state = get_or_create_machine_state(db)
        sync_active_batch_progress(db, machine_state=machine_state)

        if batch_id is not None:
            if machine_state.active_batch_id and machine_state.active_batch_id != batch_id:
                return error("Another batch is already active. Stop it before starting a new one.")
            batch = (
                db.execute(
                    select(ProductionBatch).where(
                        ProductionBatch.id == batch_id)
                )
                .scalars()
                .one_or_none()
            )
            if batch is None:
                return error("Batch not found", 404)

            batch_status = (batch.hmi_status or "").lower()
            if batch_status in {RUN_STATUS_COMPLETED, RUN_STATUS_STOPPED}:
                return error("Stopped/completed batches cannot be restarted. Create a new batch.")

            planned_count = normalize_batch_count(batch.batch_size)
            if planned_count <= 0:
                return error("Batch count is invalid for this batch.")

            duration = float(batch.hmi_duration_seconds or 0)
            if duration <= 0:
                return error("Duration per count is missing for this batch.")

            completed_count = max(0, int(batch.hmi_completed_count or 0))
            if completed_count > 0:
                return error("Partially run batches cannot be restarted. Create a new batch.")

            material_rows = batch_material_rows(batch)
            shortages = collect_rm_shortages(
                db=db,
                date=batch.date,
                materials=[
                    {"rm_name": row.rm_name, "quantity": row.quantity}
                    for row in material_rows
                ],
                batch_run_count=planned_count)
            if shortages:
                batch.rm_shortage_flag = True
                batch.rm_shortage_detail = format_rm_shortage_message(
                    shortages,
                    heading=(
                        "Batch is running but projected raw material is insufficient "
                        f"for assigned count ({planned_count})"
                    ))
            else:
                batch.rm_shortage_flag = False
                batch.rm_shortage_detail = None

            if batch.hmi_started_at is None:
                batch.hmi_started_at = utc_now()
            batch.hmi_status = RUN_STATUS_RUNNING
            batch.hmi_completed_at = None
            batch.last_modified_at = utc_now()

        machine_state = set_machine_running(
            db,
            running=True,
            active_batch_id=batch_id if batch_id is not None else machine_state.active_batch_id)
        sync_active_batch_progress(db, machine_state=machine_state)
        latest_batch = _latest_batch_row(db)
        latest_process = _latest_process_row(db)
        active_batch = _active_batch_payload(db, machine_state)
        return jsonify(
            _machine_status_payload(
                db,
                machine_state,
                latest_batch,
                latest_process,
                active_batch,
            )
        )


@plc_bp.post("/machine/stop")
def machine_stop():
    """Machine stop."""
    with db_session() as db:
        machine_state = get_or_create_machine_state(db)
        sync_active_batch_progress(db, machine_state=machine_state)
        if machine_state.active_batch_id:
            active_batch = db.get(ProductionBatch, machine_state.active_batch_id)
            if active_batch and (active_batch.hmi_status or "").lower() != RUN_STATUS_COMPLETED:
                now = utc_now()
                if active_batch.hmi_started_at is None:
                    active_batch.hmi_started_at = now
                active_batch.hmi_status = RUN_STATUS_STOPPED
                active_batch.hmi_completed_at = now
                active_batch.last_modified_at = now

        machine_state = set_machine_running(db, running=False, active_batch_id=None)
        latest_batch = _latest_batch_row(db)
        latest_process = _latest_process_row(db)
        return jsonify(
            _machine_status_payload(
                db,
                machine_state,
                latest_batch,
                latest_process,
                None,
            )
        )
