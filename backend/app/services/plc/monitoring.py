# Dashboard monitoring helpers — raw PLC rows with all-zero sensor payloads removed.

from __future__ import annotations

from sqlalchemy import text

from app.models.plc import PLCRawData
from app.services.plc.sensor_scale import SCALED_SENSOR_FIELDS, decode_sensor_value
from app.utils.timezone import APP_TIMEZONE, dt_iso
from database.views import RAW_MONITORING_ZERO_FILTER_SQL, create_database_views

RAW_MONITORING_ZERO_FILTER = text(RAW_MONITORING_ZERO_FILTER_SQL)


def ensure_plc_database_views() -> None:
    """Ensure all plc database views exist."""
    from app.config import get_settings
    from app.db import engine

    create_database_views(engine, get_settings().db_schema)


def ensure_plc_raw_monitoring_view() -> None:
    """Ensure plc raw monitoring view."""
    ensure_plc_database_views()


def _dt_machine(value) -> str | None:
    """Dt machine."""
    if value is None:
        return None
    return value.replace(tzinfo=APP_TIMEZONE).isoformat()


def _sensor_value(row, field: str):
    """Return a decoded sensor reading; raw table rows are scaled, view rows are not."""
    raw = getattr(row, field)
    if isinstance(row, PLCRawData) and field in SCALED_SENSOR_FIELDS:
        return decode_sensor_value(field, raw)
    return raw


def serialize_raw_monitoring_row(row) -> dict:
    """Serialize raw monitoring row."""
    conditioner_temp = _sensor_value(row, "conditioner_temp")
    bagging_temp = _sensor_value(row, "bagging_temp")
    room_temp = _sensor_value(row, "room_temp")
    humidity = _sensor_value(row, "humidity")
    pressure_before = _sensor_value(row, "pressure_before")
    pressure_after = _sensor_value(row, "pressure_after")
    motor_speed = _sensor_value(row, "motor_speed")
    motor_current = _sensor_value(row, "motor_current")

    return {
        "recorded_at": _dt_machine(row.recorded_at),
        "inserted_at": dt_iso(getattr(row, "inserted_at", None)),
        "process_product": row.process_product,
        "bag_count": row.bag_count,
        "conditioner_temp": conditioner_temp,
        "bagging_temp": bagging_temp,
        "ambient_temp": room_temp,
        "room_temp": room_temp,
        "humidity": humidity,
        "pressure_before": pressure_before,
        "pressure_after": pressure_after,
        "motor_speed": motor_speed,
        "motor_current": motor_current,
        "pellet_feeder_speed": motor_speed,
        "pellet_motor_load": motor_current,
        "alarm_timer": row.alarm_timer,
        "gateway_status": row.gateway_status,
    }
