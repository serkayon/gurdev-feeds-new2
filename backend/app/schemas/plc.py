from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class PLCRawDataResponse(BaseModel):
    id: int

    batch_switch: Optional[float] = None
    batch_product: Optional[float] = None
    set_batch: Optional[float] = None
    current_batch: Optional[float] = None

    process_switch: Optional[float] = None
    process_product: Optional[float] = None

    bag_count: Optional[float] = None

    conditioner_temp: Optional[float] = None
    bagging_temp: Optional[float] = None
    cooler_room_temp: Optional[float] = None

    room_temp: Optional[float] = None
    humidity: Optional[float] = None

    pressure_before: Optional[float] = None
    pressure_after: Optional[float] = None

    motor_speed: Optional[float] = None
    motor_current: Optional[float] = None

    alarm_timer: Optional[float] = None
    gateway_status: Optional[str] = None

    recorded_at: datetime
    inserted_at: datetime

    class Config:
        from_attributes = True


class PLCBatchDataResponse(BaseModel):
    id: int
    batch_id: Optional[int] = None

    batch_switch: Optional[float] = None
    batch_product: Optional[float] = None
    set_batch: Optional[float] = None
    current_batch: Optional[float] = None

    recorded_at: datetime
    inserted_at: datetime

    class Config:
        from_attributes = True


class PLCProcessDataResponse(BaseModel):
    id: int
    batch_id: Optional[int] = None

    process_switch: Optional[float] = None
    process_product: Optional[float] = None

    bag_count: Optional[float] = None

    conditioner_temp: Optional[float] = None
    bagging_temp: Optional[float] = None
    cooler_room_temp: Optional[float] = None

    room_temp: Optional[float] = None
    humidity: Optional[float] = None

    pressure_before: Optional[float] = None
    pressure_after: Optional[float] = None

    motor_speed: Optional[float] = None
    motor_current: Optional[float] = None

    alarm_timer: Optional[float] = None
    process_activation_hmi: Optional[str] = None

    recorded_at: datetime
    inserted_at: datetime

    class Config:
        from_attributes = True