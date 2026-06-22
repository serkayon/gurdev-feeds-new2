"""Decode PLC HMI date/time fields sent as hex-encoded integers."""

from __future__ import annotations

from datetime import datetime, timezone


def hmi_field_to_int(value: object) -> int | None:
    """Convert one HMI wire value to a calendar component.

    Single-byte fields (month/day/hour/minute/second) are stored as integers whose
    low byte formats to decimal digits in hex (e.g. wire 24 -> ``18`` -> day 18).
    Year uses two bytes (e.g. wire 8230 -> ``2026`` -> year 2026).
    """
    if value is None or value == "":
        return None
    try:
        wire = int(value)
    except (TypeError, ValueError):
        return None

    high = (wire >> 8) & 0xFF
    low = wire & 0xFF
    if high:
        return int(f"{high:02x}{low:02x}")

    digits = f"{low:02x}"
    try:
        return int(digits)
    except ValueError:
        return low


def parse_hmi_recorded_at(payload: dict) -> datetime:
    """Build ``recorded_at`` from HMI_Year/HMI_Month/HMI_day/HMI_Hour/HMI_Minute/HMI_Sec."""
    year = hmi_field_to_int(payload.get("HMI_Year"))
    month = hmi_field_to_int(payload.get("HMI_Month"))
    day = hmi_field_to_int(payload.get("HMI_day"))
    hour = hmi_field_to_int(payload.get("HMI_Hour"))
    minute = hmi_field_to_int(payload.get("HMI_Minute"))
    second = hmi_field_to_int(payload.get("HMI_Sec"))

    if None in (year, month, day, hour, minute, second):
        raise ValueError("incomplete HMI time fields")

    # Store HMI wall-clock as-is; no server timezone conversion.
    return datetime(year, month, day, hour, minute, second)


def parse_hmi_recorded_at_or_now(payload: dict) -> datetime:
    """Parse HMI timestamp from payload, falling back to naive now when fields are missing."""
    try:
        return parse_hmi_recorded_at(payload)
    except (ValueError, TypeError):
        return datetime.now(timezone.utc).replace(microsecond=0)
