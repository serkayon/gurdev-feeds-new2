from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class RawMaterialEntryCreate(BaseModel):
    date: Optional[datetime] = None

    rno: Optional[str] = None
    r_name: str

    supplier: Optional[str] = None
    challan_no: Optional[str] = None
    vehicle_no: Optional[str] = None

    total_weight: float

    remarks: Optional[str] = None

    protein: Optional[float] = None
    fat: Optional[float] = None
    fiber: Optional[float] = None
    ash: Optional[float] = None
    calcium: Optional[float] = None
    phosphorus: Optional[float] = None
    salt: Optional[float] = None
    moisture: Optional[float] = None

    fungus: Optional[str] = None
    broke: Optional[str] = None
    water_damage: Optional[str] = None
    small: Optional[str] = None
    dunkey: Optional[str] = None
    fm: Optional[str] = None
    maize_count: Optional[str] = None
    colour: Optional[str] = None
    smell: Optional[str] = None


class RawMaterialEntryResponse(BaseModel):
    id: int

    entry_code: Optional[str] = None

    date: Optional[datetime] = None

    rno: Optional[str] = None
    r_name: str

    supplier: Optional[str] = None
    challan_no: Optional[str] = None
    vehicle_no: Optional[str] = None

    total_weight: float

    remarks: Optional[str] = None

    protein: Optional[float] = None
    fat: Optional[float] = None
    fiber: Optional[float] = None
    ash: Optional[float] = None
    calcium: Optional[float] = None
    phosphorus: Optional[float] = None
    salt: Optional[float] = None
    moisture: Optional[float] = None

    fungus: Optional[str] = None
    broke: Optional[str] = None
    water_damage: Optional[str] = None
    small: Optional[str] = None
    dunkey: Optional[str] = None
    fm: Optional[str] = None
    maize_count: Optional[str] = None
    colour: Optional[str] = None
    smell: Optional[str] = None

    created_at: datetime
    last_modified_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class RawMaterialTypeResponse(BaseModel):
    id: int
    rno: str
    name: Optional[str] = None
    stock: float

    created_at: datetime
    last_modified_at: Optional[datetime] = None

    class Config:
        from_attributes = True