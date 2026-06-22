"""Production HMI endpoints (suggest batch no, disabled create/start/stop)."""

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

@production_bp.get("/hmi/batch-no/suggest")
def suggest_hmi_batch_no():
    """Suggest hmi batch no."""
    with db_session() as db:
        return jsonify({"batch_no": _suggest_next_hmi_batch_no(db)})

@production_bp.post("/hmi/batches")
def create_hmi_batch():
    """Create hmi batch."""
    return error(
        "HMI batch creation from backend is disabled. Create batches from N720 ingestion flow.",
        410,
    )

# Starts selected HMI batch and transitions machine/runtime state.

@production_bp.post("/hmi/start-batch")
def start_hmi_batch():
    """Start hmi batch."""
    return error(
        "Backend start-batch creation flow is disabled. Start flow from N720 ingestion only.",
        410,
    )

# Stops the currently active HMI batch and updates runtime status.

@production_bp.post("/hmi/stop-active-batch")
def stop_hmi_active_batch():
    """Stop hmi active batch."""
    return error(
        "Backend stop-active-batch flow is disabled. Batch run control is handled by N720 ingestion.",
        410,
    )

