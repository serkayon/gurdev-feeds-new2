"""Production report submission and consumption listing."""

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

from .blueprint import production_bp
from .helpers import *  # noqa: F403

@production_bp.post("/report")
def submit_production_report():
    """Submit production report."""
    try:
        payload = json_body()
        batch_id = int(required(payload, "batch_id"))
    except (ValueError, TypeError) as exc:
        return error(str(exc))

    try:
        with db_session() as db:
            batch = db.get(ProductionBatch, batch_id)
            if not batch:
                return error("Batch not found", 404)

            report_fields = [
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
            for field in report_fields:
                if field in payload:
                    setattr(batch, field, parse_float(payload, field))

            batch.last_modified_at = utc_now()
            db.flush()
            return jsonify(
                {
                    "id": batch.id,
                    "batch_id": batch_id,
                    "stock_posted": bool(batch.stock_posted),
                    "rm_reduced": bool(batch.rm_reduced),
                }
            )
    except ValueError as exc:
        return error(str(exc))

# Returns material consumption report data for analysis/export.

@production_bp.get("/consumption")
def consumption_report():
    """Consumption report."""
    try:
        from_date = parse_datetime(request.args.get("from_date"), "from_date")
        to_date = parse_datetime(request.args.get("to_date"), "to_date")
    except ValueError as exc:
        return error(str(exc))

    with db_session() as db:
        query = (
            select(ProductionBatch)
            
            .order_by(ProductionBatch.date.desc(), ProductionBatch.id.desc())
        )
        if from_date:
            query = query.where(ProductionBatch.date >= from_date)
        if to_date:
            query = query.where(ProductionBatch.date <= to_date)
        batches = db.execute(query).scalars().all()

        rows: list[dict] = []
        for batch in batches:
            total_batch = resolve_effective_batch_run_count(
                batch_size=batch.batch_size,
                hmi_completed_count=batch.hmi_completed_count,
                hmi_status=batch.hmi_status,
                rm_shortage_flag=batch.rm_shortage_flag)
            batch_rows = batch_material_rows(batch)

            batch_weight_per_run = 0.0
            batch_total_weight = 0.0
            for material in batch_rows:
                weight_per_batch = float(material.quantity or 0)
                if material.total_quantity is not None:
                    total_weight = float(material.total_quantity or 0)
                else:
                    total_weight = calculate_rm_consumption_quantity(
                        weight_per_batch,
                        total_batch)
                batch_weight_per_run += weight_per_batch
                batch_total_weight += total_weight
                rows.append(
                    {
                        "batch_id": batch.id,
                        "batch_no": _display_batch_no(batch),
                        "date": batch.date.strftime("%Y-%m-%d"),
                        "product_name": batch.product_name,
                        "rm_name": material.rm_name,
                        "weight_per_batch": weight_per_batch,
                        "total_batch": total_batch,
                        "total_weight": total_weight,
                        "is_total": False,
                    }
                )

            rows.append(
                {
                    "batch_id": batch.id,
                    "batch_no": _display_batch_no(batch),
                    "date": batch.date.strftime("%Y-%m-%d"),
                    "product_name": batch.product_name,
                    "rm_name": "TOTAL",
                    "weight_per_batch": batch_weight_per_run,
                    "total_batch": total_batch,
                    "total_weight": batch_total_weight,
                    "is_total": True,
                }
            )

    return jsonify(rows)

