# Sync PLC process signals from raw MQTT rows into plc_process_data.



from __future__ import annotations



from datetime import datetime, timedelta



from sqlalchemy import func, select

from sqlalchemy.orm import Session



from app.models.plc import PLCBatchData, PLCProcessCurrent, PLCProcessData, PLCRawData

from app.services.plc.sensor_scale import decode_process_sensor_values

from app.services.plc.row_dedup import process_row_changed, remember_process_row

from app.services.plc.state import get_or_create_machine_state

from app.utils.timezone import utc_now



PLC_PROCESS_STATUS_RUNNING = 100

PLC_PROCESS_STATUS_STOPPED = 0





# Internal helper: as int.
def _as_int(value: object) -> int:

    """As int."""
    try:

        return int(float(value or 0))

    except (TypeError, ValueError):

        return 0





# Internal helper: as float.
def _as_float(value: object) -> float | None:

    """As float."""
    if value in (None, ""):

        return None

    try:

        return float(value)

    except (TypeError, ValueError):

        return None





# Internal helper: as str.
def _as_str(value: object) -> str | None:

    """As str."""
    if value is None:

        return None

    text = str(value).strip()

    return text or None





# Internal helper: day bounds.
def _day_bounds(recorded_at: datetime) -> tuple[datetime, datetime]:
    """Day bounds."""
    day_start = recorded_at.replace(hour=0, minute=0, second=0, microsecond=0)
    return day_start, day_start + timedelta(days=1)





# Internal helper: previous process switch.
def _previous_process_switch(db: Session, current_raw_id: int) -> int:

    """Previous process switch within the current process session view."""
    previous_switch = db.execute(

        select(PLCProcessCurrent.process_switch)

        .where(PLCProcessCurrent.id < current_raw_id)

        .order_by(PLCProcessCurrent.id.desc())

        .limit(1)

    ).scalar_one_or_none()

    if previous_switch is not None:
        return _as_int(previous_switch)

    previous_switch = db.execute(

        select(PLCRawData.process_switch)

        .where(PLCRawData.id < current_raw_id)

        .order_by(PLCRawData.id.desc())

        .limit(1)

    ).scalar_one_or_none()

    return _as_int(previous_switch)





# Internal helper: latest process status.
def _latest_process_status(db: Session) -> int | None:

    """Latest process status."""
    status = db.execute(

        select(PLCProcessData.process_status)

        .order_by(PLCProcessData.recorded_at.desc(), PLCProcessData.id.desc())

        .limit(1)

    ).scalar_one_or_none()

    if status is None:

        return None

    return int(status)





# Internal helper: today batch ids for product.
def _today_batch_ids_for_product(

    db: Session,

    *,

    process_product: int,

    recorded_at: datetime,

) -> list[int]:

    """Today batch ids for product."""
    if process_product <= 0:

        return []



    day_start, day_end = _day_bounds(recorded_at)

    rows = db.execute(

        select(PLCBatchData.batch_id, func.min(PLCBatchData.recorded_at))

        .where(

            PLCBatchData.batch_id.isnot(None),

            PLCBatchData.batch_product == float(process_product),

            PLCBatchData.recorded_at >= day_start,

            PLCBatchData.recorded_at < day_end,

        )

        .group_by(PLCBatchData.batch_id)

        .order_by(func.min(PLCBatchData.recorded_at).asc())

    ).all()



    batch_ids: list[int] = []

    for batch_id, _recorded_at in rows:

        if batch_id is None:

            continue

        try:

            batch_ids.append(int(batch_id))

        except (TypeError, ValueError):

            continue

    return batch_ids





# Internal helper: next process session index.
def _next_process_session_index(

    db: Session,

    *,

    process_product: int,

    recorded_at: datetime,

) -> int:

    """Next process session index."""
    day_start, day_end = _day_bounds(recorded_at)

    completed_sessions = db.execute(

        select(func.count())

        .select_from(PLCProcessData)

        .where(

            PLCProcessData.process_product == float(process_product),

            PLCProcessData.process_status == PLC_PROCESS_STATUS_STOPPED,

            PLCProcessData.recorded_at >= day_start,

            PLCProcessData.recorded_at < day_end,

        )

    ).scalar_one()

    return int(completed_sessions or 0) + 1





# Internal helper: resolve batch id for process start.
def _resolve_batch_id_for_process_start(

    db: Session,

    *,

    process_product: float | None,

    recorded_at: datetime,

) -> int | None:

    """Resolve batch id for process start."""
    product = _as_int(process_product)

    if product <= 0:

        return None



    batch_ids = _today_batch_ids_for_product(

        db,

        process_product=product,

        recorded_at=recorded_at,

    )

    if not batch_ids:

        return None



    session_index = _next_process_session_index(

        db,

        process_product=product,

        recorded_at=recorded_at,

    )

    if session_index <= len(batch_ids):

        return batch_ids[session_index - 1]

    return batch_ids[-1]





# Internal helper: resolve process batch id.
def _resolve_process_batch_id(

    db: Session,

    *,

    process_product: float | None,

    process_switch: float | None,

    previous_switch: int,

    recorded_at: datetime,

) -> int | None:

    """Resolve process batch id."""
    machine_state = get_or_create_machine_state(db)

    switch = _as_int(process_switch)



    if switch == 1 and previous_switch == 0:

        batch_id = _resolve_batch_id_for_process_start(

            db,

            process_product=process_product,

            recorded_at=recorded_at,

        )

        machine_state.active_process_batch_id = batch_id

        machine_state.updated_at = utc_now()

        return batch_id



    if switch == 1:

        if machine_state.active_process_batch_id is not None:

            return int(machine_state.active_process_batch_id)

        return _resolve_batch_id_for_process_start(

            db,

            process_product=process_product,

            recorded_at=recorded_at,

        )



    if switch == 0 and previous_switch == 1:

        batch_id = (

            int(machine_state.active_process_batch_id)

            if machine_state.active_process_batch_id is not None

            else None

        )

        machine_state.active_process_batch_id = None

        machine_state.updated_at = utc_now()

        return batch_id



    return (

        int(machine_state.active_process_batch_id)

        if machine_state.active_process_batch_id is not None

        else None

    )





# Internal helper: insert plc process data.
def _insert_plc_process_data(

    db: Session,

    *,

    batch_id: int | None,

    process_status: int,

    process_switch: float | None,

    process_product: float | None,

    bag_count: float | None,

    conditioner_temp: float | None,

    bagging_temp: float | None,

    cooler_room_temp: float | None,

    room_temp: float | None,

    humidity: float | None,

    pressure_before: float | None,

    pressure_after: float | None,

    motor_speed: float | None,

    motor_current: float | None,

    alarm_timer: float | None,

    process_activation_hmi: str | None,

    recorded_at: datetime,

) -> PLCProcessData | None:

    """Insert plc process data."""
    if not process_row_changed(
        db,
        batch_id=batch_id,
        process_status=process_status,
        process_switch=process_switch,
        process_product=process_product,
        bag_count=bag_count,
        conditioner_temp=conditioner_temp,
        bagging_temp=bagging_temp,
        cooler_room_temp=cooler_room_temp,
        room_temp=room_temp,
        humidity=humidity,
        pressure_before=pressure_before,
        pressure_after=pressure_after,
        motor_speed=motor_speed,
        motor_current=motor_current,
        alarm_timer=alarm_timer,
        process_activation_hmi=process_activation_hmi,
    ):
        return None

    row = PLCProcessData(

        batch_id=batch_id,

        process_status=process_status,

        process_switch=process_switch,

        process_product=process_product,

        bag_count=bag_count,

        conditioner_temp=conditioner_temp,

        bagging_temp=bagging_temp,

        cooler_room_temp=cooler_room_temp,

        room_temp=room_temp,

        humidity=humidity,

        pressure_before=pressure_before,

        pressure_after=pressure_after,

        motor_speed=motor_speed,

        motor_current=motor_current,

        alarm_timer=alarm_timer,

        process_activation_hmi=process_activation_hmi,

        recorded_at=recorded_at,

        inserted_at=utc_now(),

    )

    db.add(row)

    db.flush()

    remember_process_row(
        batch_id=batch_id,
        process_status=process_status,
        process_switch=process_switch,
        process_product=process_product,
        bag_count=bag_count,
        conditioner_temp=conditioner_temp,
        bagging_temp=bagging_temp,
        cooler_room_temp=cooler_room_temp,
        room_temp=room_temp,
        humidity=humidity,
        pressure_before=pressure_before,
        pressure_after=pressure_after,
        motor_speed=motor_speed,
        motor_current=motor_current,
        alarm_timer=alarm_timer,
        process_activation_hmi=process_activation_hmi,
    )

    return row





# Internal helper: load one current-process view row by raw id.
def _load_process_current_row(
    db: Session,
    raw_row_id: int,
) -> PLCProcessCurrent | None:
    """Load process current row."""
    return db.execute(
        select(PLCProcessCurrent).where(PLCProcessCurrent.id == raw_row_id)
    ).scalar_one_or_none()


# Sync one current-process view row into plc_process_data.
def process_plc_process_row(

    db: Session,

    *,

    raw_row_id: int,

) -> str | None:

    """Process plc process row from plc_process_current view."""
    view_row = _load_process_current_row(db, raw_row_id)
    if view_row is None:
        return None

    process_switch = view_row.process_switch
    process_product = view_row.process_product
    bag_count = view_row.bag_count
    conditioner_temp = view_row.conditioner_temp
    bagging_temp = view_row.bagging_temp
    cooler_room_temp = view_row.cooler_room_temp
    room_temp = view_row.room_temp
    humidity = view_row.humidity
    pressure_before = view_row.pressure_before
    pressure_after = view_row.pressure_after
    motor_speed = view_row.motor_speed
    motor_current = view_row.motor_current
    alarm_timer = view_row.alarm_timer
    process_activation_hmi = None
    recorded_at = view_row.recorded_at
    switch = _as_int(process_switch)

    previous_switch = _previous_process_switch(db, raw_row_id)

    latest_status = _latest_process_status(db)

    batch_id = _resolve_process_batch_id(

        db,

        process_product=process_product,

        process_switch=process_switch,

        previous_switch=previous_switch,

        recorded_at=recorded_at,

    )

    sensor_values = decode_process_sensor_values(

        conditioner_temp=conditioner_temp,

        bagging_temp=bagging_temp,

        cooler_room_temp=cooler_room_temp,

        room_temp=room_temp,

        humidity=humidity,

        pressure_before=pressure_before,

        pressure_after=pressure_after,

        motor_speed=motor_speed,

        motor_current=motor_current,

    )



    common_kwargs = {

        "batch_id": batch_id,

        "process_switch": _as_float(process_switch),

        "process_product": _as_float(process_product),

        "bag_count": _as_float(bag_count),

        **sensor_values,

        "alarm_timer": _as_float(alarm_timer),

        "process_activation_hmi": _as_str(process_activation_hmi),

        "recorded_at": recorded_at,

    }



    if switch == 1:

        row = _insert_plc_process_data(

            db,

            process_status=PLC_PROCESS_STATUS_RUNNING,

            **common_kwargs,

        )

        if row is None:

            return None

        if previous_switch == 0:

            return "started"

        return "running"



    if switch == 0 and previous_switch == 1 and latest_status == PLC_PROCESS_STATUS_RUNNING:

        row = _insert_plc_process_data(

            db,

            process_status=PLC_PROCESS_STATUS_STOPPED,

            **common_kwargs,

        )

        if row is None:

            return None

        return "stopped"



    return None


