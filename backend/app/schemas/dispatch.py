from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class DispatchCreate(BaseModel):
    date: datetime

    party_name: str
    party_phone: Optional[str] = None
    party_address: Optional[str] = None
    pincode: Optional[str] = None

    vehicle_no: str

    product1_name: Optional[str] = None
    product1_bags: Optional[float] = None
    product1_weight_per_bag: Optional[float] = None
    product1_total_weight: Optional[float] = None

    product2_name: Optional[str] = None
    product2_bags: Optional[float] = None
    product2_weight_per_bag: Optional[float] = None
    product2_total_weight: Optional[float] = None

    product3_name: Optional[str] = None
    product3_bags: Optional[float] = None
    product3_weight_per_bag: Optional[float] = None
    product3_total_weight: Optional[float] = None

    product4_name: Optional[str] = None
    product4_bags: Optional[float] = None
    product4_weight_per_bag: Optional[float] = None
    product4_total_weight: Optional[float] = None

    product5_name: Optional[str] = None
    product5_bags: Optional[float] = None
    product5_weight_per_bag: Optional[float] = None
    product5_total_weight: Optional[float] = None

    product6_name: Optional[str] = None
    product6_bags: Optional[float] = None
    product6_weight_per_bag: Optional[float] = None
    product6_total_weight: Optional[float] = None

    product7_name: Optional[str] = None
    product7_bags: Optional[float] = None
    product7_weight_per_bag: Optional[float] = None
    product7_total_weight: Optional[float] = None

    product8_name: Optional[str] = None
    product8_bags: Optional[float] = None
    product8_weight_per_bag: Optional[float] = None
    product8_total_weight: Optional[float] = None

    product9_name: Optional[str] = None
    product9_bags: Optional[float] = None
    product9_weight_per_bag: Optional[float] = None
    product9_total_weight: Optional[float] = None

    product10_name: Optional[str] = None
    product10_bags: Optional[float] = None
    product10_weight_per_bag: Optional[float] = None
    product10_total_weight: Optional[float] = None

    product11_name: Optional[str] = None
    product11_bags: Optional[float] = None
    product11_weight_per_bag: Optional[float] = None
    product11_total_weight: Optional[float] = None

    product12_name: Optional[str] = None
    product12_bags: Optional[float] = None
    product12_weight_per_bag: Optional[float] = None
    product12_total_weight: Optional[float] = None

    product13_name: Optional[str] = None
    product13_bags: Optional[float] = None
    product13_weight_per_bag: Optional[float] = None
    product13_total_weight: Optional[float] = None

    product14_name: Optional[str] = None
    product14_bags: Optional[float] = None
    product14_weight_per_bag: Optional[float] = None
    product14_total_weight: Optional[float] = None

    product15_name: Optional[str] = None
    product15_bags: Optional[float] = None
    product15_weight_per_bag: Optional[float] = None
    product15_total_weight: Optional[float] = None

    product16_name: Optional[str] = None
    product16_bags: Optional[float] = None
    product16_weight_per_bag: Optional[float] = None
    product16_total_weight: Optional[float] = None

    product17_name: Optional[str] = None
    product17_bags: Optional[float] = None
    product17_weight_per_bag: Optional[float] = None
    product17_total_weight: Optional[float] = None

    product18_name: Optional[str] = None
    product18_bags: Optional[float] = None
    product18_weight_per_bag: Optional[float] = None
    product18_total_weight: Optional[float] = None

    product19_name: Optional[str] = None
    product19_bags: Optional[float] = None
    product19_weight_per_bag: Optional[float] = None
    product19_total_weight: Optional[float] = None

    product20_name: Optional[str] = None
    product20_bags: Optional[float] = None
    product20_weight_per_bag: Optional[float] = None
    product20_total_weight: Optional[float] = None


class DispatchResponse(DispatchCreate):
    id: int
    dispatch_code: Optional[str] = None
    created_at: datetime
    last_modified_at: Optional[datetime] = None

    class Config:
        from_attributes = True