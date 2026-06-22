from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.config import get_settings

UTC = timezone.utc


def get_app_timezone():
    """Get app timezone."""
    timezone_name = str(get_settings().timezone or "Asia/Kolkata").strip() or "Asia/Kolkata"
    try:
        return ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        if timezone_name in {"IST", "Asia/Calcutta"}:
            return timezone(timedelta(hours=5, minutes=30), name="IST")
        return ZoneInfo("Asia/Kolkata")


APP_TIMEZONE = get_app_timezone()


def utc_now() -> datetime:
    """Naive UTC timestamp for database storage and DB comparisons."""
    return datetime.now(UTC).replace(tzinfo=None)


def utc_now_aware() -> datetime:
    """Utc now aware."""
    return datetime.now(UTC)


def app_now() -> datetime:
    """Naive app-local wall clock (for user-facing labels only)."""
    return datetime.now(APP_TIMEZONE).replace(tzinfo=None)


def app_now_aware() -> datetime:
    """App now aware."""
    return datetime.now(APP_TIMEZONE)


def app_today() -> date:
    """App today."""
    return app_now_aware().date()


def as_utc(value: datetime) -> datetime:
    """As utc."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def as_app_time(value: datetime) -> datetime:
    """Convert a DB UTC naive (or aware) timestamp to aware app-local time."""
    return as_utc(value).astimezone(APP_TIMEZONE)


def to_db_time(value: datetime) -> datetime:
    """Convert user/app input to naive UTC for database storage.

    Naive values are interpreted as app-local wall time.
    """
    if value.tzinfo is None:
        aware = value.replace(tzinfo=APP_TIMEZONE)
    else:
        aware = value
    return aware.astimezone(UTC).replace(tzinfo=None)


def from_db_time(value: datetime) -> datetime:
    """Convert naive UTC from the database to aware app-local time."""
    return as_utc(value).astimezone(APP_TIMEZONE)


def app_day_bounds_utc(day: date) -> tuple[datetime, datetime]:
    """Return UTC-naive [start, end) bounds for one app-local calendar day."""
    start = datetime.combine(day, time.min, tzinfo=APP_TIMEZONE)
    end = start + timedelta(days=1)
    return to_db_time(start), to_db_time(end)


def start_of_app_day_utc(value: datetime) -> datetime:
    """UTC-naive start of the app-local day that contains ``value``."""
    day = from_db_time(value).date()
    return app_day_bounds_utc(day)[0]


def dt_iso(value: datetime | None) -> str | None:
    """Serialize a DB UTC naive timestamp for API responses."""
    if value is None:
        return None
    iso = as_utc(value).isoformat()
    return iso.replace("+00:00", "Z")
