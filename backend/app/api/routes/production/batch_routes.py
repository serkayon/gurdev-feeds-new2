"""Production batch list, detail, update, and mark-complete endpoints."""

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

from app.models.plc import MachineState

from .blueprint import production_bp
from .helpers import *  # noqa: F403

@production_bp.get("/batches")
def list_batches():
    """List batches."""
    try:
        date = parse_datetime(request.args.get("date"), "date")
        from_date = parse_datetime(request.args.get("from_date"), "from_date")
        to_date = parse_datetime(request.args.get("to_date"), "to_date")
    except ValueError as exc:
        return error(str(exc))
    product_name = request.args.get("product_name")

    with db_session() as db:
        machine_state = get_or_create_machine_state(db)
        sync_active_batch_progress(db, machine_state=machine_state)
        active_batch_id = machine_state.active_batch_id

        query = select(ProductionBatch)
        if date:
            start = date.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=1)
            query = query.where(ProductionBatch.date >= start, ProductionBatch.date < end)
        if from_date:
            query = query.where(ProductionBatch.date >= from_date)
        if to_date:
            query = query.where(ProductionBatch.date <= to_date)
        if product_name:
            query = query.where(ProductionBatch.recipe_name == product_name)
        query = query.order_by(ProductionBatch.date.desc())

        batches = db.execute(query).scalars().all()
        out = []
        for batch in batches:
            has_report = _batch_has_report(batch)
            out.append(
                serialize_batch(
                    batch,
                    has_report=has_report,
                    is_active=batch.id == active_batch_id)
            )
    return jsonify(out)

# Lists batches filtered by period and product.

@production_bp.get("/batches/filtered/<period>/<path:product_name>")
def list_batches_by_period(period: str, product_name: str):
    """List batches by period."""
    try:
        from_date, to_date = resolve_period_range(
            period,
            from_date_raw=request.args.get("from_date"),
            to_date_raw=request.args.get("to_date"))
    except ValueError as exc:
        return error(str(exc))
    normalized_product_name = _normalize_filter_token(product_name)

    with db_session() as db:
        machine_state = get_or_create_machine_state(db)
        sync_active_batch_progress(db, machine_state=machine_state)
        active_batch_id = machine_state.active_batch_id

        query = select(ProductionBatch)
        query = query.where(ProductionBatch.date >= from_date)
        query = query.where(ProductionBatch.date <= to_date)
        if normalized_product_name:
            query = query.where(ProductionBatch.recipe_name == normalized_product_name)
        query = query.order_by(ProductionBatch.date.desc())

        batches = db.execute(query).scalars().all()
        out = []
        for batch in batches:
            has_report = _batch_has_report(batch)
            out.append(
                serialize_batch(
                    batch,
                    has_report=has_report,
                    is_active=batch.id == active_batch_id)
            )
    return jsonify(out)

# Returns aggregate production summary for period/product filters.

@production_bp.get("/batches/summary/<period>/<path:product_name>")
def summarize_batches_by_period(period: str, product_name: str):
    """Summarize batches by period."""
    try:
        from_date, to_date = resolve_period_range(
            period,
            from_date_raw=request.args.get("from_date"),
            to_date_raw=request.args.get("to_date"))
    except ValueError as exc:
        return error(str(exc))
    normalized_product_name = _normalize_filter_token(product_name)

    with db_session() as db:
        machine_state = get_or_create_machine_state(db)
        sync_active_batch_progress(db, machine_state=machine_state)

        query = select(ProductionBatch)
        query = query.where(ProductionBatch.date >= from_date)
        query = query.where(ProductionBatch.date <= to_date)
        if normalized_product_name:
            query = query.where(ProductionBatch.recipe_name == normalized_product_name)

        rows = db.execute(query).scalars().all()
        total_batches = len(rows)
        total_production_kg = sum(float(row.output or 0) for row in rows)

    return jsonify(
        {
            "period": str(period),
            "product_name": normalized_product_name or "all",
            "from_date": from_date.isoformat() + "Z",
            "to_date": to_date.isoformat() + "Z",
            "total_batches": total_batches,
            "total_production_kg": total_production_kg,
        }
    )

# Creates a standard production batch and related material mappings.

@production_bp.post("/batches")
def create_batch():
    """Create batch."""
    return error(
        "Batch creation from backend is disabled. Create batches from N720 ingestion flow.",
        410,
    )

# Creates a production batch from HMI-oriented payload workflow.
@production_bp.post("/batches/<int:batch_id>/mark-complete")
def mark_batch_complete(batch_id: int):
    """Mark batch complete."""
    with db_session() as db:
        machine_state = get_or_create_machine_state(db)
        sync_active_batch_progress(db, machine_state=machine_state)

        batch = (
            db.execute(
                select(ProductionBatch).where(
                    ProductionBatch.id == batch_id)
            )
            .scalars()
            .one_or_none()
        )
        if not batch:
            return error("Batch not found", 404)

        if machine_state.active_batch_id == batch.id:
            return error("Active running batch cannot be marked complete. Stop it first.")

        status = (batch.hmi_status or "").strip().lower()
        if status in {RUN_STATUS_PENDING, RUN_STATUS_STOPPED}:
            eligible, detail = evaluate_mark_complete_eligibility(
                db=db,
                batch=batch)
            if not eligible:
                batch.rm_shortage_flag = True
                batch.rm_shortage_detail = detail
                return error(detail or "Insufficient raw material stock for completion.")
            batch.rm_shortage_flag = False
            batch.rm_shortage_detail = None

        if status != RUN_STATUS_COMPLETED:
            now = utc_now()
            planned_count = normalize_batch_count(batch.batch_size)
            completed_count = max(0, int(batch.hmi_completed_count or 0))
            if planned_count > 0:
                completed_count = min(completed_count, planned_count)
            batch.hmi_completed_count = completed_count
            if batch.hmi_started_at is None:
                batch.hmi_started_at = now
            if batch.hmi_completed_at is None:
                batch.hmi_completed_at = now
            batch.hmi_status = RUN_STATUS_COMPLETED
            batch.last_modified_at = now

        warning_detail = finalize_batch_runtime_state(
            db=db,
            batch=batch)

        posted_now = try_post_batch_stock(db, batch=batch)
        if posted_now:
            rebuild_feed_stock_ledger(db=db)
        _refresh_material_total_quantity(db, batch=batch)
        has_report = _batch_has_report(batch)
        db.flush()
        response_payload = {
            "batch": serialize_batch(
                batch,
                has_report=has_report,
                is_active=batch.id == machine_state.active_batch_id)
        }
        if warning_detail:
            response_payload["warning"] = (
                "Batch finalized with stock warning. "
                f"{warning_detail}"
            )
        return jsonify(response_payload)


# Returns whether a batch can be marked complete and why.

@production_bp.get("/batches/<int:batch_id>/mark-complete-eligibility")
def get_mark_complete_eligibility(batch_id: int):
    """Get mark complete eligibility."""
    with db_session() as db:
        machine_state = get_or_create_machine_state(db)
        sync_active_batch_progress(db, machine_state=machine_state)

        batch = (
            db.execute(
                select(ProductionBatch).where(
                    ProductionBatch.id == batch_id)
            )
            .scalars()
            .one_or_none()
        )
        if not batch:
            return error("Batch not found", 404)

        if machine_state.active_batch_id == batch.id:
            return jsonify(
                {
                    "allowed": False,
                    "detail": "Active running batch cannot be marked complete. Stop it first.",
                }
            )

        status = (batch.hmi_status or "").strip().lower()
        if status not in {RUN_STATUS_PENDING, RUN_STATUS_STOPPED}:
            return jsonify(
                {
                    "allowed": False,
                    "detail": "Only pending/stopped batches can be marked complete.",
                }
            )

        eligible, detail = evaluate_mark_complete_eligibility(
            db=db,
            batch=batch)
        return jsonify({"allowed": eligible, "detail": detail})

# Returns full details for one production batch.

@production_bp.get("/batches/<int:batch_id>")
def get_batch(batch_id: int):
    """Get batch."""
    with db_session() as db:
        machine_state = get_or_create_machine_state(db)
        sync_active_batch_progress(db, machine_state=machine_state)
        batch = (
            db.execute(
                select(ProductionBatch).where(
                    ProductionBatch.id == batch_id)
            )
            .scalars()
            .one_or_none()
        )
        if not batch:
            return error("Batch not found", 404)

        return jsonify(
            {
                "batch": serialize_batch(
                    batch,
                    has_report=_batch_has_report(batch),
                    is_active=batch.id == machine_state.active_batch_id),
                "report": serialize_report(batch) if _batch_has_report(batch) else None,
                "materials": [
                    serialize_batch_material(row)
                    for row in batch_material_rows(batch)
                ],
            }
        )

# Updates editable batch detail fields and dependent values.

@production_bp.put("/batches/<int:batch_id>/details")
def update_batch_details(batch_id: int):
    """Update batch details."""
    try:
        payload = json_body()
    except ValueError as exc:
        return error(str(exc))

    try:
        with db_session() as db:
            batch = (
                db.execute(
                    select(ProductionBatch).where(
                        ProductionBatch.id == batch_id)
                )
                .scalars()
                .one_or_none()
            )
            if not batch:
                return error("Batch not found", 404)

            batch_updated = False
            rm_stock_rebuild_required = False
            feed_stock_rebuild_required = False

            if "date" in payload:
                try:
                    raw_date = payload.get("date")
                    parsed_date = parse_datetime(raw_date, "date")
                except ValueError as exc:
                    return error(str(exc))
                if parsed_date is None:
                    return error("date is required")
                # Date-only edits from UI should keep the original app-local time-of-day.
                if _is_date_only_payload(raw_date) and batch.date is not None:
                    app_date = from_db_time(parsed_date).date()
                    app_time = from_db_time(batch.date).time()
                    parsed_date = to_db_time(
                        datetime.combine(app_date, app_time, tzinfo=APP_TIMEZONE)
                    )
                batch.date = parsed_date
                batch_updated = True
                rm_stock_rebuild_required = True
                feed_stock_rebuild_required = bool(batch.stock_posted)

            if "batch_no" in payload:
                try:
                    parsed_batch_no = _parse_batch_no(payload.get("batch_no"), fallback=str(batch.id))
                except ValueError as exc:
                    return error(str(exc))
                if _batch_no_exists(db, parsed_batch_no, exclude_batch_id=batch.id):
                    return error("batch_no already exists. Use a unique batch number.")
                batch.batch_no = parsed_batch_no
                batch_updated = True

            selected_recipe_materials: list[dict] | None = None
            if "product_name" in payload:
                product_name = str(payload.get("product_name") or "").strip()
                try:
                    product_name = _resolve_product_type_name(
                        db,
                        product_name,
                        required_field=True)
                except ValueError as exc:
                    return error(str(exc))
                batch.product_name = product_name
                batch_updated = True
                feed_stock_rebuild_required = bool(batch.stock_posted)

            if "recipe_id" in payload:
                recipe_id_raw = payload.get("recipe_id")
                if recipe_id_raw in (None, ""):
                    batch.recipe_type = None
                else:
                    try:
                        recipe_id = _parse_hmi_recipe_id(recipe_id_raw)
                    except ValueError as exc:
                        return error(str(exc))
                    selected_recipe = db.get(Recipe, recipe_id)
                    if selected_recipe is None:
                        return error("Recipe not found")
                    batch.recipe_type = str(selected_recipe.name or "").strip() or f"Recipe {selected_recipe.id}"
                    selected_recipe_materials = recipe_material_payload(selected_recipe)
                batch_updated = True

            parsed_materials: list[dict] | None = None
            if "materials" in payload:
                try:
                    parsed_materials = _parse_materials(payload.get("materials"))
                except ValueError as exc:
                    return error(str(exc))
            elif selected_recipe_materials is not None:
                parsed_materials = selected_recipe_materials

            if "batch_size" in payload:
                try:
                    batch_size_value = parse_float(payload, "batch_size")
                except ValueError as exc:
                    return error(str(exc))
                if batch_size_value is None or batch_size_value <= 0:
                    return error("batch_size must be greater than 0")
                batch.batch_size = batch_size_value
                batch_updated = True
                rm_stock_rebuild_required = True

            if "mop" in payload:
                try:
                    batch.mop = parse_float(payload, "mop")
                except ValueError as exc:
                    return error(str(exc))
                batch_updated = True

            if "water" in payload:
                try:
                    batch.water = parse_float(payload, "water")
                except ValueError as exc:
                    return error(str(exc))
                batch_updated = True

            if "num_bags" in payload or "weight_per_bag" in payload:
                utilized_count = max(0, int(batch.hmi_completed_count or 0))
                if normalize_batch_count(batch.batch_size) > 0 and utilized_count <= 0:
                    return error("Bag details can be entered only after utilized batch count is greater than 0.")
                candidate_num_bags = (
                    parse_float(payload, "num_bags")
                    if "num_bags" in payload
                    else float(batch.num_bags or 0)
                )
                candidate_weight_per_bag = (
                    parse_float(payload, "weight_per_bag")
                    if "weight_per_bag" in payload
                    else float(batch.weight_per_bag or 0)
                )
                if candidate_num_bags is None or candidate_num_bags <= 0:
                    return error("num_bags must be greater than 0")
                if candidate_weight_per_bag is None or candidate_weight_per_bag <= 0:
                    return error("weight_per_bag must be greater than 0")
                batch.num_bags = candidate_num_bags
                batch.weight_per_bag = candidate_weight_per_bag
                batch.output = candidate_num_bags * candidate_weight_per_bag
                batch_updated = True
                feed_stock_rebuild_required = bool(batch.stock_posted)

            if "output" in payload:
                if "num_bags" not in payload and "weight_per_bag" not in payload:
                    try:
                        output_value = parse_float(payload, "output")
                    except ValueError as exc:
                        return error(str(exc))
                    if output_value is None or output_value <= 0:
                        return error("output must be greater than 0")
                    batch.output = output_value
                    batch_updated = True
                    feed_stock_rebuild_required = bool(batch.stock_posted)

            if parsed_materials is not None:
                set_batch_material_rows(batch, parsed_materials)
                db.flush()
                rm_stock_rebuild_required = True
                batch_updated = True

            if rm_stock_rebuild_required:
                # Session is configured with autoflush=False; flush model edits
                # before rebuilding ledger queries from batch/material tables.
                db.flush()
                rebuild_rm_stock_ledger(db=db)

            if batch_updated:
                batch.last_modified_at = utc_now()

            posted_now = try_post_batch_stock(db, batch=batch)
            if posted_now:
                feed_stock_rebuild_required = True
            if feed_stock_rebuild_required:
                # Ensure modified batch fields (date/product/output/stock_posted)
                # are visible to rebuild queries in this same transaction.
                db.flush()
                rebuild_feed_stock_ledger(db=db)
            _refresh_material_total_quantity(db, batch=batch)
            machine_state = get_or_create_machine_state(db)
            has_report = _batch_has_report(batch)
            db.flush()
            return jsonify(
                {
                    "batch": serialize_batch(
                        batch,
                        has_report=has_report,
                        is_active=batch.id == machine_state.active_batch_id),
                    "materials": [
                        serialize_batch_material(row)
                        for row in batch_material_rows(batch)
                    ],
                    "stock_posted": bool(batch.stock_posted),
                    "rm_reduced": bool(batch.rm_reduced),
                }
            )
    except ValueError as exc:
        return error(str(exc))

