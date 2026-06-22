# Decode EMQX raw integer sensor payloads into real decimal readings.
# Scale factors match demo-hmi/src/App.jsx SENSOR_SCALE (raw = display * scale).
# motor_speed is RPM and is stored/displayed without scaling.

from __future__ import annotations

SENSOR_SCALE: dict[str, float] = {
    "conditioner_temp": 10.0,
    "bagging_temp": 10.0,
    "cooler_room_temp": 10.0,
    "pressure_before": 10.0,
    "pressure_after": 10.0,
    "motor_current": 10.0,
    "room_temp": 10.0,
    "humidity": 10.0,
}

SCALED_SENSOR_FIELDS = frozenset(SENSOR_SCALE)


# Decode one scaled MQTT sensor integer into a display value.
def decode_sensor_value(field: str, raw_value: object) -> float | None:
    """Decode sensor value."""
    if raw_value in (None, ""):
        return None

    try:
        raw = float(raw_value)
    except (TypeError, ValueError):
        return None

    scale = SENSOR_SCALE.get(field)
    if scale is None or scale <= 0:
        return raw

    return round(raw / scale, 1)


# Decode all process sensor integers from one MQTT payload.
def decode_process_sensor_values(
    *,
    conditioner_temp: object = None,
    bagging_temp: object = None,
    cooler_room_temp: object = None,
    room_temp: object = None,
    humidity: object = None,
    pressure_before: object = None,
    pressure_after: object = None,
    motor_speed: object = None,
    motor_current: object = None,
) -> dict[str, float | None]:
    """Decode process sensor values."""
    return {
        "conditioner_temp": decode_sensor_value("conditioner_temp", conditioner_temp),
        "bagging_temp": decode_sensor_value("bagging_temp", bagging_temp),
        "cooler_room_temp": decode_sensor_value("cooler_room_temp", cooler_room_temp),
        "room_temp": decode_sensor_value("room_temp", room_temp),
        "humidity": decode_sensor_value("humidity", humidity),
        "pressure_before": decode_sensor_value("pressure_before", pressure_before),
        "pressure_after": decode_sensor_value("pressure_after", pressure_after),
        "motor_speed": decode_sensor_value("motor_speed", motor_speed),
        "motor_current": decode_sensor_value("motor_current", motor_current),
    }
