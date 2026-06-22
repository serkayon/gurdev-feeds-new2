# Sync PLC batch signals into production_batches and plc_batch_data.

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.config import Recipe
from app.models.plc import PLCBatchCurrent, PLCBatchData
from app.models.production import ProductionBatch
from app.services.id_codes import generate_batch_no
from app.services.plc.row_dedup import batch_row_changed, remember_batch_row
from app.services.plc.state import get_or_create_machine_state, set_machine_running
from app.services.production_runtime import RUN_STATUS_RUNNING, RUN_STATUS_STOPPED
from app.services.material_row_helpers import recipe_material_payload, set_batch_material_rows
from app.utils.timezone import utc_now

PLC_BATCH_STATUS_RUNNING = 100
PLC_BATCH_STATUS_STOPPED = 0


# Internal helper: as int.
def _as_int(value: object) -> int:
    """As int."""
    try:
        return int(float(value or 0))
    except (TypeError, ValueError):
        return 0


# Internal helper: as float.
def _as_float(value: object) -> float:
    """As float."""
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


# Internal helper: plc batch id.
def _plc_batch_id(batch_no: str | None) -> int:
    """Plc batch id."""
    return int(str(batch_no or "").strip())


# Internal helper: lookup recipe.
def _lookup_recipe(db: Session, recipe_pk: int) -> Recipe | None:
    """Lookup recipe."""
    if recipe_pk <= 0:
        return None
    return db.get(Recipe, recipe_pk)


# Internal helper: get active production batch.
def _get_active_production_batch(
    db: Session,
) -> ProductionBatch | None:
    """Get active production batch."""
    machine_state = get_or_create_machine_state(db)
    if not machine_state.active_batch_id:
        return None

    batch = db.get(ProductionBatch, machine_state.active_batch_id)
    if batch is None:
        return None

    if (batch.batch_status or "").lower() != RUN_STATUS_RUNNING:
        return None

    return batch


# Internal helper: insert plc batch data.
def _insert_plc_batch_data(
    db: Session,
    *,
    batch_id: int,
    batch_status: int,
    batch_switch: float | None,
    batch_product: float | None,
    set_batch: float | None,
    current_batch: float | None,
    recorded_at: datetime,
) -> PLCBatchData | None:
    """Insert plc batch data."""
    if not batch_row_changed(
        db,
        batch_id=batch_id,
        batch_status=batch_status,
        batch_switch=batch_switch,
        batch_product=batch_product,
        set_batch=set_batch,
        current_batch=current_batch,
    ):
        return None

    row = PLCBatchData(
        batch_id=batch_id,
        batch_status=batch_status,
        batch_switch=batch_switch,
        batch_product=batch_product,
        set_batch=set_batch,
        current_batch=current_batch,
        recorded_at=recorded_at,
        inserted_at=utc_now(),
    )
    db.add(row)
    db.flush()
    remember_batch_row(
        batch_id=batch_id,
        batch_status=batch_status,
        batch_switch=batch_switch,
        batch_product=batch_product,
        set_batch=set_batch,
        current_batch=current_batch,
    )
    return row


# Internal helper: start production batch.
def _start_production_batch(
    db: Session,
    *,
    batch_product: float | None,
    set_batch: float | None,
    current_batch: float | None,
    batch_switch: float | None,
    recorded_at: datetime,
) -> ProductionBatch:
    """Start production batch."""
    recipe_pk = _as_int(batch_product)
    recipe = _lookup_recipe(db, recipe_pk)
    batch_no = generate_batch_no(db, recorded_at)

    batch = ProductionBatch(
        batch_no=batch_no,
        date=recorded_at,
        recipe_id=recipe.recipe_id if recipe else None,
        recipe_name=recipe.name if recipe else None,
        batch_assigned=_as_float(set_batch),
        batch_utilized=_as_float(current_batch),
        batch_status=RUN_STATUS_RUNNING,
        batch_started_at=recorded_at,
        created_at=utc_now(),
    )

    if recipe is not None:
        set_batch_material_rows(batch, recipe_material_payload(recipe))

    db.add(batch)
    db.flush()

    set_machine_running(db, running=True, active_batch_id=batch.id)

    _insert_plc_batch_data(
        db,
        batch_id=_plc_batch_id(batch_no),
        batch_status=PLC_BATCH_STATUS_RUNNING,
        batch_switch=batch_switch,
        batch_product=batch_product,
        set_batch=set_batch,
        current_batch=current_batch,
        recorded_at=recorded_at,
    )

    return batch


# Internal helper: update running batch.
def _update_running_batch(
    db: Session,
    batch: ProductionBatch,
    *,
    batch_switch: float | None,
    batch_product: float | None,
    set_batch: float | None,
    current_batch: float | None,
    recorded_at: datetime,
) -> None:
    """Update running batch."""
    if set_batch is not None:
        batch.batch_assigned = _as_float(set_batch)
    if current_batch is not None:
        batch.batch_utilized = _as_float(current_batch)
    batch.last_modified_at = utc_now()

    _insert_plc_batch_data(
        db,
        batch_id=_plc_batch_id(batch.batch_no),
        batch_status=PLC_BATCH_STATUS_RUNNING,
        batch_switch=batch_switch,
        batch_product=batch_product,
        set_batch=set_batch,
        current_batch=current_batch,
        recorded_at=recorded_at,
    )


# Internal helper: stop production batch.
def _stop_production_batch(
    db: Session,
    batch: ProductionBatch,
    *,
    batch_switch: float | None,
    batch_product: float | None,
    set_batch: float | None,
    current_batch: float | None,
    recorded_at: datetime,
) -> None:
    """Stop production batch."""
    if current_batch is not None:
        batch.batch_utilized = _as_float(current_batch)
    batch.batch_status = RUN_STATUS_STOPPED
    batch.batch_completed_at = recorded_at
    batch.last_modified_at = utc_now()

    _insert_plc_batch_data(
        db,
        batch_id=_plc_batch_id(batch.batch_no),
        batch_status=PLC_BATCH_STATUS_STOPPED,
        batch_switch=batch_switch,
        batch_product=batch_product,
        set_batch=set_batch,
        current_batch=current_batch,
        recorded_at=recorded_at,
    )

    set_machine_running(db, running=False)


# Internal helper: load one current-batch view row by raw id.
def _load_batch_current_row(
    db: Session,
    raw_row_id: int,
) -> PLCBatchCurrent | None:
    """Load batch current row."""
    return db.execute(
        select(PLCBatchCurrent).where(PLCBatchCurrent.id == raw_row_id)
    ).scalar_one_or_none()


# Sync one current-batch view row into production_batches and plc_batch_data.
def process_plc_batch_row(
    db: Session,
    *,
    raw_row_id: int,
) -> str | None:
    """Process plc batch row from plc_batch_current view."""
    view_row = _load_batch_current_row(db, raw_row_id)
    if view_row is None:
        return None

    batch_switch = view_row.batch_switch
    batch_product = view_row.batch_product
    set_batch = view_row.set_batch
    current_batch = view_row.current_batch
    recorded_at = view_row.recorded_at
    switch = _as_int(batch_switch)
    active_batch = _get_active_production_batch(db)

    if switch == 1:
        if active_batch is None:
            _start_production_batch(
                db,
                batch_product=batch_product,
                set_batch=set_batch,
                current_batch=current_batch,
                batch_switch=batch_switch,
                recorded_at=recorded_at,
            )
            return "started"

        _update_running_batch(
            db,
            active_batch,
            batch_switch=batch_switch,
            batch_product=batch_product,
            set_batch=set_batch,
            current_batch=current_batch,
            recorded_at=recorded_at,
        )
        return "updated"

    if switch == 0 and active_batch is not None:
        _stop_production_batch(
            db,
            active_batch,
            batch_switch=batch_switch,
            batch_product=batch_product,
            set_batch=set_batch,
            current_batch=current_batch,
            recorded_at=recorded_at,
        )
        return "stopped"

    return None
