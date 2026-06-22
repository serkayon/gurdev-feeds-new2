"""Shared helpers for production route handlers."""

import re
from datetime import datetime, timedelta
import math

from sqlalchemy import select

from ...blueprint_compat import Response, jsonify, request
from ...common import (
    db_session,
    error,
    json_body,
    parse_datetime,
    parse_float,
    resolve_period_range,
    required,
    serialize_batch,
    serialize_batch_material,
    serialize_report,
)
from app.models.config import Recipe
from app.models.plc import PLCProcessData
from app.models.production import ProductionBatch
from app.services.material_row_helpers import (
    batch_material_rows,
    recipe_material_payload,
    set_batch_material_rows,
)
from app.services.plc.state import get_or_create_machine_state
from app.services.production_runtime import (
    evaluate_mark_complete_eligibility,
    RUN_STATUS_COMPLETED,
    RUN_STATUS_PENDING,
    RUN_STATUS_RUNNING,
    RUN_STATUS_STOPPED,
    finalize_batch_runtime_state,
    normalize_batch_count,
    sync_active_batch_progress,
    try_post_batch_stock,
)
from app.services.stock import (
    calculate_rm_consumption_quantity,
    collect_rm_shortages,
    format_rm_shortage_message,
    rebuild_feed_stock_ledger,
    rebuild_rm_stock_ledger,
    resolve_effective_batch_run_count,
)
from app.utils.timezone import APP_TIMEZONE, from_db_time, to_db_time, utc_now
from app.utils.export import (
    export_batch_consumption_report_excel,
    export_batch_consumption_report_pdf,
    export_batch_report_excel,
    export_batch_report_pdf,
    export_production_report_excel,
    export_production_report_pdf,
    export_table_to_csv,
)

_DATE_ONLY_INPUT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_MIDNIGHT_DATETIME_INPUT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T00:00:00(?:\.0+)?$")

# Detects whether incoming date payload is date-only (no time component).

def _is_date_only_payload(raw_value: object) -> bool:
    """Is date only payload."""
    if not isinstance(raw_value, str):
        return False
    value = raw_value.strip()
    if not value:
        return False
    return bool(
        _DATE_ONLY_INPUT_RE.fullmatch(value)
        or _MIDNIGHT_DATETIME_INPUT_RE.fullmatch(value)
    )

# Parses and normalizes batch number values with fallback behavior.

def _parse_batch_no(raw_value: object, fallback: str | None = None) -> str:
    """Parse batch no."""
    if raw_value in (None, ""):
        return fallback or ""
    value = str(raw_value).strip()
    if not value:
        return fallback or ""
    if len(value) > 64:
        raise ValueError("batch_no must be 64 characters or fewer")
    return value

# Returns display-friendly batch number string for UI/API.

def _display_batch_no(batch: ProductionBatch) -> str:
    """Display batch no."""
    return _parse_batch_no(batch.batch_no, fallback=str(batch.id))

# Computes PLC time window boundaries corresponding to a batch run.

def _resolve_batch_plc_window(batch: ProductionBatch) -> tuple[datetime, datetime]:
    """Resolve batch plc window."""
    start = batch.hmi_started_at or batch.date or batch.created_at or utc_now()
    status = (batch.hmi_status or "").strip().lower()

    if batch.hmi_completed_at is not None:
        end = batch.hmi_completed_at
    elif status in (RUN_STATUS_COMPLETED, RUN_STATUS_STOPPED):
        end = batch.last_modified_at or start
    else:
        end = utc_now()

    if end < start:
        end = start
    return start, end

# Calculates resolved utilized count value for a production batch.

def _resolved_batch_utilized_count(batch: ProductionBatch) -> float:
    """Resolved batch utilized count."""
    return resolve_effective_batch_run_count(
        batch_size=batch.batch_size,
        hmi_completed_count=batch.hmi_completed_count,
        hmi_status=batch.hmi_status,
        rm_shortage_flag=batch.rm_shortage_flag)

# Recomputes and persists total material quantity for a batch.

def _refresh_material_total_quantity(db, *, batch: ProductionBatch) -> None:
    """Refresh material total quantity."""
    return None


PLC_PROCESS_STATUS_RUNNING = 100
PLC_PROCESS_STATUS_STOPPED = 0


def _plc_batch_id_for_report(batch: ProductionBatch) -> int | None:
    """Plc batch id for report."""
    try:
        return int(_display_batch_no(batch).strip())
    except (TypeError, ValueError):
        return None


def _fetch_process_plc_rows_for_batch(
    db,
    batch: ProductionBatch,
) -> tuple[list[PLCProcessData], datetime, datetime]:
    """Fetch process plc rows for batch."""
    batch_start, batch_end = _resolve_batch_plc_window(batch)
    plc_batch_id = _plc_batch_id_for_report(batch)

    running_query = (
        select(PLCProcessData)
        .where(PLCProcessData.process_status == PLC_PROCESS_STATUS_RUNNING)
        .order_by(PLCProcessData.recorded_at.asc())
    )
    stop_query = (
        select(PLCProcessData)
        .where(PLCProcessData.process_status == PLC_PROCESS_STATUS_STOPPED)
        .order_by(PLCProcessData.recorded_at.desc())
        .limit(1)
    )

    stop_row: PLCProcessData | None = None

    if plc_batch_id is not None:
        rows = list(
            db.execute(
                running_query.where(PLCProcessData.batch_id == plc_batch_id)
            )
            .scalars()
            .all()
        )
        if rows:
            stop_row = db.execute(
                stop_query.where(PLCProcessData.batch_id == plc_batch_id)
            ).scalar_one_or_none()
            end_ts = (
                stop_row.recorded_at
                if stop_row is not None
                else rows[-1].recorded_at
            )
            return rows, rows[0].recorded_at, end_ts

    rows = list(
        db.execute(
            running_query.where(
                PLCProcessData.recorded_at >= batch_start,
                PLCProcessData.recorded_at <= batch_end,
            )
        )
        .scalars()
        .all()
    )
    if rows:
        stop_row = db.execute(
            stop_query.where(
                PLCProcessData.recorded_at >= batch_start,
                PLCProcessData.recorded_at <= batch_end,
            )
        ).scalar_one_or_none()
        end_ts = (
            stop_row.recorded_at
            if stop_row is not None
            else rows[-1].recorded_at
        )
        return rows, rows[0].recorded_at, end_ts

    if batch.hmi_completed_at is not None:
        batch_end = batch.hmi_completed_at
    return [], batch_start, batch_end


def _batch_has_report(batch: ProductionBatch) -> bool:
    """Batch has report."""
    return any(
        getattr(batch, field, None) is not None
        for field in [
            "protein",
            "fat",
            "fiber",
            "ash",
            "calcium",
            "phosphorus",
            "salt",
            "hm_retention",
            "mixer_moisture",
            "conditioner_moisture",
            "moisture_addition",
            "final_feed_moisture",
            "water_activity",
            "hardness",
            "pellet_diameter",
            "fines",
        ]
    )

# Validates and normalizes production material list payload rows.

def _parse_materials(raw_materials: object) -> list[dict]:
    """Parse materials."""
    if not isinstance(raw_materials, list) or len(raw_materials) == 0:
        raise ValueError("materials is required and must be a non-empty list")

    parsed: list[dict] = []
    for index, item in enumerate(raw_materials, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"materials[{index}] must be an object")

        raw_id = item.get("id")
        material_id: int | None = None
        if raw_id not in (None, ""):
            try:
                material_id = int(raw_id)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"materials[{index}].id must be an integer") from exc
            if material_id <= 0:
                raise ValueError(f"materials[{index}].id must be greater than 0")

        rm_name = str(item.get("rm_name") or "").strip()
        if not rm_name:
            raise ValueError(f"materials[{index}].rm_name is required")

        try:
            quantity = float(item.get("quantity"))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"materials[{index}].quantity must be a number") from exc
        if quantity <= 0:
            raise ValueError(f"materials[{index}].quantity must be greater than 0")

        parsed.append({"id": material_id, "rm_name": rm_name, "quantity": quantity})
    return parsed

# Parses output bag metrics and validates required output fields.

def _parse_bag_output_fields(payload: dict, *, required_fields: bool) -> tuple[float, float, float]:
    """Parse bag output fields."""
    num_bags = parse_float(payload, "num_bags", required_field=required_fields)
    weight_per_bag = parse_float(payload, "weight_per_bag", required_field=required_fields)

    if num_bags is None or weight_per_bag is None:
        raise ValueError("num_bags and weight_per_bag are required")
    if num_bags <= 0:
        raise ValueError("num_bags must be greater than 0")
    if weight_per_bag <= 0:
        raise ValueError("weight_per_bag must be greater than 0")

    output_value = num_bags * weight_per_bag
    if output_value <= 0:
        raise ValueError("output must be greater than 0")
    return num_bags, weight_per_bag, output_value

# Parses HMI batch count input into valid integer.

def _parse_hmi_batch_count(raw_value: object) -> int:
    """Parse hmi batch count."""
    try:
        value = int(raw_value)
    except (TypeError, ValueError) as exc:
        raise ValueError("batch_count must be an integer") from exc
    if value <= 0:
        raise ValueError("batch_count must be greater than 0")
    return value

# Parses HMI batch duration input into valid numeric duration.

def _parse_hmi_duration(raw_value: object) -> float:
    """Parse hmi duration."""
    try:
        value = float(raw_value)
    except (TypeError, ValueError) as exc:
        raise ValueError("duration_per_count_seconds must be a number") from exc
    if value <= 0:
        raise ValueError("duration_per_count_seconds must be greater than 0")
    return value

# Checks whether a batch number already exists under configured scope constraints.

def _batch_no_exists(
    db,
    batch_no: str,
    *,
    exclude_batch_id: int | None = None) -> bool:
    """Batch no exists."""
    normalized = str(batch_no or "").strip()
    if not normalized:
        return False

    query = select(ProductionBatch.id).where(
        ProductionBatch.batch_no.is_not(None),
        ProductionBatch.batch_no.ilike(normalized))
    if exclude_batch_id is not None:
        query = query.where(ProductionBatch.id != exclude_batch_id)
    return db.execute(query.limit(1)).first() is not None

# Generates the next suggested batch number for HMI flow.

def _suggest_next_hmi_batch_no(db) -> str:
    """Suggest next hmi batch no."""
    from app.services.id_codes import generate_batch_no

    return generate_batch_no(db, utc_now())

# Normalizes list filter tokens for period/product filtering.

def _normalize_filter_token(raw_value: str | None) -> str | None:
    """Normalize filter token."""
    value = str(raw_value or "").strip()
    if not value:
        return None
    if value.lower() in {"all", "any", "*", "none", "null"}:
        return None
    return value

# Parses recipe id from HMI payload with validation.

def _parse_hmi_recipe_id(raw_value: object) -> int:
    """Parse hmi recipe id."""
    try:
        value = int(raw_value)
    except (TypeError, ValueError) as exc:
        raise ValueError("recipe_id must be an integer") from exc
    if value <= 0:
        raise ValueError("recipe_id must be greater than 0")
    return value

# Resolves product type input to canonical product type name.

def _resolve_product_type_name(db, raw_value: object, *, required_field: bool) -> str:
    """Resolve product type name."""
    product_name = str(raw_value or "").strip()
    if not product_name:
        if required_field:
            raise ValueError("product_name is required")
        return ""
    product_type = (
        db.execute(select(Recipe).where(Recipe.name == product_name))
        .scalars()
        .one_or_none()
    )
    if product_type is None:
        raise ValueError("Invalid product_name. Select a valid product type.")
    return str(product_type.name or "").strip()

# Resolve HMI recipe selection and return the recipe type/name to persist.
# If recipe master row is missing, still allow batch start using a stable
# fallback product name so HMI remains single-direction and resilient.

def _resolve_hmi_recipe_identity(db, recipe_id: int) -> tuple[Recipe | None, str]:
    """Resolve hmi recipe identity."""
    recipe = db.get(Recipe, recipe_id)
    if recipe is not None:
        recipe_name = str(recipe.name or "").strip()
        return recipe, (recipe_name or f"Recipe {recipe_id}")
    return None, f"Recipe {recipe_id}"

# Finds canonical product type name that matches a candidate string.

def _resolve_matching_product_type_name(db, candidate_name: str) -> str:
    """Resolve matching product type name."""
    normalized_name = str(candidate_name or "").strip()
    if not normalized_name:
        return ""

    product_type = (
        db.execute(select(Recipe).where(Recipe.name == normalized_name))
        .scalars()
        .one_or_none()
    )
    if product_type is None:
        return ""
    return str(product_type.name or "").strip()

# Converts recipe materials into batch material payload structure.

def _collect_recipe_material_payload(recipe: Recipe | None) -> list[dict]:
    """Collect recipe material payload."""
    if recipe is None:
        return []
    return recipe_material_payload(recipe)

# Exported for route modules via `from .helpers import *`.
__all__ = [
    "_batch_has_report",
    "_batch_no_exists",
    "_collect_recipe_material_payload",
    "_display_batch_no",
    "_fetch_process_plc_rows_for_batch",
    "_is_date_only_payload",
    "_normalize_filter_token",
    "_parse_bag_output_fields",
    "_parse_batch_no",
    "_parse_hmi_batch_count",
    "_parse_hmi_duration",
    "_parse_hmi_recipe_id",
    "_parse_materials",
    "_plc_batch_id_for_report",
    "_refresh_material_total_quantity",
    "_resolve_batch_plc_window",
    "_resolve_hmi_recipe_identity",
    "_resolve_matching_product_type_name",
    "_resolve_product_type_name",
    "_resolved_batch_utilized_count",
    "_suggest_next_hmi_batch_no",
]
