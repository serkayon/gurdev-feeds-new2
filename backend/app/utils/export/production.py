"""Report export helpers."""

import io
import random
from datetime import datetime, timedelta
from html import escape
from collections import OrderedDict

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
    HRFlowable,
)

from ..timezone import app_now, app_now_aware, as_app_time

from .excel_common import (
    _excel_apply_table_style,
    _excel_autofit_columns,
    _excel_fill,
    _generated_at_text,
    _normalize_rows,
)

# Export production report as PDF bytes.
def export_production_report_pdf(
    headers: list,
    rows: list,
    company_name: str = "GURDEV FEEDS INDIA PVT LTD.",
    date_column_index: int = 0,
) -> bytes:
 
    # ── Palette ───────────────────────────────────────────────────────────────
    """Export production report pdf."""
    NAVY        = HexColor("#0D2545")
    NAVY_LIGHT  = HexColor("#1A3A6B")
    GOLD        = HexColor("#C8922A")
    GOLD_LIGHT  = HexColor("#F5E6C8")
    GREY_DARK   = HexColor("#3D3D3D")
    GREY_MID    = HexColor("#6B6B6B")
    GREY_LIGHT  = HexColor("#F2F4F7")
    WHITE       = HexColor("#FFFFFF")
    ROW_ALT     = HexColor("#F8FAFC")
    RULE        = HexColor("#D9DDE6")
    DATE_BG     = HexColor("#E8EEF7")
 
    # ── Constants — landscape A4 ──────────────────────────────────────────────
    PAGE_SIZE  = A4                          # ← remove landscape()
    PAGE_W, PAGE_H = PAGE_SIZE
    MARGIN_H   = 18 * mm
    MARGIN_TOP = 36 * mm
    MARGIN_BOT = 20 * mm
    AVAIL_W    = PAGE_W - 2 * MARGIN_H
 
    generated_at    = app_now().strftime("%d %B %Y, %H:%M")
    normalized_rows = [list(r) if not isinstance(r, list) else r for r in rows]
    styles          = getSampleStyleSheet()
 
    # ── Group rows by date ────────────────────────────────────────────────────
    grouped: OrderedDict[str, list] = OrderedDict()
    for row in normalized_rows:
        date_key = str(row[date_column_index]).strip()
        try:
            display_date = datetime.strptime(date_key, "%Y-%m-%d").strftime("%d %B %Y")
        except ValueError:
            display_date = date_key
        grouped.setdefault(display_date, []).append(row)
 
    # ── Page decorator ────────────────────────────────────────────────────────

    def decorator(canvas, doc):
        """Decorator."""
        canvas.saveState()
        W, H = PAGE_SIZE
 
        canvas.setFillColor(NAVY)
        canvas.rect(0, H - 28 * mm, W, 28 * mm, fill=True, stroke=False)
        canvas.setFillColor(GOLD)
        canvas.rect(0, H - 29.5 * mm, W, 1.5 * mm, fill=True, stroke=False)
 
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica-Bold", 13)
        canvas.drawString(18 * mm, H - 12 * mm, company_name.upper())
 
        canvas.setFillColor(GOLD_LIGHT)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(18 * mm, H - 20 * mm, "PRODUCTION REPORT")
 
        meta_x = W - 18 * mm
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica", 7)
        canvas.drawRightString(meta_x, H - 11 * mm, f"Generated: {generated_at}")
        canvas.drawRightString(meta_x, H - 18 * mm, f"Total Batches: {len(normalized_rows)}")
 
        canvas.setFillColor(NAVY_LIGHT)
        canvas.roundRect(W - 36 * mm, H - 27 * mm, 16 * mm, 6 * mm, 1.5 * mm, fill=True, stroke=False)
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica-Bold", 7)
        canvas.drawCentredString(W - 28 * mm, H - 24.2 * mm, f"Page {doc.page}")
 
        canvas.setFillColor(GREY_LIGHT)
        canvas.rect(0, 0, W, 14 * mm, fill=True, stroke=False)
        canvas.setFillColor(RULE)
        canvas.rect(0, 14 * mm, W, 0.4 * mm, fill=True, stroke=False)
        canvas.setFillColor(GREY_MID)
        canvas.setFont("Helvetica", 7)
        canvas.drawString(18 * mm, 5.5 * mm,
            f"© {app_now().year} {company_name}  |  Confidential – Internal Use Only")
        canvas.drawRightString(W - 18 * mm, 5.5 * mm, "Production Management System")
 
        canvas.restoreState()
 
    # ── Paragraph styles ──────────────────────────────────────────────────────
    header_cell_style  = ParagraphStyle("PRHeaderCell", parent=styles["Normal"], fontSize=7,   textColor=WHITE,     fontName="Helvetica-Bold", leading=9,  alignment=1)
    data_cell_style    = ParagraphStyle("PRDataCell",   parent=styles["Normal"], fontSize=7,   textColor=GREY_DARK, leading=9)
    summary_label_style= ParagraphStyle("PRSummaryLabel",parent=styles["Normal"],fontSize=8,   textColor=NAVY,      fontName="Helvetica-Bold")
    summary_value_style= ParagraphStyle("PRSummaryValue",parent=styles["Normal"],fontSize=8,   textColor=GREY_MID)
    date_heading_style = ParagraphStyle("PRDateHeading", parent=styles["Normal"],fontSize=9,   textColor=NAVY,      fontName="Helvetica-Bold", leading=13)
    date_sub_style     = ParagraphStyle("PRDateSub",     parent=styles["Normal"],fontSize=7.5, textColor=GREY_MID,  leading=11)
 
    # ── Summary strip ─────────────────────────────────────────────────────────
    summary_data = [[
        Paragraph("PRODUCTION SUMMARY", summary_label_style),
        Paragraph(f"Total Batches: <b>{len(normalized_rows)}</b>", summary_value_style),
        Paragraph(f"Days: <b>{len(grouped)}</b>", summary_value_style),
        Paragraph(f"Generated: <b>{generated_at}</b>", summary_value_style),
    ]]
    summary_tbl = Table(summary_data, colWidths=[AVAIL_W * w for w in (0.28, 0.20, 0.14, 0.38)])
    summary_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), GOLD_LIGHT),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10), ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),  ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW",     (0, 0), (-1, -1), 1.5, GOLD),
        ("BOX",           (0, 0), (-1, -1), 0.6, RULE),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
 
    # ── Helper: smart column widths ───────────────────────────────────────────

    def compute_col_widths(n_cols):
        """Compute col widths."""
        if n_cols == 9:
            # Date, Batch No, Product, Batch Size, MOP, Water, Bags, Wt/Bag, Output
            return [w * AVAIL_W for w in (0.13, 0.11, 0.18, 0.10, 0.09, 0.09, 0.10, 0.10, 0.10)]
        return [AVAIL_W / n_cols] * n_cols
    
    # ── Helper: day data table ────────────────────────────────────────────────

    def build_day_table(day_rows):
        """Build day table."""
        col_widths = compute_col_widths(max(len(headers), 1))
        td = [[Paragraph(str(h), header_cell_style) for h in headers]]
        for row in day_rows:
            td.append([Paragraph(str(cell), data_cell_style) for cell in row])
 
        tbl = Table(td, colWidths=col_widths, repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND",     (0, 0), (-1, 0),  NAVY),
            ("TOPPADDING",     (0, 0), (-1, 0),  7), ("BOTTOMPADDING", (0, 0), (-1, 0),  7),
            ("TOPPADDING",     (0, 1), (-1, -1), 5), ("BOTTOMPADDING", (0, 1), (-1, -1), 5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, ROW_ALT]),
            ("LEFTPADDING",    (0, 0), (-1, -1), 5), ("RIGHTPADDING",  (0, 0), (-1, -1), 5),
            ("VALIGN",         (0, 0), (-1, -1), "MIDDLE"),
            ("LINEBELOW",      (0, 0), (-1, 0),  1.5, GOLD),
            ("LINEBELOW",      (0, 1), (-1, -1), 0.4, RULE),
            ("LINEAFTER",      (0, 0), (-2, -1), 0.4, RULE),
            ("BOX",            (0, 0), (-1, -1), 0.8, RULE),
        ]))
        return tbl
 
    # ── Helper: date banner ───────────────────────────────────────────────────

    def build_date_banner(display_date, row_count):
        """Build date banner."""
        bd = [[
            Paragraph(display_date, date_heading_style),
            Paragraph(f"{row_count} batch{'es' if row_count != 1 else ''}", date_sub_style),
        ]]
        b = Table(bd, colWidths=[AVAIL_W * 0.75, AVAIL_W * 0.25])
        b.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), DATE_BG),
            ("LEFTPADDING",   (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING",    (0, 0), (-1, -1), 7),  ("BOTTOMPADDING",(0, 0), (-1, -1), 7),
            ("LINEBEFORE",    (0, 0), (0, -1),  3, NAVY),
            ("LINEBELOW",     (0, 0), (-1, -1), 0.5, RULE),
            ("ALIGN",         (1, 0), (1, 0),   "RIGHT"),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ]))
        return b
 
    # ── Assemble story ────────────────────────────────────────────────────────
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=PAGE_SIZE,
        leftMargin=MARGIN_H, rightMargin=MARGIN_H,
        topMargin=MARGIN_TOP, bottomMargin=MARGIN_BOT,
    )
 
    story = [summary_tbl, Spacer(1, 7 * mm)]
    for i, (display_date, day_rows) in enumerate(grouped.items()):
        story.append(KeepTogether([
            build_date_banner(display_date, len(day_rows)),
            Spacer(1, 1.5 * mm),
            build_day_table(day_rows),
        ]))
        if i < len(grouped) - 1:
            story.append(Spacer(1, 6 * mm))
 
    doc.build(story, onFirstPage=decorator, onLaterPages=decorator)
    buffer.seek(0)
    return buffer.read()

# Export production report as Excel bytes.
def export_production_report_excel(headers: list, rows: list) -> bytes:
    """Export production report excel."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Production"

    normalized_rows = _normalize_rows(rows)
    col_count = max(len(headers), 1)
    table_headers = headers or [f"Column {i + 1}" for i in range(col_count)]

    ws.append(["Production Report"])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col_count)
    ws["A1"].font = Font(bold=True, color="FFFFFF", size=13)
    ws["A1"].alignment = Alignment(horizontal="center")
    ws["A1"].fill = _excel_fill("14532D")

    ws.append([f"Generated: {_generated_at_text()} | Batches: {len(normalized_rows)}"])
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col_count)
    ws["A2"].font = Font(italic=True, color="1F5135", size=10)
    ws["A2"].alignment = Alignment(horizontal="center")
    ws["A2"].fill = _excel_fill("E7F5EA")

    ws.append([])
    ws.append(table_headers)
    for row in normalized_rows:
        ws.append([row[idx] if idx < col_count else "" for idx in range(col_count)])

    header_row = 4
    first_data_row = 5
    last_data_row = max(first_data_row, ws.max_row)
    _excel_apply_table_style(
        ws,
        header_row=header_row,
        first_data_row=first_data_row,
        last_data_row=last_data_row,
        col_count=col_count,
        header_fill=_excel_fill("166534"),
        alt_row_fill=_excel_fill("F2FBF4"),
        border_color="97B99E",
    )
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:{ws.cell(row=header_row, column=col_count).coordinate[:-len(str(header_row))]}{last_data_row}"
    _excel_autofit_columns(ws)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()

