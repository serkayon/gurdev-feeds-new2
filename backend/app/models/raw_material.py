from datetime import datetime

from sqlalchemy import DateTime, Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base
from ..utils.timezone import utc_now


class RawMaterialType(Base):
    __tablename__ = "raw_material_types"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    rno: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        index=True,
    )

    name: Mapped[str | None] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=True,
    )

    stock: Mapped[float] = mapped_column(
        Float,
        default=0,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
    )

    last_modified_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    @property
    def rm_name(self) -> str | None:
        """Rm name."""
        return self.name

    @rm_name.setter
    def rm_name(self, value: str | None) -> None:
        """Rm name."""
        self.name = value

    @property
    def quantity(self) -> float:
        """Quantity."""
        return self.stock

    @quantity.setter
    def quantity(self, value: float | None) -> None:
        """Quantity."""
        self.stock = float(value or 0)


class RawMaterialEntry(Base):
    __tablename__ = "raw_material_entries"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    entry_code: Mapped[str | None] = mapped_column(
        String(20),
        unique=True,
        index=True,
        nullable=True,
    )

    date: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    rno: Mapped[str | None] = mapped_column(
        String(20),
        index=True,
        nullable=True,
    )

    r_name: Mapped[str] = mapped_column(
        String(100),
        index=True,
    )

    supplier: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    challan_no: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    vehicle_no: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    total_weight: Mapped[float] = mapped_column(
        Float,
        default=0,
    )

    remarks: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    protein: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    fat: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    fiber: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    ash: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    calcium: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    phosphorus: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    salt: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    moisture: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    fungus: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    broke: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    water_damage: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    small: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    dunkey: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    fm: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    maize_count: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    colour: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    smell: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
    )

    last_modified_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    @property
    def rm_type(self) -> str:
        """Rm type."""
        return self.r_name

    @rm_type.setter
    def rm_type(self, value: str | None) -> None:
        """Rm type."""
        self.r_name = str(value or "").strip()
