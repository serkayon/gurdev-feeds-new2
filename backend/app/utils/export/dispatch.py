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

# Export dispatch report as PDF bytes.
def export_dispatch_report_pdf(
    headers: list,
    rows: list,
    company_name: str = "GURDEV FEEDS INDIA PVT LTD.",
    date_column_index: int = 0,
) -> bytes:
 
    # ── Palette ───────────────────────────────────────────────────────────────
    """Export dispatch report pdf."""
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
 
    # ── Constants ─────────────────────────────────────────────────────────────
    PAGE_W, PAGE_H = A4
    MARGIN_H   = 18 * mm
    MARGIN_TOP = 36 * mm
    MARGIN_BOT = 20 * mm
    AVAIL_W    = PAGE_W - 1.6 * MARGIN_H
 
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
        W, H = A4
 
        canvas.setFillColor(NAVY)
        canvas.rect(0, H - 28 * mm, W, 28 * mm, fill=True, stroke=False)
        canvas.setFillColor(GOLD)
        canvas.rect(0, H - 29.5 * mm, W, 1.5 * mm, fill=True, stroke=False)
 
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica-Bold", 13)
        canvas.drawString(18 * mm, H - 12 * mm, company_name.upper())
 
        canvas.setFillColor(GOLD_LIGHT)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(18 * mm, H - 20 * mm, "DISPATCH REPORT")
 
        meta_x = W - 18 * mm
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica", 7)
        canvas.drawRightString(meta_x, H - 11 * mm, f"Generated: {generated_at}")
        canvas.drawRightString(meta_x, H - 18 * mm, f"Total Records: {len(normalized_rows)}")
 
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
        canvas.drawRightString(W - 18 * mm, 5.5 * mm, "Dispatch Management System")
 
        canvas.restoreState()
 
    # ── Paragraph styles ──────────────────────────────────────────────────────
    header_cell_style = ParagraphStyle(
        "DRHeaderCell", parent=styles["Normal"],
        fontSize=8, textColor=WHITE, fontName="Helvetica-Bold", leading=11,
    )
    data_cell_style = ParagraphStyle(
        "DRDataCell", parent=styles["Normal"],
        fontSize=8, textColor=GREY_DARK, leading=11,
    )
    summary_label_style = ParagraphStyle(
        "DRSummaryLabel", parent=styles["Normal"],
        fontSize=8, textColor=NAVY, fontName="Helvetica-Bold",
    )
    summary_value_style = ParagraphStyle(
        "DRSummaryValue", parent=styles["Normal"],
        fontSize=8, textColor=GREY_MID,
    )
    date_heading_style = ParagraphStyle(
        "DRDateHeading", parent=styles["Normal"],
        fontSize=9, textColor=NAVY, fontName="Helvetica-Bold", leading=13,
    )
    date_sub_style = ParagraphStyle(
        "DRDateSub", parent=styles["Normal"],
        fontSize=7.5, textColor=GREY_MID, leading=11,
    )
 
    # ── Summary strip ─────────────────────────────────────────────────────────
    summary_data = [[
        Paragraph("DISPATCH SUMMARY", summary_label_style),
        Paragraph(f"Total Records: <b>{len(normalized_rows)}</b>", summary_value_style),
        Paragraph(f"Days: <b>{len(grouped)}</b>", summary_value_style),
        Paragraph(f"Generated: <b>{generated_at}</b>", summary_value_style),
    ]]
    summary_tbl = Table(
        summary_data,
        colWidths=[AVAIL_W * w for w in (0.28, 0.22, 0.14, 0.36)],
    )
    summary_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), GOLD_LIGHT),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW",     (0, 0), (-1, -1), 1.5, GOLD),
        ("BOX",           (0, 0), (-1, -1), 0.6, RULE),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
 
    # ── Helper: build date heading banner ─────────────────────────────────────

    def build_date_banner(display_date: str, record_count: int) -> Table:
        """Build date banner."""
        banner_data = [[
            Paragraph(display_date, date_heading_style),
            Paragraph(f"{record_count} record{'s' if record_count != 1 else ''}", date_sub_style),
        ]]
        banner = Table(banner_data, colWidths=[AVAIL_W * 0.75, AVAIL_W * 0.25])
        banner.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), DATE_BG),
            ("LEFTPADDING",   (0, 0), (-1, -1), 10),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
            ("TOPPADDING",    (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ("LINEBEFORE",    (0, 0), (0, -1),  3, NAVY),
            ("LINEBELOW",     (0, 0), (-1, -1), 0.5, RULE),
            ("ALIGN",         (1, 0), (1, 0),   "RIGHT"),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ]))
        return banner
 
    # ── Assemble story ────────────────────────────────────────────────────────
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=MARGIN_H, rightMargin=MARGIN_H,
        topMargin=MARGIN_TOP, bottomMargin=MARGIN_BOT,
    )
 
    story = [
        summary_tbl,
        Spacer(1, 5 * mm),
    ]
 
    for i, (display_date, day_rows) in enumerate(grouped.items()):
        banner = build_date_banner(display_date, len(day_rows))
        
        # Add banner
        story.append(banner)
        story.append(Spacer(1, 1.5 * mm))
        
        # Build combined table: header + all data rows
        col_w = AVAIL_W / len(headers)
        combined_data = [[Paragraph(str(h), header_cell_style) for h in headers]]
        
        for row in day_rows:
            combined_data.append([Paragraph(str(cell), data_cell_style) for cell in row])
        
        combined_tbl = Table(combined_data, colWidths=[col_w] * len(headers), repeatRows=1)
        combined_tbl.setStyle(TableStyle([
            # Header row styling
            ("BACKGROUND",     (0, 0), (-1, 0),  NAVY),
            ("TEXTCOLOR",      (0, 0), (-1, 0),  WHITE),
            ("FONTNAME",       (0, 0), (-1, 0),  "Helvetica-Bold"),
            ("FONTSIZE",       (0, 0), (-1, 0),  8),
            ("TOPPADDING",     (0, 0), (-1, 0),  9),
            ("BOTTOMPADDING",  (0, 0), (-1, 0),  9),
            ("VALIGN",         (0, 0), (-1, 0),  "MIDDLE"),
            ("ALIGN",          (0, 0), (-1, 0),  "CENTER"),
            # Data rows
            ("TOPPADDING",     (0, 1), (-1, -1), 6),
            ("BOTTOMPADDING",  (0, 1), (-1, -1), 6),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, ROW_ALT]),
            ("TEXTCOLOR",      (0, 1), (-1, -1), GREY_DARK),
            ("FONTNAME",       (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE",       (0, 1), (-1, -1), 8),
            ("VALIGN",         (0, 1), (-1, -1), "MIDDLE"),
            # Shared
            ("LEFTPADDING",    (0, 0), (-1, -1), 8),
            ("RIGHTPADDING",   (0, 0), (-1, -1), 8),
            # Lines
            ("LINEBELOW",      (0, 0), (-1, 0),  1.5, GOLD),
            ("LINEBELOW",      (0, 1), (-1, -1), 0.4, RULE),
            ("LINEAFTER",      (0, 0), (-2, -1), 0.4, RULE),
            ("BOX",            (0, 0), (-1, -1), 0.8, RULE),
        ]))
        
        story.append(combined_tbl)
        
        # Gap between day sections (not after the last one)
        if i < len(grouped) - 1:
            story.append(Spacer(1, 6 * mm))
 
    doc.build(story, onFirstPage=decorator, onLaterPages=decorator)
    buffer.seek(0)
    return buffer.read()

# Export dispatch entry report as PDF bytes.
def export_dispatch_entry_report_pdf(
    headers: list,
    rows: list,
    company_name: str = "GURDEV FEEDS INDIA PVT LTD.",
) -> bytes:
 
    # ── Palette ───────────────────────────────────────────────────────────────
    """Export dispatch entry report pdf."""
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
    TOTAL_BG    = HexColor("#EEF3FA")   # subtle blue tint for TOTAL row
    TOTAL_FG    = HexColor("#0D2545")
 
    # ── Constants ─────────────────────────────────────────────────────────────
    PAGE_W, PAGE_H = A4
    MARGIN_H   = 18 * mm
    MARGIN_TOP = 36 * mm
    MARGIN_BOT = 20 * mm
    AVAIL_W    = PAGE_W - 1.6 * MARGIN_H
 
    generated_at    = app_now().strftime("%d %B %Y, %H:%M")
    normalized_rows = [list(r) if not isinstance(r, list) else r for r in rows]
    styles          = getSampleStyleSheet()
 
    # Separate data rows from TOTAL row (last row if first cell is "TOTAL")
    data_rows  = normalized_rows
    total_row  = None
    if normalized_rows and str(normalized_rows[-1][0]).strip().upper() == "TOTAL":
        data_rows = normalized_rows[:-1]
        total_row = normalized_rows[-1]
 
    # ── Page decorator ────────────────────────────────────────────────────────

    def decorator(canvas, doc):
        """Decorator."""
        canvas.saveState()
        W, H = A4
 
        canvas.setFillColor(NAVY)
        canvas.rect(0, H - 28 * mm, W, 28 * mm, fill=True, stroke=False)
        canvas.setFillColor(GOLD)
        canvas.rect(0, H - 29.5 * mm, W, 1.5 * mm, fill=True, stroke=False)
 
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica-Bold", 13)
        canvas.drawString(18 * mm, H - 12 * mm, company_name.upper())
 
        canvas.setFillColor(GOLD_LIGHT)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(18 * mm, H - 20 * mm, "DISPATCH ENTRY REPORT")
 
        meta_x = W - 18 * mm
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica", 7)
        canvas.drawRightString(meta_x, H - 11 * mm, f"Generated: {generated_at}")
        canvas.drawRightString(meta_x, H - 18 * mm, f"Total Rows: {len(data_rows)}")
 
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
        canvas.drawRightString(W - 18 * mm, 5.5 * mm, "Dispatch Management System")
 
        canvas.restoreState()
 
    # ── Paragraph styles ──────────────────────────────────────────────────────
    header_cell_style = ParagraphStyle(
        "DEHeaderCell", parent=styles["Normal"],
        fontSize=8, textColor=WHITE, fontName="Helvetica-Bold", leading=11,
    )
    data_cell_style = ParagraphStyle(
        "DEDataCell", parent=styles["Normal"],
        fontSize=8, textColor=GREY_DARK, leading=11,
    )
    total_label_style = ParagraphStyle(
        "DETotalLabel", parent=styles["Normal"],
        fontSize=8, textColor=TOTAL_FG, fontName="Helvetica-Bold", leading=11,
    )
    total_value_style = ParagraphStyle(
        "DETotalValue", parent=styles["Normal"],
        fontSize=8, textColor=TOTAL_FG, fontName="Helvetica-Bold", leading=11,
    )
    summary_label_style = ParagraphStyle(
        "DESummaryLabel", parent=styles["Normal"],
        fontSize=8, textColor=NAVY, fontName="Helvetica-Bold",
    )
    summary_value_style = ParagraphStyle(
        "DESummaryValue", parent=styles["Normal"],
        fontSize=8, textColor=GREY_MID,
    )
    section_style = ParagraphStyle(
        "DESection", parent=styles["Normal"],
        fontSize=9, textColor=NAVY, fontName="Helvetica-Bold", spaceAfter=4,
    )
 
    # ── Summary strip ─────────────────────────────────────────────────────────
    summary_data = [[
        Paragraph("DISPATCH ENTRY SUMMARY", summary_label_style),
        Paragraph(f"Total Rows: <b>{len(data_rows)}</b>", summary_value_style),
        Paragraph(f"Columns: <b>{len(headers)}</b>", summary_value_style),
        Paragraph(f"Date: <b>{generated_at}</b>", summary_value_style),
    ]]
    summary_tbl = Table(
        summary_data,
        colWidths=[AVAIL_W * w for w in (0.32, 0.16, 0.16, 0.36)],
    )
    summary_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), GOLD_LIGHT),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW",     (0, 0), (-1, -1), 1.5, GOLD),
        ("BOX",           (0, 0), (-1, -1), 0.6, RULE),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
 
    # ── Data table ────────────────────────────────────────────────────────────
    col_w = AVAIL_W / max(len(headers), 1)
 
    # Header row
    table_data = [[Paragraph(str(h), header_cell_style) for h in headers]]
 
    # Data rows
    for row in data_rows:
        table_data.append([Paragraph(str(cell), data_cell_style) for cell in row])
 
    # TOTAL row pinned at bottom with distinct styling
    total_row_index = None
    if total_row is not None:
        total_row_index = len(table_data)
        table_data.append([
            Paragraph(str(cell), total_label_style if i == 0 else total_value_style)
            for i, cell in enumerate(total_row)
        ])
 
    data_tbl = Table(table_data, colWidths=[col_w] * len(headers), repeatRows=1)
 
    style_cmds = [
        ("BACKGROUND",     (0, 0), (-1, 0),  NAVY),
        ("TOPPADDING",     (0, 0), (-1, 0),  9),
        ("BOTTOMPADDING",  (0, 0), (-1, 0),  9),
        ("TOPPADDING",     (0, 1), (-1, -1), 6),
        ("BOTTOMPADDING",  (0, 1), (-1, -1), 6),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, ROW_ALT]),
        ("LEFTPADDING",    (0, 0), (-1, -1), 8),
        ("RIGHTPADDING",   (0, 0), (-1, -1), 8),
        ("VALIGN",         (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW",      (0, 0), (-1, 0),  1.5, GOLD),
        ("LINEBELOW",      (0, 1), (-1, -1), 0.4, RULE),
        ("LINEAFTER",      (0, 0), (-2, -1), 0.4, RULE),
        ("BOX",            (0, 0), (-1, -1), 0.8, RULE),
    ]
 
    # Override TOTAL row styling
    if total_row_index is not None:
        style_cmds += [
            ("BACKGROUND", (0, total_row_index), (-1, total_row_index), TOTAL_BG),
            ("LINEABOVE",  (0, total_row_index), (-1, total_row_index), 1.2, NAVY),
            ("LINEBELOW",  (0, total_row_index), (-1, total_row_index), 1.2, NAVY),
        ]
 
    data_tbl.setStyle(TableStyle(style_cmds))
 
    # ── Build PDF ─────────────────────────────────────────────────────────────
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=MARGIN_H, rightMargin=MARGIN_H,
        topMargin=MARGIN_TOP, bottomMargin=MARGIN_BOT,
    )
    story = [
        summary_tbl,
        Spacer(1, 6 * mm),
        Paragraph("Dispatch Entry Statement", section_style),
        HRFlowable(width="100%", thickness=0.6, color=RULE, spaceAfter=4),
        data_tbl,
    ]
    doc.build(story, onFirstPage=decorator, onLaterPages=decorator)
    buffer.seek(0)
    return buffer.read()

# Export dispatch report as Excel bytes.
def export_dispatch_report_excel(headers: list, rows: list) -> bytes:
    """Export dispatch report excel."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Dispatch Report"

    normalized_rows = _normalize_rows(rows)
    col_count = max(len(headers), 1)
    table_headers = headers or [f"Column {i + 1}" for i in range(col_count)]

    ws.append(["Dispatch Report"])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col_count)
    ws["A1"].font = Font(bold=True, color="FFFFFF", size=13)
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws["A1"].fill = _excel_fill("0F2A44")

    ws.append([f"Generated: {_generated_at_text()} | Records: {len(normalized_rows)}"])
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col_count)
    ws["A2"].font = Font(italic=True, color="334155", size=10)
    ws["A2"].alignment = Alignment(horizontal="center")
    ws["A2"].fill = _excel_fill("E8F0FA")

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
        header_fill=_excel_fill("1F4E79"),
        alt_row_fill=_excel_fill("F4F8FC"),
        border_color="9CB3C7",
    )
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:{ws.cell(row=header_row, column=col_count).coordinate[:-len(str(header_row))]}{last_data_row}"
    _excel_autofit_columns(ws)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()

# Export dispatch entry report as Excel bytes.
def export_dispatch_entry_report_excel(headers: list, rows: list) -> bytes:
    """Export dispatch entry report excel."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Dispatch Entry"

    normalized_rows = _normalize_rows(rows)
    col_count = max(len(headers), 1)
    table_headers = headers or [f"Column {i + 1}" for i in range(col_count)]

    ws.append(["Dispatch Entry Report"])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col_count)
    ws["A1"].font = Font(bold=True, color="FFFFFF", size=13)
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws["A1"].fill = _excel_fill("115E59")

    ws.append([f"Generated: {_generated_at_text()} | Rows: {len(normalized_rows)}"])
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col_count)
    ws["A2"].font = Font(italic=True, color="134E4A", size=10)
    ws["A2"].alignment = Alignment(horizontal="center")
    ws["A2"].fill = _excel_fill("E6F6F4")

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
        header_fill=_excel_fill("0F766E"),
        alt_row_fill=_excel_fill("F1FBFA"),
        border_color="8AB8B3",
    )
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:{ws.cell(row=header_row, column=col_count).coordinate[:-len(str(header_row))]}{last_data_row}"
    _excel_autofit_columns(ws)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()

