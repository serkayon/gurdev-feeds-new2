from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ProductionBatchCreate(BaseModel):
    batch_no: Optional[str] = None
    date: Optional[datetime] = None

    recipe_id: Optional[str] = None
    recipe_name: Optional[str] = None

    batch_assigned: Optional[float] = None
    batch_utilized: Optional[float] = None

    mop: Optional[float] = None
    water: Optional[float] = None

    num_bags: Optional[float] = None
    weight_per_bag: Optional[float] = None
    output: Optional[float] = None

    rm1_name: Optional[str] = None
    rm1_weight: Optional[float] = None

    rm2_name: Optional[str] = None
    rm2_weight: Optional[float] = None

    rm3_name: Optional[str] = None
    rm3_weight: Optional[float] = None

    rm4_name: Optional[str] = None
    rm4_weight: Optional[float] = None

    rm5_name: Optional[str] = None
    rm5_weight: Optional[float] = None

    rm6_name: Optional[str] = None
    rm6_weight: Optional[float] = None

    rm7_name: Optional[str] = None
    rm7_weight: Optional[float] = None

    rm8_name: Optional[str] = None
    rm8_weight: Optional[float] = None

    rm9_name: Optional[str] = None
    rm9_weight: Optional[float] = None

    rm10_name: Optional[str] = None
    rm10_weight: Optional[float] = None

    rm11_name: Optional[str] = None
    rm11_weight: Optional[float] = None

    rm12_name: Optional[str] = None
    rm12_weight: Optional[float] = None

    rm13_name: Optional[str] = None
    rm13_weight: Optional[float] = None

    rm14_name: Optional[str] = None
    rm14_weight: Optional[float] = None

    rm15_name: Optional[str] = None
    rm15_weight: Optional[float] = None

    rm16_name: Optional[str] = None
    rm16_weight: Optional[float] = None

    rm17_name: Optional[str] = None
    rm17_weight: Optional[float] = None

    rm18_name: Optional[str] = None
    rm18_weight: Optional[float] = None

    rm19_name: Optional[str] = None
    rm19_weight: Optional[float] = None

    rm20_name: Optional[str] = None
    rm20_weight: Optional[float] = None

    rm21_name: Optional[str] = None
    rm21_weight: Optional[float] = None

    rm22_name: Optional[str] = None
    rm22_weight: Optional[float] = None

    rm23_name: Optional[str] = None
    rm23_weight: Optional[float] = None

    rm24_name: Optional[str] = None
    rm24_weight: Optional[float] = None

    rm25_name: Optional[str] = None
    rm25_weight: Optional[float] = None

    rm26_name: Optional[str] = None
    rm26_weight: Optional[float] = None

    rm27_name: Optional[str] = None
    rm27_weight: Optional[float] = None

    rm28_name: Optional[str] = None
    rm28_weight: Optional[float] = None

    rm29_name: Optional[str] = None
    rm29_weight: Optional[float] = None

    rm30_name: Optional[str] = None
    rm30_weight: Optional[float] = None

    protein: Optional[float] = None
    fat: Optional[float] = None
    fiber: Optional[float] = None
    ash: Optional[float] = None
    calcium: Optional[float] = None
    phosphorus: Optional[float] = None
    salt: Optional[float] = None

    hm_retention: Optional[float] = None
    mixer_moisture: Optional[float] = None
    conditioner_moisture: Optional[float] = None
    moisture_addition: Optional[float] = None
    final_feed_moisture: Optional[float] = None
    water_activity: Optional[float] = None
    hardness: Optional[float] = None
    pellet_diameter: Optional[float] = None
    fines: Optional[float] = None


class ProductionBatchResponse(ProductionBatchCreate):
    id: int

    batch_status: str

    batch_started_at: Optional[datetime] = None
    batch_completed_at: Optional[datetime] = None

    rm_deducted: bool
    stock_added: bool

    rm_shortage_flag: bool
    rm_shortage_details: Optional[str] = None

    created_at: datetime
    last_modified_at: Optional[datetime] = None

    class Config:
        from_attributes = True