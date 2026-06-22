from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from ..connection import Base
from ..timezone import utc_now


class ProductionBatch(Base):
    __tablename__ = "production_batches"
    __table_args__ = (
        Index(
            "ix_production_batches_batch_no",
            "batch_no",
            unique=True,
            postgresql_where=text("batch_no IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    batch_no: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )
    date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    recipe_id: Mapped[str | None] = mapped_column(String(50), index=True, nullable=True)
    recipe_name: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    batch_assigned: Mapped[float | None] = mapped_column(Float, nullable=True)
    batch_utilized: Mapped[float | None] = mapped_column(Float, nullable=True)
    mop: Mapped[float | None] = mapped_column(Float, nullable=True)
    water: Mapped[float | None] = mapped_column(Float, nullable=True)
    num_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    output: Mapped[float | None] = mapped_column(Float, nullable=True)
    batch_status: Mapped[str] = mapped_column(String(32), default="pending", index=True)
    batch_started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    batch_completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    rm_deducted: Mapped[bool] = mapped_column(Boolean, default=False)
    stock_added: Mapped[bool] = mapped_column(Boolean, default=False)
    rm_shortage_flag: Mapped[bool] = mapped_column(Boolean, default=False)
    rm_shortage_details: Mapped[str | None] = mapped_column(Text, nullable=True)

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

    protein: Mapped[float | None] = mapped_column(Float, nullable=True)
    fat: Mapped[float | None] = mapped_column(Float, nullable=True)
    fiber: Mapped[float | None] = mapped_column(Float, nullable=True)
    ash: Mapped[float | None] = mapped_column(Float, nullable=True)
    calcium: Mapped[float | None] = mapped_column(Float, nullable=True)
    phosphorus: Mapped[float | None] = mapped_column(Float, nullable=True)
    salt: Mapped[float | None] = mapped_column(Float, nullable=True)
    hm_retention: Mapped[float | None] = mapped_column(Float, nullable=True)
    mixer_moisture: Mapped[float | None] = mapped_column(Float, nullable=True)
    conditioner_moisture: Mapped[float | None] = mapped_column(Float, nullable=True)
    moisture_addition: Mapped[float | None] = mapped_column(Float, nullable=True)
    final_feed_moisture: Mapped[float | None] = mapped_column(Float, nullable=True)
    water_activity: Mapped[float | None] = mapped_column(Float, nullable=True)
    hardness: Mapped[float | None] = mapped_column(Float, nullable=True)
    pellet_diameter: Mapped[float | None] = mapped_column(Float, nullable=True)
    fines: Mapped[float | None] = mapped_column(Float, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    last_modified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
