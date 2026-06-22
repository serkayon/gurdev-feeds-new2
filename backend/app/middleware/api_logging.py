"""Log each API request and response to daily files under backend/app/logs."""

from __future__ import annotations

import json
import threading
import time
from datetime import date
from pathlib import Path
from typing import Any

from app.utils.timezone import app_now, app_now_aware

LOGS_DIR = Path(__file__).resolve().parent.parent / "logs"
MAX_BODY_CHARS = 20_000
SENSITIVE_KEYS = {
    "password",
    "token",
    "access_token",
    "refresh_token",
    "authorization",
    "secret",
    "secret_key",
}
SENSITIVE_HEADER_NAMES = {b"authorization", b"cookie", b"set-cookie"}
SKIP_METHODS = {"OPTIONS"}
SKIP_PATH_PREFIXES = ("/docs", "/redoc", "/openapi.json")
_FILE_LOCK = threading.Lock()


def _ensure_logs_dir() -> None:
    """Ensure logs dir."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)


def _log_file_for_day(day: date) -> Path:
    """Log file for day."""
    return LOGS_DIR / f"{day.strftime('%d-%m-%Y')}.log"


def _header_value(headers: list[tuple[bytes, bytes]], name: bytes) -> str | None:
    """Header value."""
    for key, value in headers:
        if key.lower() == name:
            return value.decode("utf-8", errors="replace")
    return None


def _sanitize_headers(headers: list[tuple[bytes, bytes]]) -> dict[str, str]:
    """Sanitize headers."""
    sanitized: dict[str, str] = {}
    for key, value in headers:
        name = key.decode("utf-8", errors="replace")
        if key.lower() in SENSITIVE_HEADER_NAMES:
            sanitized[name] = "[redacted]"
        else:
            sanitized[name] = value.decode("utf-8", errors="replace")
    return sanitized


def _redact_sensitive_data(value: Any) -> Any:
    """Redact sensitive data."""
    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for key, item in value.items():
            if str(key).lower() in SENSITIVE_KEYS:
                redacted[key] = "[redacted]"
            else:
                redacted[key] = _redact_sensitive_data(item)
        return redacted
    if isinstance(value, list):
        return [_redact_sensitive_data(item) for item in value]
    return value


def _format_body(raw: bytes, content_type: str | None) -> str:
    """Format body."""
    if not raw:
        return "(empty)"

    normalized_type = (content_type or "").lower()
    if "application/json" in normalized_type or raw[:1] in {b"{", b"["}:
        try:
            payload = json.loads(raw.decode("utf-8"))
            payload = _redact_sensitive_data(payload)
            text = json.dumps(payload, indent=2, ensure_ascii=False)
        except (UnicodeDecodeError, json.JSONDecodeError):
            text = raw.decode("utf-8", errors="replace")
    elif any(token in normalized_type for token in ("pdf", "octet-stream", "excel", "spreadsheet", "zip")):
        return f"(binary content, {len(raw)} bytes)"
    else:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            return f"(binary content, {len(raw)} bytes)"

    if len(text) > MAX_BODY_CHARS:
        return f"{text[:MAX_BODY_CHARS]}\n... [truncated, total {len(text)} chars]"
    return text


def _write_log_entry(
    *,
    timestamp: str,
    method: str,
    path: str,
    query: str,
    status_code: int | None,
    duration_ms: float,
    request_headers: dict[str, str],
    request_body: str,
    response_headers: dict[str, str],
    response_body: str,
    client_ip: str | None,
) -> None:
    """Write log entry."""
    _ensure_logs_dir()
    log_path = _log_file_for_day(app_now().date())
    query_suffix = f"?{query}" if query else ""
    status_label = str(status_code) if status_code is not None else "error"

    lines = [
        "=" * 100,
        f"Time       : {timestamp}",
        f"Client IP  : {client_ip or '-'}",
        f"Request    : {method} {path}{query_suffix}",
        f"Status     : {status_label}",
        f"Duration   : {duration_ms:.2f} ms",
        "-" * 100,
        "Request Headers:",
        json.dumps(request_headers, indent=2, ensure_ascii=False),
        "-" * 100,
        "Request Body:",
        request_body,
        "-" * 100,
        "Response Headers:",
        json.dumps(response_headers, indent=2, ensure_ascii=False),
        "-" * 100,
        "Response Body:",
        response_body,
        "",
    ]

    with _FILE_LOCK:
        with log_path.open("a", encoding="utf-8") as log_file:
            log_file.write("\n".join(lines))


class ApiLoggingMiddleware:
    def __init__(self, app):
        """Init."""
        self.app = app

    async def __call__(self, scope, receive, send):
        """Call."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        method = scope.get("method", "GET")
        path = scope.get("path", "")
        if method in SKIP_METHODS or any(path.startswith(prefix) for prefix in SKIP_PATH_PREFIXES):
            await self.app(scope, receive, send)
            return

        query = scope.get("query_string", b"").decode("utf-8", errors="replace")
        request_headers_raw = scope.get("headers") or []
        request_headers = _sanitize_headers(request_headers_raw)
        client = scope.get("client")
        client_ip = client[0] if client else None

        request_body = b""
        response_status: int | None = None
        response_headers_raw: list[tuple[bytes, bytes]] = []
        response_body = b""
        started_at = time.perf_counter()

        async def receive_with_body() -> dict:
            """Receive with body."""
            nonlocal request_body
            message = await receive()
            if message["type"] == "http.request":
                request_body += message.get("body", b"")
            return message

        async def send_with_body(message: dict) -> None:
            """Send with body."""
            nonlocal response_status, response_headers_raw, response_body
            if message["type"] == "http.response.start":
                response_status = message.get("status")
                response_headers_raw = list(message.get("headers") or [])
            elif message["type"] == "http.response.body":
                response_body += message.get("body", b"")
            await send(message)

        try:
            await self.app(scope, receive_with_body, send_with_body)
        finally:
            duration_ms = (time.perf_counter() - started_at) * 1000
            timestamp = app_now_aware().strftime("%Y-%m-%d %H:%M:%S %Z")
            request_content_type = _header_value(request_headers_raw, b"content-type")
            response_content_type = _header_value(response_headers_raw, b"content-type")
            _write_log_entry(
                timestamp=timestamp,
                method=method,
                path=path,
                query=query,
                status_code=response_status,
                duration_ms=duration_ms,
                request_headers=request_headers,
                request_body=_format_body(request_body, request_content_type),
                response_headers=_sanitize_headers(response_headers_raw),
                response_body=_format_body(response_body, response_content_type),
                client_ip=client_ip,
            )
