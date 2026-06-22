"""Append received EMQX payloads to daily log files under n720/data."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path

_DATA_DIR = Path(__file__).resolve().parent / "data"
_lock = threading.Lock()


def _daily_log_path(for_dt: datetime) -> Path:
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    return _DATA_DIR / f"{for_dt.strftime('%Y-%m-%d')}plc.log"


def log_emqx_message(payload: dict) -> None:
    """Append one received MQTT JSON payload to today's plc log file."""
    received_at = datetime.now(timezone.utc).replace(tzinfo=None)
    line = (
        f"{received_at.isoformat(sep=' ', timespec='milliseconds')} "
        f"{json.dumps(payload, separators=(',', ':'), ensure_ascii=False)}\n"
    )
    path = _daily_log_path(received_at)
    with _lock:
        with path.open("a", encoding="utf-8") as log_file:
            log_file.write(line)
