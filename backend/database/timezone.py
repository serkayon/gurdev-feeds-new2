from __future__ import annotations

import os
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

UTC = timezone.utc


def get_database_timezone():
    timezone_name = str(os.getenv("APP_TIMEZONE", os.getenv("TIMEZONE", "Asia/Kolkata"))).strip()
    timezone_name = timezone_name or "Asia/Kolkata"
    try:
        return ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        if timezone_name in {"IST", "Asia/Calcutta"}:
            return timezone(timedelta(hours=5, minutes=30), name="IST")
        return ZoneInfo("Asia/Kolkata")


DATABASE_TIMEZONE = get_database_timezone()


def utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def app_now() -> datetime:
    return datetime.now(DATABASE_TIMEZONE).replace(tzinfo=None)


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def to_db_time(value: datetime) -> datetime:
    if value.tzinfo is None:
        aware = value.replace(tzinfo=DATABASE_TIMEZONE)
    else:
        aware = value
    return aware.astimezone(UTC).replace(tzinfo=None)


def from_db_time(value: datetime) -> datetime:
    return as_utc(value).astimezone(DATABASE_TIMEZONE)


def app_day_bounds_utc(day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time.min, tzinfo=DATABASE_TIMEZONE)
    end = start + timedelta(days=1)
    return to_db_time(start), to_db_time(end)
