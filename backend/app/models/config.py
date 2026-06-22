from datetime import datetime

from sqlalchemy import DateTime, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base
from ..utils.timezone import utc_now


class Recipe(Base):
    __tablename__ = "recipe_types"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    recipe_id: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String(120),
        unique=True,
        index=True,
    )

    rm1_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm1_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm2_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm2_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm3_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm3_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm4_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm4_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm5_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm5_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm6_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm6_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm7_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm7_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm8_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm8_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm9_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm9_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm10_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm10_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm11_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm11_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm12_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm12_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm13_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm13_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm14_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm14_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm15_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm15_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm16_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm16_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm17_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm17_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm18_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm18_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm19_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm19_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm20_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm20_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm21_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm21_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm22_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm22_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm23_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm23_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm24_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm24_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm25_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm25_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm26_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm26_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm27_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm27_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm28_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm28_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm29_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm29_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    rm30_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rm30_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
    )

    last_modified_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )