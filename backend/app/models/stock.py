from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base
from ..utils.timezone import utc_now


class RMStockLedger(Base):
    __tablename__ = "raw_material_ledger"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    date: Mapped[datetime] = mapped_column(DateTime)

    rno: Mapped[str | None] = mapped_column(
        String(20),
        index=True,
        nullable=True,
    )

    r_name: Mapped[str] = mapped_column(
        String(100),
        index=True,
    )

    opening_stock: Mapped[float] = mapped_column(
        Float,
        default=0,
    )

    received: Mapped[float] = mapped_column(
        Float,
        default=0,
    )

    consumption: Mapped[float] = mapped_column(
        Float,
        default=0,
    )

    closing_stock: Mapped[float] = mapped_column(
        Float,
        default=0,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
    )

    @property
    def rm_name(self) -> str:
        """Rm name."""
        return self.r_name

    @rm_name.setter
    def rm_name(self, value: str | None) -> None:
        """Rm name."""
        self.r_name = str(value or "").strip()


class RecipeStockLedger(Base):
    __tablename__ = "recipe_stock_ledger"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    date: Mapped[datetime] = mapped_column(DateTime)

    name: Mapped[str] = mapped_column(
        String(120),
        index=True,
    )

    recipe_type: Mapped[str | None] = mapped_column(
        String(120),
        index=True,
        nullable=True,
    )

    bag_weight_grams: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    opening_stock: Mapped[float] = mapped_column(
        Float,
        default=0,
    )

    produced: Mapped[float] = mapped_column(
        Float,
        default=0,
    )

    dispatched: Mapped[float] = mapped_column(
        Float,
        default=0,
    )

    closing_stock: Mapped[float] = mapped_column(
        Float,
        default=0,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
    )

    @property
    def feed_type(self) -> str:
        """Feed type."""
        return self.name

    @feed_type.setter
    def feed_type(self, value: str | None) -> None:
        """Feed type."""
        self.name = str(value or "").strip()


class RecipeStock(Base):
    __tablename__ = "recipe_stock"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    name: Mapped[str] = mapped_column(
        String(120),
        index=True,
    )

    recipe_type: Mapped[str | None] = mapped_column(
        String(120),
        index=True,
        nullable=True,
    )

    bag_weight_grams: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    quantity: Mapped[float] = mapped_column(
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
    def feed_type(self) -> str:
        """Feed type."""
        return self.name

    @feed_type.setter
    def feed_type(self, value: str | None) -> None:
        """Feed type."""
        self.name = str(value or "").strip()
