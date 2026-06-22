# Dispatch entry routes and export handlers.

from sqlalchemy import select

from ..common import db_session, dt, error, json_body, parse_datetime, resolve_period_range, required
from ..blueprint_compat import Blueprint, Response, jsonify, request
from app.models.config import Recipe
from app.models.dispatch import DispatchEntry
from app.models.stock import RecipeStockLedger
from ...services.id_codes import assign_dispatch_code
from ...services.stock import rebuild_feed_stock_ledger
from ...services.material_row_helpers import dispatch_product_rows, set_dispatch_product_rows
from ...utils.export import (
    export_dispatch_entry_report_excel,
    export_dispatch_entry_report_pdf,
    export_dispatch_report_excel,
    export_dispatch_report_pdf,
    export_table_to_csv,
)
from ...utils.invoice import generate_invoice_pdf
from ...utils.timezone import utc_now

dispatch_bp = Blueprint("dispatch", __name__, url_prefix="/api/dispatch")


def _normalize_filter_token(raw_value: str | None) -> str | None:
    """Normalize filter token."""
    value = str(raw_value or "").strip()
    if not value or value.lower() in {"all", "any", "*", "none", "null"}:
        return None
    return value


def _normalize_dispatch_code(raw_value: object) -> str:
    """Normalize dispatch code."""
    return str(raw_value or "").strip().upper()


def _serialize_dispatch_code(entry: DispatchEntry) -> str:
    """Serialize dispatch code."""
    return _normalize_dispatch_code(entry.dispatch_code) if entry.dispatch_code else "DPX00000"


def _load_dispatch_entry_by_code(db, dispatch_code: str) -> DispatchEntry | None:
    """Load dispatch entry by code."""
    normalized = _normalize_dispatch_code(dispatch_code)
    return (
        db.execute(select(DispatchEntry).where(DispatchEntry.dispatch_code == normalized))
        .scalars()
        .one_or_none()
    )


def _products(entry: DispatchEntry):
    """Products."""
    return dispatch_product_rows(entry)


def _serialize_dispatch(entry: DispatchEntry) -> dict:
    """Serialize dispatch."""
    products = _products(entry)
    return {
        "dispatch_code": _serialize_dispatch_code(entry),
        "date": dt(entry.date),
        "party_name": entry.party_name,
        "party_phone": entry.party_phone or "",
        "party_address": entry.party_address or "",
        "pincode": entry.pincode or "",
        "vehicle_no": entry.vehicle_no,
        "price": None,
        "created_at": dt(entry.created_at),
        "last_modified_at": dt(entry.last_modified_at),
        "products": [
            {
                "id": p.id,
                "product_type": p.product_type,
                "num_bags": p.num_bags,
                "weight_per_bag": p.weight_per_bag,
                "total_weight": p.total_weight,
            }
            for p in products
        ],
        "total_bags": sum(p.num_bags for p in products),
        "total_weight": sum(p.total_weight for p in products),
    }


def _entry_has_product(entry: DispatchEntry, product_type: str | None) -> bool:
    """Entry has product."""
    if not product_type:
        return True
    return any(p.product_type == product_type for p in _products(entry))


def _parse_dispatch_products(products: object) -> list[dict]:
    """Parse dispatch products."""
    if not isinstance(products, list) or len(products) == 0:
        raise ValueError("products is required and must be a non-empty list")
    if len(products) > 20:
        raise ValueError("A dispatch can contain at most 20 products")

    parsed: list[dict] = []
    for index, item in enumerate(products, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"products[{index}] must be an object")
        product_type = str(item.get("product_type") or item.get("product_name") or "").strip()
        if not product_type:
            raise ValueError(f"products[{index}].product_type is required")
        try:
            num_bags = float(item.get("num_bags") or item.get("bags") or 0)
            weight_per_bag = float(item.get("weight_per_bag") or 0)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"products[{index}] bag values must be numbers") from exc
        if num_bags <= 0:
            raise ValueError(f"products[{index}].num_bags must be greater than 0")
        if weight_per_bag <= 0:
            raise ValueError(f"products[{index}].weight_per_bag must be greater than 0")
        total_weight = item.get("total_weight")
        total_weight = float(total_weight) if total_weight not in (None, "") else num_bags * weight_per_bag
        parsed.append(
            {
                "product_type": product_type,
                "num_bags": num_bags,
                "weight_per_bag": weight_per_bag,
                "total_weight": total_weight,
            }
        )
    return parsed


def _validate_products(db, products: list[dict]):
    """Validate products."""
    for product in products:
        recipe = db.execute(select(Recipe).where(Recipe.name == product["product_type"])).scalars().one_or_none()
        if not recipe:
            raise ValueError(f"Invalid product type: {product['product_type']}")
        product["product_type"] = recipe.name


@dispatch_bp.get("")
def list_dispatch_entries():
    """List dispatch entries."""
    try:
        from_date = parse_datetime(request.args.get("from_date"), "from_date")
        to_date = parse_datetime(request.args.get("to_date"), "to_date")
    except ValueError as exc:
        return error(str(exc))
    product_type = request.args.get("product_type")
    party_name = request.args.get("party_name")

    with db_session() as db:
        query = select(DispatchEntry)
        if from_date:
            query = query.where(DispatchEntry.date >= from_date)
        if to_date:
            query = query.where(DispatchEntry.date <= to_date)
        if party_name:
            query = query.where(DispatchEntry.party_name.ilike(f"%{party_name}%"))
        rows = db.execute(query.order_by(DispatchEntry.date.desc())).scalars().all()
        for row in rows:
            if not row.dispatch_code:
                assign_dispatch_code(db, row)
        rows = [row for row in rows if _entry_has_product(row, product_type)]
    return jsonify([_serialize_dispatch(row) for row in rows])


@dispatch_bp.get("/filtered/<period>/<path:product_type>")
def list_dispatch_entries_by_period(period: str, product_type: str):
    """List dispatch entries by period."""
    try:
        from_date, to_date = resolve_period_range(
            period,
            from_date_raw=request.args.get("from_date"),
            to_date_raw=request.args.get("to_date"),
        )
    except ValueError as exc:
        return error(str(exc))
    normalized_product_type = _normalize_filter_token(product_type)
    party_name = request.args.get("party_name")

    with db_session() as db:
        query = select(DispatchEntry).where(DispatchEntry.date >= from_date, DispatchEntry.date <= to_date)
        if party_name:
            query = query.where(DispatchEntry.party_name.ilike(f"%{party_name}%"))
        rows = db.execute(query.order_by(DispatchEntry.date.desc())).scalars().all()
        for row in rows:
            if not row.dispatch_code:
                assign_dispatch_code(db, row)
        rows = [row for row in rows if _entry_has_product(row, normalized_product_type)]
    return jsonify([_serialize_dispatch(row) for row in rows])


@dispatch_bp.get("/summary/<period>/<path:product_type>")
def summarize_dispatch_by_period(period: str, product_type: str):
    """Summarize dispatch by period."""
    try:
        from_date, to_date = resolve_period_range(
            period,
            from_date_raw=request.args.get("from_date"),
            to_date_raw=request.args.get("to_date"),
        )
    except ValueError as exc:
        return error(str(exc))
    normalized_product_type = _normalize_filter_token(product_type)

    with db_session() as db:
        rows = (
            db.execute(
                select(DispatchEntry)
                .where(DispatchEntry.date >= from_date, DispatchEntry.date <= to_date)
                .order_by(DispatchEntry.date.desc())
            )
            .scalars()
            .all()
        )
        total_dispatched_kg = sum(
            p.total_weight
            for row in rows
            for p in _products(row)
            if not normalized_product_type or p.product_type == normalized_product_type
        )

        feed_query = select(RecipeStockLedger).where(
            RecipeStockLedger.date >= from_date,
            RecipeStockLedger.date <= to_date,
        )
        if normalized_product_type:
            feed_query = feed_query.where(RecipeStockLedger.name == normalized_product_type)
        feed_rows = db.execute(feed_query).scalars().all()
        total_finished_goods_kg = sum(float(row.produced or 0) for row in feed_rows)

    return jsonify(
        {
            "period": str(period),
            "product_type": normalized_product_type or "all",
            "from_date": from_date.isoformat() + "Z",
            "to_date": to_date.isoformat() + "Z",
            "total_finished_goods_kg": total_finished_goods_kg,
            "total_dispatched_kg": total_dispatched_kg,
        }
    )


@dispatch_bp.post("")
def create_dispatch_entry():
    """Create dispatch entry."""
    try:
        payload = json_body()
        date = parse_datetime(required(payload, "date"), "date")
        if date is None:
            raise ValueError("date is required")
        products = _parse_dispatch_products(payload.get("products"))
    except ValueError as exc:
        return error(str(exc))

    try:
        with db_session() as db:
            _validate_products(db, products)
            entry = DispatchEntry(
                date=date,
                party_name=required(payload, "party_name"),
                party_phone=str(payload.get("party_phone") or "").strip() or None,
                party_address=str(payload.get("party_address") or "").strip() or None,
                pincode=str(payload.get("pincode") or "").strip() or None,
                vehicle_no=required(payload, "vehicle_no"),
            )
            set_dispatch_product_rows(entry, products)
            db.add(entry)
            db.flush()
            assign_dispatch_code(db, entry)
            db.flush()
            rebuild_feed_stock_ledger(db=db)
            return jsonify(_serialize_dispatch(entry))
    except ValueError as exc:
        return error(str(exc))


@dispatch_bp.put("/<dispatch_code>")
def update_dispatch_entry(dispatch_code: str):
    """Update dispatch entry."""
    try:
        payload = json_body()
        date = parse_datetime(required(payload, "date"), "date")
        if date is None:
            raise ValueError("date is required")
        products = _parse_dispatch_products(payload.get("products"))
    except ValueError as exc:
        return error(str(exc))

    try:
        with db_session() as db:
            entry = _load_dispatch_entry_by_code(db, dispatch_code)
            if not entry:
                return error("Dispatch entry not found", 404)
            _validate_products(db, products)
            entry.date = date
            entry.party_name = required(payload, "party_name")
            entry.party_phone = str(payload.get("party_phone") or "").strip() or None
            entry.party_address = str(payload.get("party_address") or "").strip() or None
            entry.pincode = str(payload.get("pincode") or "").strip() or None
            entry.vehicle_no = required(payload, "vehicle_no")
            entry.last_modified_at = utc_now()
            set_dispatch_product_rows(entry, products)
            db.flush()
            rebuild_feed_stock_ledger(db=db)
            return jsonify(_serialize_dispatch(entry))
    except ValueError as exc:
        return error(str(exc))


@dispatch_bp.delete("/<dispatch_code>")
def delete_dispatch_entry(dispatch_code: str):
    """Delete dispatch entry."""
    with db_session() as db:
        entry = _load_dispatch_entry_by_code(db, dispatch_code)
        if not entry:
            return error("Dispatch entry not found", 404)
        serialized_code = _serialize_dispatch_code(entry)
        db.delete(entry)
        db.flush()
        rebuild_feed_stock_ledger(db=db)
        return jsonify({"dispatch_code": serialized_code, "deleted": True})


@dispatch_bp.get("/download")
def download_dispatch():
    """Download dispatch."""
    try:
        from_date = parse_datetime(request.args.get("from_date"), "from_date")
        to_date = parse_datetime(request.args.get("to_date"), "to_date")
    except ValueError as exc:
        return error(str(exc))
    product_type = request.args.get("product_type")
    file_format = request.args.get("format", "pdf").lower()

    with db_session() as db:
        query = select(DispatchEntry)
        if from_date:
            query = query.where(DispatchEntry.date >= from_date)
        if to_date:
            query = query.where(DispatchEntry.date <= to_date)
        rows = db.execute(query.order_by(DispatchEntry.date.desc())).scalars().all()
        for row in rows:
            if not row.dispatch_code:
                assign_dispatch_code(db, row)

    headers = ["Dispatch Code", "Date", "Party Name", "Vehicle No", "Product Type", "Num Bags", "Weight Per Bag", "Total Weight", "Price"]
    data_rows = []
    for row in rows:
        if not _entry_has_product(row, product_type):
            continue
        for product in _products(row):
            if product_type and product.product_type != product_type:
                continue
            data_rows.append((_serialize_dispatch_code(row), row.date.strftime("%Y-%m-%d"), row.party_name, row.vehicle_no, product.product_type, product.num_bags, product.weight_per_bag, product.total_weight, ""))

    if file_format == "csv":
        return Response(export_table_to_csv(headers, data_rows), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=dispatch_report.csv"})
    if file_format in ("excel", "xlsx"):
        return Response(export_dispatch_report_excel(headers, data_rows), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": "attachment; filename=dispatch_report.xlsx"})
    return Response(export_dispatch_report_pdf(headers, data_rows, date_column_index=1), mimetype="application/pdf", headers={"Content-Disposition": "attachment; filename=dispatch_report.pdf"})


@dispatch_bp.get("/<dispatch_code>/download")
def download_single_dispatch_entry(dispatch_code: str):
    """Download single dispatch entry."""
    file_format = request.args.get("format", "pdf").lower()
    with db_session() as db:
        row = _load_dispatch_entry_by_code(db, dispatch_code)
    if not row:
        return error("Dispatch entry not found", 404)

    headers = ["Dispatch Code", "Date", "Party Name", "Vehicle No", "Product Type", "Num Bags", "Weight Per Bag", "Total Weight", "Price"]
    data_rows = []
    total_bags = 0.0
    total_weight = 0.0
    for product in _products(row):
        total_bags += product.num_bags
        total_weight += product.total_weight
        data_rows.append((_serialize_dispatch_code(row), row.date.strftime("%Y-%m-%d"), row.party_name, row.vehicle_no, product.product_type, product.num_bags, product.weight_per_bag, product.total_weight, ""))
    data_rows.append(("", "", "", "", "TOTAL", total_bags, "", total_weight, ""))

    filename = f"dispatch_{_serialize_dispatch_code(row)}_report"
    if file_format == "csv":
        return Response(export_table_to_csv(headers, data_rows), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={filename}.csv"})
    if file_format in ("excel", "xlsx"):
        return Response(export_dispatch_entry_report_excel(headers, data_rows), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f"attachment; filename={filename}.xlsx"})
    return Response(export_dispatch_entry_report_pdf(headers, data_rows), mimetype="application/pdf", headers={"Content-Disposition": f"attachment; filename={filename}.pdf"})


@dispatch_bp.get("/<dispatch_code>/invoice")
def download_invoice(dispatch_code: str):
    """Download invoice."""
    with db_session() as db:
        entry = _load_dispatch_entry_by_code(db, dispatch_code)
    if not entry:
        return error("Dispatch entry not found", 404)
    try:
        pdf_buffer = generate_invoice_pdf(entry, _products(entry))
        return Response(
            pdf_buffer.getvalue(),
            mimetype="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=invoice_{_serialize_dispatch_code(entry)}.pdf"},
        )
    except Exception as exc:
        return error(f"Failed to generate invoice: {str(exc)}")
