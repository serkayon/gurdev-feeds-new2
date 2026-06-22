"""Helpers for recipe, batch, and dispatch wide-column (rm1..rm30) row access."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.models.dispatch import DispatchEntry
from app.models.production import ProductionBatch


@dataclass
class BatchMaterialRow:
    id: int
    batch_id: int
    rm_name: str
    quantity: float
    total_quantity: float | None = None
    created_at: datetime | None = None


@dataclass
class DispatchProductRow:
    id: int
    product_type: str
    num_bags: float
    weight_per_bag: float
    total_weight: float


# Builds material rows from a production batch wide-column layout.
def batch_material_rows(batch: ProductionBatch) -> list[BatchMaterialRow]:
    """Batch material rows."""
    rows: list[BatchMaterialRow] = []
    utilized = float(batch.batch_utilized or 0)
    for index in range(1, 31):
        rm_name = str(getattr(batch, f"rm{index}_name", "") or "").strip()
        quantity = getattr(batch, f"rm{index}_weight", None)
        if not rm_name or quantity in (None, ""):
            continue
        qty = float(quantity or 0)
        rows.append(
            BatchMaterialRow(
                id=index,
                batch_id=batch.id,
                rm_name=rm_name,
                quantity=qty,
                total_quantity=(qty * utilized) if utilized > 0 else None,
                created_at=batch.created_at,
            )
        )
    return rows


# Writes material list into production batch rm1..rm30 columns.
def set_batch_material_rows(batch: ProductionBatch, materials: list[dict]) -> None:
    """Set batch material rows."""
    for index in range(1, 31):
        setattr(batch, f"rm{index}_name", None)
        setattr(batch, f"rm{index}_weight", None)

    for index, material in enumerate(materials[:30], start=1):
        setattr(batch, f"rm{index}_name", str(material.get("rm_name") or "").strip() or None)
        setattr(batch, f"rm{index}_weight", float(material.get("quantity") or 0))


# Converts recipe rm columns into a list of material dicts.
def recipe_material_payload(recipe) -> list[dict]:
    """Recipe material payload."""
    rows: list[dict] = []
    for index in range(1, 31):
        rm_name = str(getattr(recipe, f"rm{index}_name", "") or "").strip()
        quantity = getattr(recipe, f"rm{index}_weight", None)
        if not rm_name or quantity in (None, ""):
            continue
        qty = float(quantity or 0)
        if qty <= 0:
            continue
        rows.append({"rm_name": rm_name, "quantity": qty})
    return rows


# Builds product rows from dispatch entry wide-column layout.
def dispatch_product_rows(entry: DispatchEntry) -> list[DispatchProductRow]:
    """Dispatch product rows."""
    rows: list[DispatchProductRow] = []
    for index in range(1, 21):
        name = str(getattr(entry, f"product{index}_name", "") or "").strip()
        total_weight = getattr(entry, f"product{index}_total_weight", None)
        if not name:
            continue
        bags = float(getattr(entry, f"product{index}_bags", 0) or 0)
        weight_per_bag = float(getattr(entry, f"product{index}_weight_per_bag", 0) or 0)
        if total_weight in (None, ""):
            total_weight = bags * weight_per_bag
        rows.append(
            DispatchProductRow(
                id=index,
                product_type=name,
                num_bags=bags,
                weight_per_bag=weight_per_bag,
                total_weight=float(total_weight or 0),
            )
        )
    return rows


# Writes product list into dispatch entry product1..product20 columns.
def set_dispatch_product_rows(entry: DispatchEntry, products: list[dict]) -> None:
    """Set dispatch product rows."""
    for index in range(1, 21):
        setattr(entry, f"product{index}_name", None)
        setattr(entry, f"product{index}_bags", None)
        setattr(entry, f"product{index}_weight_per_bag", None)
        setattr(entry, f"product{index}_total_weight", None)

    for index, product in enumerate(products[:20], start=1):
        setattr(entry, f"product{index}_name", str(product.get("product_type") or "").strip() or None)
        setattr(entry, f"product{index}_bags", float(product.get("num_bags") or 0))
        setattr(entry, f"product{index}_weight_per_bag", float(product.get("weight_per_bag") or 0))
        setattr(entry, f"product{index}_total_weight", float(product.get("total_weight") or 0))
