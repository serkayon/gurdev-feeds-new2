"""N720 MQTT listener — ingests PLC JSON into plc_raw_data and syncs batch/process tables.

Run: cd backend/n720 && uvicorn mqtt_listener:app --host 0.0.0.0 --port 8011
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import paho.mqtt.client as mqtt

from message_log import log_emqx_message
from fastapi import FastAPI
from sqlalchemy import create_engine, text

app = FastAPI(title="N720 MQTT Listener")

BACKEND_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = Path(__file__).resolve().parent / ".env"


def _ensure_backend_app_package() -> None:
    """Resolve `app.*` imports to backend/app, not a local shadow module."""
    if str(BACKEND_ROOT) not in sys.path:
        sys.path.insert(0, str(BACKEND_ROOT))

    n720_dir = str(Path(__file__).resolve().parent)
    while n720_dir in sys.path:
        sys.path.remove(n720_dir)

    cached = sys.modules.get("app")
    if cached is not None and not hasattr(cached, "__path__"):
        del sys.modules["app"]
        for module_name in list(sys.modules):
            if module_name.startswith("app."):
                del sys.modules[module_name]

if ENV_FILE.exists():
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())

_ensure_backend_app_package()

MQTT_HOST = os.getenv("N720_EMQX_HOST")
MQTT_PORT = int(os.getenv("N720_EMQX_PORT", "8083"))
MQTT_TOPIC = os.getenv("N720_EMQX_TOPIC", "/demo1")
MQTT_USERNAME = os.getenv("N720_EMQX_USERNAME", "")
MQTT_PASSWORD = os.getenv("N720_EMQX_PASSWORD", "")
MQTT_WS_PATH = os.getenv("N720_EMQX_WS_PATH", "/mqtt")
MQTT_KEEPALIVE = int(os.getenv("N720_EMQX_KEEPALIVE_SECONDS", "60"))

DATABASE_URL = os.getenv("DATABASE_URL")
DB_SCHEMA = os.getenv("DB_SCHEMA")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL missing")

if not DB_SCHEMA:
    raise RuntimeError("DB_SCHEMA missing")

engine = create_engine(
    DATABASE_URL,
    connect_args={"options": f"-csearch_path={DB_SCHEMA} -ctimezone=UTC"}
    if DATABASE_URL.startswith("postgresql")
    else {},
)

mqtt_client = None


# Coerces MQTT Gateway_Status value to a trimmed string or None.
def _as_gateway_status(value: object) -> str | None:
    """As gateway status str."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


# Returns current UTC timestamp without tzinfo for database columns.
def _utc_now() -> datetime:
    """Utc now."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


# Ensures plc_raw_data and database views exist.
def ensure_table() -> None:
    """Ensure table and views."""
    with engine.begin() as conn:
        conn.execute(
            text(
                f"""
                CREATE TABLE IF NOT EXISTS {DB_SCHEMA}.plc_raw_data (
                    id SERIAL PRIMARY KEY,
                    batch_switch DOUBLE PRECISION,
                    batch_product DOUBLE PRECISION,
                    set_batch DOUBLE PRECISION,
                    current_batch DOUBLE PRECISION,
                    process_switch DOUBLE PRECISION,
                    process_product DOUBLE PRECISION,
                    bag_count DOUBLE PRECISION,
                    conditioner_temp DOUBLE PRECISION,
                    bagging_temp DOUBLE PRECISION,
                    cooler_room_temp DOUBLE PRECISION,
                    room_temp DOUBLE PRECISION,
                    humidity DOUBLE PRECISION,
                    pressure_before DOUBLE PRECISION,
                    pressure_after DOUBLE PRECISION,
                    motor_speed DOUBLE PRECISION,
                    motor_current DOUBLE PRECISION,
                    alarm_timer DOUBLE PRECISION,
                    gateway_status VARCHAR(32),
                    recorded_at TIMESTAMP,
                    inserted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
        )

    from database.views import create_database_views

    create_database_views(engine, DB_SCHEMA)


# Inserts one MQTT payload row into plc_raw_data; recorded_at from HMI hex time fields.
def insert_raw_data(payload: dict) -> tuple[int, datetime] | None:
    """Insert raw data, or None when recorded_at already exists."""
    _ensure_backend_app_package()
    from app.utils.hmi_time import parse_hmi_recorded_at_or_now

    recorded_at = parse_hmi_recorded_at_or_now(payload)

    with engine.begin() as conn:
        existing = conn.execute(
            text(
                f"""
                SELECT id
                FROM {DB_SCHEMA}.plc_raw_data
                WHERE recorded_at = :recorded_at
                LIMIT 1
                """
            ),
            {"recorded_at": recorded_at},
        ).first()
        if existing is not None:
            return None

        row = conn.execute(
            text(
                f"""
                INSERT INTO {DB_SCHEMA}.plc_raw_data (
                    batch_switch, batch_product, set_batch, current_batch,
                    process_switch, process_product, bag_count,
                    conditioner_temp, bagging_temp, cooler_room_temp,
                    room_temp, humidity, pressure_before, pressure_after,
                    motor_speed, motor_current, alarm_timer, gateway_status,
                    recorded_at, inserted_at
                )
                VALUES (
                    :batch_switch, :batch_product, :set_batch, :current_batch,
                    :process_switch, :process_product, :bag_count,
                    :conditioner_temp, :bagging_temp, :cooler_room_temp,
                    :room_temp, :humidity, :pressure_before, :pressure_after,
                    :motor_speed, :motor_current, :alarm_timer, :gateway_status,
                    :recorded_at, :inserted_at
                )
                RETURNING id
                """
            ),
            {
                "batch_switch": payload.get("batch_switch"),
                "batch_product": payload.get("Batch_Product"),
                "set_batch": payload.get("set_batch"),
                "current_batch": payload.get("current_batch"),
                "process_switch": payload.get("process_switch"),
                "process_product": payload.get("Process_Product"),
                "bag_count": payload.get("bag_count"),
                "conditioner_temp": payload.get("conditioner_temp"),
                "bagging_temp": payload.get("bagging_temp"),
                "cooler_room_temp": payload.get("cooler_room_temp"),
                "room_temp": payload.get("room_temp"),
                "humidity": payload.get("humidity"),
                "pressure_before": payload.get("pressure_before"),
                "pressure_after": payload.get("pressure_after"),
                "motor_speed": payload.get("motor_speed"),
                "motor_current": payload.get("motor_current"),
                "alarm_timer": payload.get("alarm_timer"),
                "gateway_status": _as_gateway_status(payload.get("Gateway_Status")),
                "recorded_at": recorded_at,
                "inserted_at": _utc_now(),
            },
        ).one()

    return int(row.id), recorded_at


# Syncs batch signals from the current-batch view into production_batches and plc_batch_data.
def sync_batch_lifecycle(*, raw_row_id: int) -> None:
    """Sync batch lifecycle."""
    _ensure_backend_app_package()
    from app.db import SessionLocal
    from app.services.plc.batch_sync import process_plc_batch_row

    db = SessionLocal()
    try:
        action = process_plc_batch_row(
            db,
            raw_row_id=raw_row_id,
        )
        db.commit()
        if action:
            print(f"Batch sync: {action} (raw_id={raw_row_id})")
    except Exception as ex:
        db.rollback()
        print("Batch sync failed:", ex)
    finally:
        db.close()


# Syncs process signals from the current-process view into plc_process_data.
def sync_process_lifecycle(*, raw_row_id: int) -> None:
    """Sync process lifecycle."""
    _ensure_backend_app_package()
    from app.db import SessionLocal
    from app.services.plc.process_sync import process_plc_process_row

    db = SessionLocal()
    try:
        action = process_plc_process_row(
            db,
            raw_row_id=raw_row_id,
        )
        db.commit()
        if action:
            print(f"Process sync: {action} (raw_id={raw_row_id})")
    except Exception as ex:
        db.rollback()
        print("Process sync failed:", ex)
    finally:
        db.close()


# MQTT connect callback — subscribes to configured topic.
def on_connect(client, userdata, flags, rc, properties=None):
    """On connect."""
    if rc == 0:
        print("MQTT Connected")
        client.subscribe(MQTT_TOPIC, qos=1)
        print("Subscribed:", MQTT_TOPIC)
    else:
        print("MQTT Connection Failed:", rc)


# MQTT message callback — insert raw row then run batch/process sync.
def on_message(client, userdata, msg):
    """On message."""
    try:
        payload = json.loads(msg.payload.decode())
    except Exception as ex:
        print("Invalid JSON:", ex)
        return

    print(payload)

    try:
        log_emqx_message(payload)
    except Exception as ex:
        print("Message log failed:", ex)

    try:
        inserted = insert_raw_data(payload)
    except Exception as ex:
        print("Raw insert failed:", ex)
        return

    if inserted is None:
        print("Duplicate recorded_at ignored")
        return

    raw_row_id, recorded_at = inserted
    sync_batch_lifecycle(raw_row_id=raw_row_id)
    sync_process_lifecycle(raw_row_id=raw_row_id)


# Starts the MQTT websocket client loop.
def start_mqtt() -> None:
    """Start mqtt."""
    global mqtt_client

    mqtt_client = mqtt.Client(
        client_id="n720-listener",
        transport="websockets",
    )

    if MQTT_USERNAME:
        mqtt_client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

    mqtt_client.ws_set_options(path=MQTT_WS_PATH)
    mqtt_client.on_connect = on_connect
    mqtt_client.on_message = on_message
    mqtt_client.connect(MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE)
    mqtt_client.loop_start()


@app.on_event("startup")
def startup() -> None:
    """Startup."""
    ensure_table()
    start_mqtt()


@app.on_event("shutdown")
def shutdown() -> None:
    """Shutdown."""
    if mqtt_client:
        mqtt_client.loop_stop()
        mqtt_client.disconnect()


@app.get("/health")
def health() -> dict:
    """Health."""
    return {"status": "ok"}
