from datetime import datetime

from sqlalchemy import DateTime, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base
from ..utils.timezone import utc_now


class DispatchEntry(Base):
    __tablename__ = "dispatch_entries"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    dispatch_code: Mapped[str | None] = mapped_column(
        String(8),
        unique=True,
        index=True,
        nullable=True,
    )

    date: Mapped[datetime] = mapped_column(DateTime)

    party_name: Mapped[str] = mapped_column(String(255))

    party_phone: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    party_address: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    pincode: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True,
    )

    vehicle_no: Mapped[str] = mapped_column(String(50))

    # Product 1
    product1_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product1_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product1_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product1_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 2
    product2_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product2_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product2_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product2_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 3
    product3_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product3_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product3_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product3_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 4
    product4_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product4_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product4_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product4_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 5
    product5_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product5_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product5_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product5_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 6
    product6_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product6_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product6_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product6_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 7
    product7_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product7_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product7_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product7_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 8
    product8_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product8_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product8_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product8_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 9
    product9_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product9_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product9_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product9_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 10
    product10_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product10_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product10_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product10_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 11
    product11_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product11_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product11_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product11_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 12
    product12_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product12_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product12_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product12_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 13
    product13_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product13_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product13_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product13_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 14
    product14_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product14_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product14_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product14_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 15
    product15_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product15_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product15_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product15_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 16
    product16_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product16_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product16_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product16_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 17
    product17_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product17_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product17_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product17_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 18
    product18_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product18_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product18_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product18_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 19
    product19_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product19_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product19_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product19_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Product 20
    product20_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product20_bags: Mapped[float | None] = mapped_column(Float, nullable=True)
    product20_weight_per_bag: Mapped[float | None] = mapped_column(Float, nullable=True)
    product20_total_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
    )

    last_modified_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )