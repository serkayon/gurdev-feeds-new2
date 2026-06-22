"""Production and batch report download endpoints."""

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

@production_bp.get("/download")
def download_production():
    """Download production."""
    try:
        from_date = parse_datetime(request.args.get("from_date"), "from_date")
        to_date = parse_datetime(request.args.get("to_date"), "to_date")
    except ValueError as exc:
        return error(str(exc))
    file_format = request.args.get("format", "pdf").lower()

    with db_session() as db:
        query = select(ProductionBatch).order_by(ProductionBatch.date.desc())
        if from_date:
            query = query.where(ProductionBatch.date >= from_date)
        if to_date:
            query = query.where(ProductionBatch.date <= to_date)
        rows = db.execute(query).scalars().all()

    headers = [
        "Date",
        "Batch No",
        "Product",
        "Batch Size",
        "MOP",
        "Water",
        "No. of Bags",
        "Weight/Bag",
        "Output",
    ]
    data_rows = [
        (
            batch.date.strftime("%Y-%m-%d"),
            _display_batch_no(batch),
            batch.product_name,
            batch.batch_size,
            batch.mop or "",
            batch.water or "",
            batch.num_bags or "",
            batch.weight_per_bag or "",
            batch.output)
        for batch in rows
    ]

    if file_format == "csv":
        return Response(
            export_table_to_csv(headers, data_rows),
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=production_report.csv"})
    if file_format in ("excel", "xlsx"):
        return Response(
            export_production_report_excel(headers, data_rows),
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=production_report.xlsx"})
    return Response(
        export_production_report_pdf(headers, data_rows),
        mimetype="application/pdf",
        headers={"Content-Disposition": "attachment; filename=production_report.pdf"})

# Download single batch report
# Exports a single batch production report.

@production_bp.get("/<int:batch_id>/download")
def download_single_batch(batch_id: int):
    """Download single batch."""
    file_format = request.args.get("format", "pdf").lower()

    with db_session() as db:
        batch = (
            db.execute(
                select(ProductionBatch).where(ProductionBatch.id == batch_id)
            )
            .scalars()
            .one_or_none()
        )

        if not batch:
            return error("Batch not found", 404)

        report = batch
        batch_start, batch_end = _resolve_batch_plc_window(batch)

        window_seconds = max(1, int((batch_end - batch_start).total_seconds()))
        window_minutes = max(1, int((window_seconds + 59) // 60))

        if not _batch_has_report(batch):
            return error("Report not available for this batch", 404)

        materials = batch_material_rows(batch)
        total_batch = _resolved_batch_utilized_count(batch)
        for material in materials:
            if material.total_quantity is not None:
                display_quantity = float(material.total_quantity or 0)
            else:
                display_quantity = calculate_rm_consumption_quantity(
                    material.quantity,
                    total_batch)
            setattr(material, "_report_quantity", display_quantity)

        plc_rows, plc_start, plc_end = _fetch_process_plc_rows_for_batch(db, batch)
        batch_start = plc_start
        batch_end = plc_end

        TARGET_ROWS = 500
        total_rows = len(plc_rows)
        if total_rows > TARGET_ROWS:
            step = math.ceil(total_rows / TARGET_ROWS)
            plc_rows = plc_rows[::step]

    headers = [
        "Date",
        "Batch No",
        "Product",
        "Batch Size",
        "MOP",
        "Water",
        "No. of Bags",
        "Weight/Bag",
        "Output",
        "Protein",
        "Fat",
        "Fiber",
        "Ash",
        "Calcium",
        "Phosphorus",
        "Salt",
        "Hardness",
        "Fines",
    ]

    data_rows = [(
        batch.date.strftime("%Y-%m-%d"),
        _display_batch_no(batch),
        batch.product_name,
        batch.batch_size,
        batch.mop or "",
        batch.water or "",
        batch.num_bags or "",
        batch.weight_per_bag or "",
        batch.output,
        report.protein or "",
        report.fat or "",
        report.fiber or "",
        report.ash or "",
        report.calcium or "",
        report.phosphorus or "",
        report.salt or "",
        report.hardness or "",
        report.fines or "")]

    filename = f"batch_{batch_id}_report"

    if file_format == "csv":
        return Response(
            export_table_to_csv(headers, data_rows),
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}.csv"})

    if file_format in ("excel", "xlsx"):
        return Response(
            export_batch_report_excel(headers, data_rows),
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}.xlsx"})

    return Response(
        export_batch_report_pdf(
            batch,
            report,
            materials,
            plc_rows=plc_rows,  # ? Now optimized
            plc_start=batch_start,
            plc_end=batch_end),
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}.pdf"})

# Exports consumption report for one batch.

@production_bp.get("/<int:batch_id>/consumption/download")
def download_batch_consumption_report(batch_id: int):
    """Download batch consumption report."""
    file_format = request.args.get("format", "pdf").lower()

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

        materials = batch_material_rows(batch)

    total_batch = resolve_effective_batch_run_count(
        batch_size=batch.batch_size,
        hmi_completed_count=batch.hmi_completed_count,
        hmi_status=batch.hmi_status,
        rm_shortage_flag=batch.rm_shortage_flag)
    consumption_rows: list[tuple] = []
    total_weight_per_batch = 0.0
    total_weight = 0.0

    for material in materials:
        weight_per_batch = float(material.quantity or 0)
        if material.total_quantity is not None:
            material_total_weight = float(material.total_quantity or 0)
        else:
            material_total_weight = calculate_rm_consumption_quantity(
                weight_per_batch,
                total_batch)
        total_weight_per_batch += weight_per_batch
        total_weight += material_total_weight
        consumption_rows.append(
            (
                material.rm_name,
                weight_per_batch,
                total_batch,
                material_total_weight)
        )

    consumption_rows.append(
        (
            "TOTAL",
            total_weight_per_batch,
            total_batch,
            total_weight)
    )

    batch_rows = [
        ("Date", batch.date.strftime("%Y-%m-%d") if batch.date else ""),
        ("Batch No", _display_batch_no(batch)),
        ("Product", batch.product_name or ""),
        ("Batch Count", total_batch),
        ("MOP", batch.mop if batch.mop is not None else ""),
        ("Water", batch.water if batch.water is not None else ""),
        ("No. of Bags", batch.num_bags if batch.num_bags is not None else ""),
        ("Weight/Bag (kg)", batch.weight_per_bag if batch.weight_per_bag is not None else ""),
        ("Total Output (kg)", batch.output if batch.output is not None else ""),
    ]

    sections = [
        {
            "title": "Batch Details",
            "sheet_name": "Batch Details",
            "headers": ["Field", "Value"],
            "rows": batch_rows,
        },
        {
            "title": "Consumption Details",
            "sheet_name": "Consumption",
            "headers": ["RM Name", "Weight/Batch (kg)", "Total Batch", "Total Weight (kg)"],
            "rows": consumption_rows,
        },
    ]

    filename = f"batch_{batch_id}_consumption_report"

    if file_format in ("excel", "xlsx"):
        return Response(
            export_batch_consumption_report_excel(sections),
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}.xlsx"})

    return Response(
        export_batch_consumption_report_pdf(sections),
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}.pdf"})


