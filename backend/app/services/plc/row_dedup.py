# Skip duplicate plc_batch_data / plc_process_data rows when column values are unchanged.

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.plc import PLCBatchData, PLCProcessData

_last_batch_snapshot: tuple[Any, ...] | None = None
_last_process_snapshot: tuple[Any, ...] | None = None


# Internal helper: norm float.
def _norm_float(value: object) -> float | None:
    """Norm float."""
    if value in (None, ""):
        return None
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return None


# Internal helper: norm int.
def _norm_int(value: object) -> int | None:
    """Norm int."""
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


# Internal helper: norm str.
def _norm_str(value: object) -> str | None:
    """Norm str."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


# Internal helper: batch snapshot.
def _batch_snapshot(
    *,
    batch_id: object,
    batch_status: object,
    batch_switch: object,
    batch_product: object,
    set_batch: object,
    current_batch: object,
) -> tuple[Any, ...]:
    """Batch snapshot."""
    return (
        _norm_int(batch_id),
        _norm_int(batch_status),
        _norm_float(batch_switch),
        _norm_float(batch_product),
        _norm_float(set_batch),
        _norm_float(current_batch),
    )


# Internal helper: process snapshot.
def _process_snapshot(
    *,
    batch_id: object,
    process_status: object,
    process_switch: object,
    process_product: object,
    bag_count: object,
    conditioner_temp: object,
    bagging_temp: object,
    cooler_room_temp: object,
    room_temp: object,
    humidity: object,
    pressure_before: object,
    pressure_after: object,
    motor_speed: object,
    motor_current: object,
    alarm_timer: object,
    process_activation_hmi: object,
) -> tuple[Any, ...]:
    """Process snapshot."""
    return (
        _norm_int(batch_id),
        _norm_int(process_status),
        _norm_float(process_switch),
        _norm_float(process_product),
        _norm_float(bag_count),
        _norm_float(conditioner_temp),
        _norm_float(bagging_temp),
        _norm_float(cooler_room_temp),
        _norm_float(room_temp),
        _norm_float(humidity),
        _norm_float(pressure_before),
        _norm_float(pressure_after),
        _norm_float(motor_speed),
        _norm_float(motor_current),
        _norm_float(alarm_timer),
        _norm_str(process_activation_hmi),
    )


# Internal helper: load last batch snapshot.
def _load_last_batch_snapshot(db: Session) -> tuple[Any, ...] | None:
    """Load last batch snapshot."""
    row = db.execute(
        select(PLCBatchData).order_by(PLCBatchData.id.desc()).limit(1)
    ).scalar_one_or_none()
    if row is None:
        return None
    return _batch_snapshot(
        batch_id=row.batch_id,
        batch_status=row.batch_status,
        batch_switch=row.batch_switch,
        batch_product=row.batch_product,
        set_batch=row.set_batch,
        current_batch=row.current_batch,
    )


# Internal helper: load last process snapshot.
def _load_last_process_snapshot(db: Session) -> tuple[Any, ...] | None:
    """Load last process snapshot."""
    row = db.execute(
        select(PLCProcessData).order_by(PLCProcessData.id.desc()).limit(1)
    ).scalar_one_or_none()
    if row is None:
        return None
    return _process_snapshot(
        batch_id=row.batch_id,
        process_status=row.process_status,
        process_switch=row.process_switch,
        process_product=row.process_product,
        bag_count=row.bag_count,
        conditioner_temp=row.conditioner_temp,
        bagging_temp=row.bagging_temp,
        cooler_room_temp=row.cooler_room_temp,
        room_temp=row.room_temp,
        humidity=row.humidity,
        pressure_before=row.pressure_before,
        pressure_after=row.pressure_after,
        motor_speed=row.motor_speed,
        motor_current=row.motor_current,
        alarm_timer=row.alarm_timer,
        process_activation_hmi=row.process_activation_hmi,
    )


# Return True when plc_batch_data column values differ from the last insert.
def batch_row_changed(db: Session, **kwargs: object) -> bool:
    """Batch row changed."""
    global _last_batch_snapshot

    snapshot = _batch_snapshot(**kwargs)
    if _last_batch_snapshot is None:
        _last_batch_snapshot = _load_last_batch_snapshot(db)

    return snapshot != _last_batch_snapshot


# Store the latest plc_batch_data snapshot after a successful insert.
def remember_batch_row(**kwargs: object) -> None:
    """Remember batch row."""
    global _last_batch_snapshot
    _last_batch_snapshot = _batch_snapshot(**kwargs)


# Return True when plc_process_data column values differ from the last insert.
def process_row_changed(db: Session, **kwargs: object) -> bool:
    """Process row changed."""
    global _last_process_snapshot

    snapshot = _process_snapshot(**kwargs)
    if _last_process_snapshot is None:
        _last_process_snapshot = _load_last_process_snapshot(db)

    return snapshot != _last_process_snapshot


# Store the latest plc_process_data snapshot after a successful insert.
def remember_process_row(**kwargs: object) -> None:
    """Remember process row."""
    global _last_process_snapshot
    _last_process_snapshot = _process_snapshot(**kwargs)
