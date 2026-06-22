from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, Float, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from ..connection import Base
from ..timezone import utc_now


class PLCRawData(Base):
    __tablename__ = "plc_raw_data"
    __table_args__ = (
        Index("ix_plc_raw_data_inserted_at", "inserted_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    batch_switch: Mapped[float | None] = mapped_column(Float, nullable=True)
    batch_product: Mapped[float | None] = mapped_column(Float, nullable=True)
    set_batch: Mapped[float | None] = mapped_column(Float, nullable=True)
    current_batch: Mapped[float | None] = mapped_column(Float, nullable=True)

    process_switch: Mapped[float | None] = mapped_column(Float, nullable=True)
    process_product: Mapped[float | None] = mapped_column(Float, nullable=True)
    bag_count: Mapped[float | None] = mapped_column(Float, nullable=True)
    conditioner_temp: Mapped[float | None] = mapped_column(Float, nullable=True)
    bagging_temp: Mapped[float | None] = mapped_column(Float, nullable=True)
    cooler_room_temp: Mapped[float | None] = mapped_column(Float, nullable=True)
    room_temp: Mapped[float | None] = mapped_column(Float, nullable=True)
    humidity: Mapped[float | None] = mapped_column(Float, nullable=True)
    pressure_before: Mapped[float | None] = mapped_column(Float, nullable=True)
    pressure_after: Mapped[float | None] = mapped_column(Float, nullable=True)
    motor_speed: Mapped[float | None] = mapped_column(Float, nullable=True)
    motor_current: Mapped[float | None] = mapped_column(Float, nullable=True)
    alarm_timer: Mapped[float | None] = mapped_column(Float, nullable=True)
    gateway_status: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True,
    )

    recorded_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        nullable=False,
    )

    inserted_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        nullable=False,
    )


class PLCBatchData(Base):
    __tablename__ = "plc_batch_data"
    __table_args__ = (
        Index("ix_plc_batch_data_batch_id", "batch_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    batch_id: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
    )
    batch_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    batch_switch: Mapped[float | None] = mapped_column(Float, nullable=True)
    batch_product: Mapped[float | None] = mapped_column(Float, nullable=True)
    set_batch: Mapped[float | None] = mapped_column(Float, nullable=True)
    current_batch: Mapped[float | None] = mapped_column(Float, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        nullable=False,
    )
    inserted_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        nullable=False,
    )


class PLCProcessData(Base):
    __tablename__ = "plc_process_data"
    __table_args__ = (
        Index(
            "ix_plc_process_data_batch_id",
            "batch_id",
            postgresql_where=text("batch_id IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    batch_id: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
    )
    process_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    process_switch: Mapped[float | None] = mapped_column(Float, nullable=True)
    process_product: Mapped[float | None] = mapped_column(Float, nullable=True)
    bag_count: Mapped[float | None] = mapped_column(Float, nullable=True)
    conditioner_temp: Mapped[float | None] = mapped_column(Float, nullable=True)
    bagging_temp: Mapped[float | None] = mapped_column(Float, nullable=True)
    cooler_room_temp: Mapped[float | None] = mapped_column(Float, nullable=True)
    room_temp: Mapped[float | None] = mapped_column(Float, nullable=True)
    humidity: Mapped[float | None] = mapped_column(Float, nullable=True)
    pressure_before: Mapped[float | None] = mapped_column(Float, nullable=True)
    pressure_after: Mapped[float | None] = mapped_column(Float, nullable=True)
    motor_speed: Mapped[float | None] = mapped_column(Float, nullable=True)
    motor_current: Mapped[float | None] = mapped_column(Float, nullable=True)
    alarm_timer: Mapped[float | None] = mapped_column(Float, nullable=True)
    process_activation_hmi: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True,
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        nullable=False,
    )
    inserted_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        nullable=False,
    )


class MachineState(Base):
    __tablename__ = "machine_state"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=False,
        default=1,
    )

    is_running: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
    )

    active_batch_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    active_process_batch_id: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        onupdate=utc_now,
    )
