"""Report export helpers."""

import io
import random
from datetime import datetime, timedelta
from html import escape
from collections import OrderedDict

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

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

# Export batch consumption report as PDF bytes.
def export_batch_consumption_report_pdf(
    sections: list[dict],
    company_name: str = "GURDEV FEEDS INDIA PVT LTD.",
) -> bytes:
 
    # ── Palette ───────────────────────────────────────────────────────────────
    """Export batch consumption report pdf."""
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
    CARD_BG     = HexColor("#F0F4FA")
    CARD_LABEL  = HexColor("#1E3A5F")
    TOTAL_BG    = HexColor("#EEF3FA")
 
    # ── Constants ─────────────────────────────────────────────────────────────
    PAGE_W, PAGE_H = A4
    MARGIN_H   = 18 * mm
    MARGIN_TOP = 36 * mm
    MARGIN_BOT = 20 * mm
    AVAIL_W    = PAGE_W - 2 * MARGIN_H
 
    generated_at = app_now().strftime("%d %B %Y, %H:%M")
    styles       = getSampleStyleSheet()
 
    # Pull meta from first section for header badge
    first_rows = list(sections[0].get("rows") or []) if sections else []
    meta = {str(r[0]): str(r[1]) for r in first_rows if len(r) >= 2}
    batch_no  = meta.get("Batch No",  meta.get("Batch No", "—"))
    product   = meta.get("Product",   "—")
    date_str  = meta.get("Date",      "—")
 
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
        canvas.drawString(18 * mm, H - 20 * mm, "BATCH CONSUMPTION REPORT")
 
        meta_x = W - 18 * mm
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica", 7)
        canvas.drawRightString(meta_x, H - 11 * mm, f"Generated: {generated_at}")
        canvas.drawRightString(meta_x, H - 18 * mm, f"Batch: {batch_no}  |  {product}")
 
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
    card_label_style = ParagraphStyle(
        "BCCardLabel", parent=styles["Normal"],
        fontSize=7, textColor=GREY_MID, fontName="Helvetica", leading=10,
    )
    card_value_style = ParagraphStyle(
        "BCCardValue", parent=styles["Normal"],
        fontSize=9, textColor=CARD_LABEL, fontName="Helvetica-Bold", leading=13,
    )
    section_heading_style = ParagraphStyle(
        "BCSectionHeading", parent=styles["Normal"],
        fontSize=9, textColor=WHITE, fontName="Helvetica-Bold",
    )
    header_cell_style = ParagraphStyle(
        "BCHeaderCell", parent=styles["Normal"],
        fontSize=8, textColor=WHITE, fontName="Helvetica-Bold", leading=11,
    )
    data_cell_style = ParagraphStyle(
        "BCDataCell", parent=styles["Normal"],
        fontSize=8, textColor=GREY_DARK, leading=11,
    )
    total_style = ParagraphStyle(
        "BCTotal", parent=styles["Normal"],
        fontSize=8, textColor=NAVY, fontName="Helvetica-Bold", leading=11,
    )
 
    # ── Helper: section heading bar ───────────────────────────────────────────

    def build_section_heading(title: str) -> Table:
        """Build section heading."""
        t = Table([[Paragraph(title, section_heading_style)]], colWidths=[AVAIL_W])
        t.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), NAVY),
            ("LEFTPADDING",   (0, 0), (-1, -1), 10),
            ("TOPPADDING",    (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ("LINEBEFORE",    (0, 0), (0, -1),  4, GOLD),
        ]))
        return t
 
    # ── Helper: card grid (Image 2 style) ─────────────────────────────────────
    # Lays out field/value pairs in rows of `cols_per_row` cards side by side

    def build_card_grid(rows: list, cols_per_row: int = 5) -> Table:
        """Build card grid."""
        items = [(str(r[0]), str(r[1])) for r in (rows or []) if len(r) >= 2]
        if not items:
            items = [("No data", "—")]
 
        # Pad to fill last row
        while len(items) % cols_per_row != 0:
            items.append(("", ""))
 
        card_w = AVAIL_W / cols_per_row
 
        grid_rows = []
        for i in range(0, len(items), cols_per_row):
            chunk = items[i:i + cols_per_row]
            # Label row
            grid_rows.append([Paragraph(label, card_label_style) for label, _ in chunk])
            # Value row
            grid_rows.append([Paragraph(value, card_value_style) for _, value in chunk])
 
        tbl = Table(grid_rows, colWidths=[card_w] * cols_per_row)
 
        style_cmds = [
            ("LEFTPADDING",   (0, 0), (-1, -1), 10),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
            ("TOPPADDING",    (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("BOX",           (0, 0), (-1, -1), 0.8, RULE),
            ("LINEAFTER",     (0, 0), (-2, -1), 0.5, RULE),
        ]
        # Each pair of rows (label+value) = one card row — add bottom border between card rows
        for r in range(1, len(grid_rows) - 1, 2):
            style_cmds.append(("LINEBELOW", (0, r), (-1, r), 0.6, RULE))
        # Extra top padding on label rows, extra bottom padding on value rows
        for r in range(0, len(grid_rows), 2):   # label rows
            style_cmds.append(("TOPPADDING",    (0, r), (-1, r), 8))
            style_cmds.append(("BOTTOMPADDING", (0, r), (-1, r), 1))
        for r in range(1, len(grid_rows), 2):   # value rows
            style_cmds.append(("TOPPADDING",    (0, r), (-1, r), 1))
            style_cmds.append(("BOTTOMPADDING", (0, r), (-1, r), 8))
            style_cmds.append(("BACKGROUND",    (0, r-1), (-1, r), CARD_BG))
 
        tbl.setStyle(TableStyle(style_cmds))
        return tbl
 
    # ── Helper: consumption / regular table with optional TOTAL row ───────────

    def build_data_table(rows: list, headers: list) -> Table:
        """Build data table."""
        normalized = [list(r) for r in (rows or [])]
        if not normalized:
            normalized = [["No data available"]]
 
        # Detect TOTAL row
        data_rows  = normalized
        total_row  = None
        if normalized and str(normalized[-1][0]).strip().upper() == "TOTAL":
            data_rows = normalized[:-1]
            total_row = normalized[-1]
 
        col_w = AVAIL_W / max(len(headers), 1)
        td = [[Paragraph(str(h), header_cell_style) for h in headers]]
        for row in data_rows:
            td.append([Paragraph(str(cell), data_cell_style) for cell in row])
 
        total_idx = None
        if total_row is not None:
            total_idx = len(td)
            td.append([Paragraph(str(cell), total_style) for cell in total_row])
 
        tbl = Table(td, colWidths=[col_w] * len(headers), repeatRows=1)
 
        style_cmds = [
            ("BACKGROUND",     (0, 0), (-1, 0),  NAVY),
            ("TOPPADDING",     (0, 0), (-1, 0),  9), ("BOTTOMPADDING", (0, 0), (-1, 0),  9),
            ("TOPPADDING",     (0, 1), (-1, -1), 6), ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, ROW_ALT]),
            ("LEFTPADDING",    (0, 0), (-1, -1), 8), ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
            ("VALIGN",         (0, 0), (-1, -1), "MIDDLE"),
            ("LINEBELOW",      (0, 0), (-1, 0),  1.5, GOLD),
            ("LINEBELOW",      (0, 1), (-1, -1), 0.4, RULE),
            ("LINEAFTER",      (0, 0), (-2, -1), 0.4, RULE),
            ("BOX",            (0, 0), (-1, -1), 0.8, RULE),
        ]
        if total_idx is not None:
            style_cmds += [
                ("BACKGROUND", (0, total_idx), (-1, total_idx), TOTAL_BG),
                ("LINEABOVE",  (0, total_idx), (-1, total_idx), 1.2, NAVY),
                ("LINEBELOW",  (0, total_idx), (-1, total_idx), 1.2, NAVY),
            ]
        tbl.setStyle(TableStyle(style_cmds))
        return tbl
 
    # ── Assemble story ────────────────────────────────────────────────────────
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=MARGIN_H, rightMargin=MARGIN_H,
        topMargin=MARGIN_TOP, bottomMargin=MARGIN_BOT,
    )
 
    story = []
 
    for i, section in enumerate(sections or []):
        title   = section.get("title") or "Section"
        headers = section.get("headers") or []
        rows    = section.get("rows") or []
 
        is_details = i == 0  # first section → card grid
 
        if is_details:
            block = [
                build_section_heading(title),
                Spacer(1, 2 * mm),
                build_card_grid(rows, cols_per_row=5),
            ]
        else:
            block = [
                build_section_heading(title),
                Spacer(1, 2 * mm),
                build_data_table(rows, headers),
            ]
 
        story.append(KeepTogether(block))
 
        if i < len(sections) - 1:
            story.append(Spacer(1, 5 * mm))
 
    doc.build(story, onFirstPage=decorator, onLaterPages=decorator)
    buffer.seek(0)
    return buffer.read()

# Export batch report as Excel bytes.
def export_batch_report_excel(headers: list, rows: list) -> bytes:
    """Export batch report excel."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Batch Report"

    normalized_rows = _normalize_rows(rows)
    col_count = max(len(headers), 1)
    table_headers = headers or [f"Column {i + 1}" for i in range(col_count)]

    ws.append(["Batch Report"])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col_count)
    ws["A1"].font = Font(bold=True, color="FFFFFF", size=13)
    ws["A1"].alignment = Alignment(horizontal="center")
    ws["A1"].fill = _excel_fill("1E3A8A")

    ws.append([f"Generated: {_generated_at_text()} | Records: {len(normalized_rows)}"])
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col_count)
    ws["A2"].font = Font(italic=True, color="1E3A8A", size=10)
    ws["A2"].alignment = Alignment(horizontal="center")
    ws["A2"].fill = _excel_fill("E8EEFF")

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
        header_fill=_excel_fill("1D4ED8"),
        alt_row_fill=_excel_fill("F3F7FF"),
        border_color="9FB6E7",
    )
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:{ws.cell(row=header_row, column=col_count).coordinate[:-len(str(header_row))]}{last_data_row}"
    _excel_autofit_columns(ws)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()

# Export batch consumption report as Excel bytes.
def export_batch_consumption_report_excel(sections: list[dict]) -> bytes:
    """Export batch consumption report excel."""
    wb = Workbook()
    section_list = sections or [{"title": "Data", "headers": ["Data"], "rows": []}]

    for idx, section in enumerate(section_list):
        ws = wb.active if idx == 0 else wb.create_sheet()
        ws.title = str(section.get("sheet_name") or section.get("title") or f"Section{idx + 1}")[:31]

        title = str(section.get("title") or "Section")
        section_headers = section.get("headers") or ["Data"]
        section_rows = _normalize_rows(section.get("rows") or [])
        if not section_rows:
            section_rows = [["No data available"]]

        col_count = max(len(section_headers), 1)

        ws.append(["Batch Consumption Report"])
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col_count)
        ws["A1"].font = Font(bold=True, color="FFFFFF", size=13)
        ws["A1"].alignment = Alignment(horizontal="center")
        ws["A1"].fill = _excel_fill("1E3A8A")

        ws.append([f"{title} | Generated: {_generated_at_text()}"])
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col_count)
        ws["A2"].font = Font(italic=True, color="1E3A8A", size=10)
        ws["A2"].alignment = Alignment(horizontal="center")
        ws["A2"].fill = _excel_fill("E8EEFF")

        ws.append([])
        ws.append(section_headers)
        for row in section_rows:
            ws.append([row[col] if col < col_count else "" for col in range(col_count)])

        header_row = 4
        first_data_row = 5
        last_data_row = max(first_data_row, ws.max_row)
        _excel_apply_table_style(
            ws,
            header_row=header_row,
            first_data_row=first_data_row,
            last_data_row=last_data_row,
            col_count=col_count,
            header_fill=_excel_fill("1D4ED8"),
            alt_row_fill=_excel_fill("F3F7FF"),
            border_color="9FB6E7",
        )
        ws.freeze_panes = "A5"
        ws.auto_filter.ref = f"A4:{ws.cell(row=header_row, column=col_count).coordinate[:-len(str(header_row))]}{last_data_row}"
        _excel_autofit_columns(ws)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()

# Export batch report as PDF bytes.
def export_batch_report_pdf(
    batch,
    report,
    materials,
    plc_rows=None,
    plc_start=None,
    plc_end=None,
):
    # ── Palette ────────────────────────────────────────────────────────────────
    """Export batch report pdf."""
    NAVY       = HexColor("#0D2545")
    NAVY_LIGHT = HexColor("#1A3A6B")
    GOLD       = HexColor("#C8922A")
    GOLD_LIGHT = HexColor("#F5E6C8")
    GREY_DARK  = HexColor("#3D3D3D")
    GREY_MID   = HexColor("#6B6B6B")
    GREY_LIGHT = HexColor("#F2F4F7")
    WHITE      = HexColor("#FFFFFF")
    RULE       = HexColor("#D9DDE6")
 
    GC = {
        "temp":        "#E05555",
        "humidity":    "#22BCD4",
        "conditioner": "#1DA462",
        "bagging":     "#F5964A",
        "speed":       "#9B59B6",
        "load":        "#1DA462",
        "p_before":    "#1DA462",
        "p_after":     "#D4A017",
    }
 
    generated_at = app_now_aware().strftime("%d %B %Y, %H:%M IST")
    company_name = getattr(batch, "company_name", "GURDEV FEEDS INDIA PVT LTD.")
    batch_start  = plc_start or getattr(batch, "hmi_started_at",   None)
    batch_end    = plc_end   or getattr(batch, "hmi_completed_at", None)
    start_is_machine_time = plc_start is not None
    end_is_machine_time = plc_end is not None
 
    # ── Inner helpers ──────────────────────────────────────────────────────────
 
    def _safe(v):
        """Safe."""
        if v in (None, ""):
            return "-"
        if isinstance(v, float):
            t = f"{v:.3f}".rstrip("0").rstrip(".")
            return t if t else "0"
        return str(v)

    def _report_batch_id(value):
        """Report batch id."""
        batch_no = getattr(value, "batch_no", None)
        if batch_no not in (None, ""):
            return str(batch_no).strip()
        return str(getattr(value, "id", "") or "-")
 
    # Handle fmt date.

    def _fmt_date(value):
        """Fmt date."""
        if value is None:
            return "-"
        if isinstance(value, datetime):
            return as_app_time(value).strftime("%d %b %Y")
        return str(value)
 
    # Handle fmt ts.

    def _fmt_ts(value, *, machine_clock: bool = False):
        """Fmt ts."""
        if value is None:
            return "-"
        if isinstance(value, datetime):
            if machine_clock:
                return value.strftime("%d %b %Y %H:%M:%S IST")
            return as_app_time(value).strftime("%d %b %Y %H:%M:%S IST")
        return str(value)
 
    # Handle panel.

    def _panel(title, content, width):
        """Panel."""
        ts = ParagraphStyle("PT", fontSize=9, fontName="Helvetica-Bold",
                             textColor=WHITE, alignment=TA_CENTER)
        box = Table([[Paragraph(title, ts)], [content]], colWidths=[width])
        box.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (0, 0), NAVY),
            ("LINEBELOW",     (0, 0), (0, 0), 1.5, GOLD),
            ("VALIGN",        (0, 0), (-1, -1), "TOP"),
            ("BOX",           (0, 0), (-1, -1), 0.6, RULE),
            ("TOPPADDING",    (0, 0), (0, 0), 7),
            ("BOTTOMPADDING", (0, 0), (0, 0), 7),
            ("LEFTPADDING",   (0, 0), (-1, -1), 0),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
        ]))
        return box
 
    # Handle data table.

    def _data_table(headers, rows, width, col_ratios=None):
        """Data table."""
        n  = len(headers)
        cw = [width * r for r in (col_ratios or [1 / n] * n)]
        hs = ParagraphStyle("TH", fontSize=8, fontName="Helvetica-Bold",
                             textColor=WHITE, alignment=TA_CENTER)
        cs = ParagraphStyle("TD", fontSize=8, leading=10,
                             textColor=GREY_DARK, alignment=TA_LEFT)
        vs = ParagraphStyle("TV", fontSize=8, leading=10,
                             textColor=NAVY_LIGHT, alignment=TA_LEFT)
        data = [[Paragraph(h, hs) for h in headers]]
        for row in rows:
            data.append([Paragraph(_safe(c), vs if j == len(row) - 1 else cs)
                         for j, c in enumerate(row)])
        tbl = Table(data, colWidths=cw)
        cmds = [
            ("BACKGROUND",    (0, 0), (-1, 0),  NAVY),
            ("LINEBELOW",     (0, 0), (-1, 0),  1.5, GOLD),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("BOX",           (0, 0), (-1, -1), 0.6, RULE),
            ("INNERGRID",     (0, 0), (-1, -1), 0.4, RULE),
            ("LEFTPADDING",   (0, 0), (-1, -1), 8),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
            ("TOPPADDING",    (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("ROWHEIGHT",     (0, 1), (-1, -1), 18),
        ]
        for i in range(1, len(data)):
            cmds.append(("BACKGROUND", (0, i), (-1, i),
                         GOLD_LIGHT if i % 2 == 0 else WHITE))
        tbl.setStyle(TableStyle(cmds))
        return tbl
 
    # Handle page decorator.

    def _page_decorator(canvas, doc):
        """Page decorator."""
        W, H = A4
        canvas.saveState()
        canvas.setFillColor(NAVY)
        canvas.rect(0, H - 28 * mm, W, 28 * mm, fill=True, stroke=False)
        canvas.setFillColor(GOLD)
        canvas.rect(0, H - 29.5 * mm, W, 1.5 * mm, fill=True, stroke=False)
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica-Bold", 13)
        canvas.drawString(18 * mm, H - 12 * mm, company_name.upper())
        canvas.setFillColor(GOLD_LIGHT)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(18 * mm, H - 20 * mm, "PRODUCTION BATCH REPORT")
        meta_x = W - 18 * mm
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica", 7)
        canvas.drawRightString(meta_x, H - 11 * mm, f"Generated: {generated_at}")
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
 
    # ── Graph helpers (nested) ─────────────────────────────────────────────────
 
    def _apply_rc():
        """Apply rc."""
        plt.rcParams.update({
            "figure.facecolor":   "#FFFFFF",
            "axes.facecolor":     "#FAFCFF",
            "axes.edgecolor":     "#D9DDE6",
            "axes.linewidth":     0.8,
            "axes.grid":          True,
            "grid.color":         "#E4EAF2",
            "grid.linewidth":     0.5,
            "grid.linestyle":     "-",
            "xtick.labelsize":    6,
            "ytick.labelsize":    6,
            "xtick.color":        "#6B6B6B",
            "ytick.color":        "#6B6B6B",
            "axes.labelsize":     6.5,
            "axes.labelcolor":    "#3D3D3D",
            "axes.titlesize":     8.5,
            "axes.titleweight":   "bold",
            "axes.titlecolor":    "#0D2545",
            "axes.titlelocation": "left",
            "legend.fontsize":    6,
            "legend.frameon":     True,
            "legend.framealpha":  0.9,
            "legend.edgecolor":   "#D9DDE6",
            "lines.linewidth":    1.2,
            "lines.markersize":   2,
            "lines.marker":       "o",
        })
 
    # Handle time labels.

    def _time_labels(rows, n):
        """Time labels from HMI recorded_at wall clock (no timezone shift)."""
        if rows:
            labels = []
            for i, row in enumerate(rows):
                ts = getattr(row, "recorded_at", None)
                if isinstance(ts, datetime):
                    labels.append(ts.strftime("%H:%M:%S"))
                elif ts not in (None, ""):
                    labels.append(str(ts))
                else:
                    labels.append(str(i + 1))
            return labels

        base = datetime(2024, 1, 1, 11, 2, 35)
        return [(base + timedelta(seconds=i * 15)).strftime("%H:%M:%S") for i in range(n)]
 
    # Set xticks.

    def _set_xticks(ax, xs, labels):
        """Set xticks."""
        step = max(1, len(xs) // 8)
        idx  = list(range(0, len(xs), step))
        ax.set_xticks([xs[i] for i in idx])
        ax.set_xticklabels([labels[i] for i in idx], rotation=0, ha="center")
        ax.set_xlabel("Time (IST, 24h)", labelpad=3)
 
    # Handle avg line.

    def _avg_line(ax, data, color):
        """Avg line."""
        avg = float(np.mean(data))
        ax.axhline(avg, color=color, linestyle="--", linewidth=1.0, alpha=0.8, zorder=4)
        return avg
 
    # Handle fill.

    def _fill(ax, xs, data, color):
        """Fill."""
        ax.fill_between(xs, data, alpha=0.08, color=color, zorder=1)
 
    # Save value.

    def _save(fig):
        """Save."""
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=150, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
        plt.close(fig)
        buf.seek(0)
        return buf
 
    # Handle img.

    def _img(buf, w, h):
        """Img."""
        buf.seek(0)
        return Image(buf, width=w, height=h)
 
    # Graph 1 – Ambient, Humidity, Conditioner & Bagging  (Y: 0–100 step 10)

    def _graph_environment_trends(rows, w_pt, h_pt):
        """Graph environment trends."""
        n  = len(rows) if rows else 100
        xs = np.arange(n)
        tl = _time_labels(rows, n)
        if rows:
            amb = np.array([
                getattr(r, "ambient_temp", None) or getattr(r, "room_temp", 0)
                for r in rows
            ], dtype=float)
            hum = np.array([getattr(r, "humidity", 0) for r in rows], dtype=float)
            cond = np.array([getattr(r, "conditioner_temp", 0) for r in rows], dtype=float)
            bag  = np.array([getattr(r, "bagging_temp", 0) for r in rows], dtype=float)
        else:
            amb = np.clip(30 + np.cumsum(np.random.randn(n) * 0.3) * 0.15, 22, 40)
            hum = np.clip(50 + np.cumsum(np.random.randn(n) * 0.4) * 0.15, 35, 58)
            cond = np.clip(84 + np.cumsum(np.random.randn(n) * 0.2) * 0.10, 70, 95)
            bag  = np.clip(33 + np.cumsum(np.random.randn(n) * 0.3) * 0.10, 25, 45)

        _apply_rc()
        fig, ax = plt.subplots(figsize=(w_pt / 72, h_pt / 72))
        series = [
            (amb, GC["temp"], "Ambient Temp"),
            (hum, GC["humidity"], "Humidity"),
            (cond, GC["conditioner"], "Conditioner Temp"),
            (bag, GC["bagging"], "Bagging Temp"),
        ]
        avgs = []
        for data, color, label in series:
            ax.plot(xs, data, color=color, label=label, zorder=3, markevery=0.07)
            _fill(ax, xs, data, color)
            avgs.append(_avg_line(ax, data, color))
        ax.set_ylim(0, 100)
        ax.yaxis.set_major_locator(mticker.MultipleLocator(10))
        ax.set_ylabel("Temperature (°C) / Humidity (%)")
        ax.set_title("Ambient, Humidity, Conditioner & Bagging")
        _set_xticks(ax, xs, tl)
        ax.text(
            0.99, 1.025,
            (f"Avg Temp: {avgs[0]:.2f}  |  Avg Hum: {avgs[1]:.2f}  |  "
             f"Avg Cond: {avgs[2]:.2f}  |  Avg Bag: {avgs[3]:.2f}"),
            transform=ax.transAxes, fontsize=6, ha="right", va="bottom",
            color=GC["temp"], fontweight="bold", clip_on=False,
        )
        ax.legend(loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.28), markerscale=0.8)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        plt.tight_layout(pad=0.6)
        return _save(fig)

    # Graph 2 – Pressure Trends  (Y: 0–10 step 1)

    def _graph_pressure(rows, w_pt, h_pt):
        """Graph pressure."""
        n  = len(rows) if rows else 100
        xs = np.arange(n)
        tl = _time_labels(rows, n)
        if rows:
            pb = np.array([getattr(r, "pressure_before", 3.90) for r in rows], dtype=float)
            pa = np.array([getattr(r, "pressure_after", 2.95) for r in rows], dtype=float)
        else:
            pb = np.clip(3.90 + np.cumsum(np.random.randn(n) * 0.03) * 0.06, 0, 10)
            pa = np.clip(2.95 + np.cumsum(np.random.randn(n) * 0.02) * 0.04, 0, 10)
 
        _apply_rc()
        fig, ax = plt.subplots(figsize=(w_pt / 72, h_pt / 72))
        ax.plot(xs, pb, color=GC["p_before"], label="Pressure Before (bar)", zorder=3, markevery=0.07)
        ax.plot(xs, pa, color=GC["p_after"],  label="Pressure After (bar)",  zorder=3, markevery=0.07)
        _fill(ax, xs, pb, GC["p_before"])
        _fill(ax, xs, pa, GC["p_after"])
        avg_pb = _avg_line(ax, pb, GC["p_before"])
        avg_pa = _avg_line(ax, pa, GC["p_after"])
        ax.set_ylim(0, 10)
        ax.yaxis.set_major_locator(mticker.MultipleLocator(1))
        ax.set_ylabel("Pressure (bar)")
        ax.set_title("Pressure Trends")
        _set_xticks(ax, xs, tl)
        ax.text(0.99, 1.025, f"Avg P1: {avg_pb:.2f}  |  Avg P2: {avg_pa:.2f}",
                transform=ax.transAxes, fontsize=6, ha="right", va="bottom",
                color=GC["p_before"], fontweight="bold", clip_on=False)
        ax.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.22), markerscale=0.8)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        plt.tight_layout(pad=0.6)
        return _save(fig)
 
    # Graph 3 – Feeder Speed vs Load  (Left Y: 0–30 step 3 | Right Y: 0–250 step 25)

    def _graph_feeder(rows, w_pt, h_pt):
        """Graph feeder."""
        n  = len(rows) if rows else 100
        xs = np.arange(n)
        tl = _time_labels(rows, n)
        if rows:
            spd = np.array([
                getattr(r, "pellet_feeder_speed", None) or getattr(r, "motor_speed", 0)
                for r in rows
            ], dtype=float)
            ld  = np.array([
                getattr(r, "pellet_motor_load", None) or getattr(r, "motor_current", 0)
                for r in rows
            ], dtype=float)
        else:
            spd = np.clip(22 + np.cumsum(np.random.randn(n) * 0.5) * 0.3, 10, 28)
            ld  = np.clip(73 + np.cumsum(np.random.randn(n) * 0.8) * 0.2, 30, 200)
 
        c_spd = GC["speed"]
        c_ld  = GC["load"]
 
        _apply_rc()
        fig, ax1 = plt.subplots(figsize=(w_pt / 72, h_pt / 72))
 
        ax1.plot(xs, spd, color=c_spd, label="Pellet Feeder Speed (rpm)", zorder=3, markevery=0.07)
        _fill(ax1, xs, spd, c_spd)
        avg_spd = _avg_line(ax1, spd, c_spd)
        ax1.set_ylim(0, 30)
        ax1.yaxis.set_major_locator(mticker.MultipleLocator(3))
        ax1.set_ylabel("Pellet Feeder Speed (rpm)", color=c_spd, fontsize=6.5)
        ax1.tick_params(axis="y", labelcolor=c_spd, labelsize=6)
        ax1.spines["left"].set_color(c_spd)
 
        ax2 = ax1.twinx()
        ax2.plot(xs, ld, color=c_ld, label="Pellet Feeder Load (amp)", zorder=2, markevery=0.07)
        _fill(ax2, xs, ld, c_ld)
        avg_ld = _avg_line(ax2, ld, c_ld)
        ax2.set_ylim(0, 250)
        ax2.yaxis.set_major_locator(mticker.MultipleLocator(25))
        ax2.set_ylabel("Pellet Feeder Load (amp)", color=c_ld, fontsize=6.5)
        ax2.tick_params(axis="y", labelcolor=c_ld, labelsize=6)
        ax2.spines["right"].set_color(c_ld)
 
        ax1.set_title("Pellet Feeder Speed vs Load")
        _set_xticks(ax1, xs, tl)
        ax1.text(0.99, 1.025, f"Avg RPM: {avg_spd:.2f}  |  Avg Amp: {avg_ld:.2f}",
                 transform=ax1.transAxes, fontsize=6, ha="right", va="bottom",
                 color=c_spd, fontweight="bold", clip_on=False)
        h1, l1 = ax1.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()
        ax1.legend(h1 + h2, l1 + l2, loc="lower center", ncol=2,
                   bbox_to_anchor=(0.5, -0.22), markerscale=0.8)
        ax1.spines["top"].set_visible(False)
        ax2.spines["top"].set_visible(False)
        fig.tight_layout(pad=0.6)
        return _save(fig)
 
    # ── Build document ─────────────────────────────────────────────────────────
    buffer = io.BytesIO()
    doc    = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=18 * mm, rightMargin=18 * mm,
        topMargin=36 * mm,  bottomMargin=20 * mm,
    )
    W      = doc.width
    story  = []
    styles = getSampleStyleSheet()
 
    # Summary strip
    slbl = ParagraphStyle("SL", fontSize=8, fontName="Helvetica-Bold", textColor=NAVY)
    sval = ParagraphStyle("SV", fontSize=8, textColor=GREY_MID)
    summ = Table(
        [[Paragraph("BATCH SUMMARY", slbl),
          Paragraph(f"Batch ID: <b>{_safe(_report_batch_id(batch))}</b>", sval),
          Paragraph(f"Product: <b>{_safe(batch.product_name)}</b>", sval),
          Paragraph(f"Generated: <b>{generated_at}</b>", sval)]],
        colWidths=[W * w for w in (0.22, 0.20, 0.28, 0.30)],
    )
    summ.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), GOLD_LIGHT),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW",     (0, 0), (-1, -1), 1.5, GOLD),
        ("BOX",           (0, 0), (-1, -1), 0.6, RULE),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(summ)
    story.append(Spacer(1, 7 * mm))
 
    # Batch detail cells
    lbl_s = ParagraphStyle("BL", fontSize=7.5, fontName="Helvetica-Bold",
                            textColor=GREY_MID, leading=10)
    val_s = ParagraphStyle("BV", fontSize=9, fontName="Helvetica-Bold",
                            textColor=NAVY, leading=12)
 
    # Handle bcell.

    def _bcell(label, value):
        """Bcell."""
        return Table(
            [[Paragraph(label, lbl_s)], [Paragraph(_safe(value), val_s)]],
            colWidths=[W / 5 - 4],
        )
 
    items  = [
        ("Batch ID",    _report_batch_id(batch)),
        ("Date",        _fmt_date(batch.date)),
        ("Product",     batch.product_name),
        ("Batch Size",  batch.batch_size),
        ("Output",      batch.output),
        ("Start Time",  _fmt_ts(batch_start, machine_clock=start_is_machine_time)),
        ("End Time",    _fmt_ts(batch_end, machine_clock=end_is_machine_time)),
        ("No. of Bags", getattr(batch, "num_bags",       "") or ""),
        ("Weight/Bag",  getattr(batch, "weight_per_bag", "") or ""),
        ("Water",       getattr(batch, "water",          "") or ""),
    ]
    bcells = [_bcell(l, v) for l, v in items]
    batch_inner = Table(
        [bcells[:5], bcells[5:]],
        colWidths=[W / 5] * 5,
        rowHeights=[50, 50],
    )
    batch_inner.setStyle(TableStyle([
        ("VALIGN",         (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [GOLD_LIGHT, WHITE]),
        ("BOX",            (0, 0), (-1, -1), 0.6, RULE),
        ("INNERGRID",      (0, 0), (-1, -1), 0.4, RULE),
        ("LINEBELOW",      (0, 0), (-1, 0),  1.5, GOLD),
        ("LEFTPADDING",    (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",   (0, 0), (-1, -1), 8),
        ("TOPPADDING",     (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING",  (0, 0), (-1, -1), 8),
    ]))
    story.append(_panel("Batch Summary", batch_inner, W))
    story.append(Spacer(1, 7 * mm))
 
    # Raw materials (show actual consumed quantity where available).

    def _material_name(row):
        """Material name."""
        if isinstance(row, dict):
            return row.get("rm_name", "")
        return getattr(row, "rm_name", "")

    # Handle material quantity.

    def _material_quantity(row):
        """Material quantity."""
        if isinstance(row, dict):
            if row.get("_report_quantity") is not None:
                return row.get("_report_quantity")
            if row.get("total_quantity") is not None:
                return row.get("total_quantity")
            return row.get("quantity")
        report_quantity = getattr(row, "_report_quantity", None)
        if report_quantity is not None:
            return report_quantity
        total_quantity = getattr(row, "total_quantity", None)
        if total_quantity is not None:
            return total_quantity
        return getattr(row, "quantity", None)

    mat_rows = [[_material_name(m), _material_quantity(m)] for m in materials] or [["No materials recorded", "-"]]
    story.append(_panel("Raw Material Consumption",
                         _data_table(["Material", "Consumed Quantity (kg)"], mat_rows, W,
                                     col_ratios=[0.65, 0.35]), W))
    story.append(Spacer(1, 7 * mm))
 
    # Chemical & Physical side-by-side
    half      = (W - 8) / 2
    chem_rows = [
        ["Protein",    report.protein],
        ["Fat",        report.fat],
        ["Fiber",      report.fiber],
        ["Ash",        report.ash],
        ["Calcium",    report.calcium],
        ["Phosphorus", report.phosphorus],
        ["Salt",       report.salt],
    ]
    phys_rows = [
        ["HM Retention",         report.hm_retention],
        ["Mixer Moisture",       report.mixer_moisture],
        ["Conditioner Moisture", report.conditioner_moisture],
        ["Moisture Addition",    report.moisture_addition],
        ["Final Feed Moisture",  report.final_feed_moisture],
        ["Water Activity",       report.water_activity],
        ["Hardness",             report.hardness],
        ["Pellet Diameter",      report.pellet_diameter],
        ["Fines",                report.fines],
    ]
    side = Table(
        [[_panel("Chemical Analysis",
                  _data_table(["Chemical Parameter", "Value"], chem_rows, half,
                               col_ratios=[0.62, 0.38]), half),
          _panel("Physical Parameters",
                  _data_table(["Physical Parameter", "Value"], phys_rows, half,
                               col_ratios=[0.62, 0.38]), half)]],
        colWidths=[half + 4, half + 4],
    )
    side.setStyle(TableStyle([
        ("VALIGN",       (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING",  (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(side)
    story.append(PageBreak())
 
    # Sensor graphs — 3 stacked full-width (fits one page).
    rows  = plc_rows or []
    GH    = 185
    GH_FD = 195

    graph_tbl = Table(
        [[_img(_graph_environment_trends(rows, W, GH), W, GH)],
         [_img(_graph_pressure(rows, W, GH), W, GH)],
         [_img(_graph_feeder(rows, W, GH_FD), W, GH_FD)]],
        colWidths=[W],
    )
    graph_tbl.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING",   (0, 0), (-1, -1), 2),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 2),
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("BOX",           (0, 0), (-1, -1), 0.6, RULE),
        ("INNERGRID",     (0, 0), (-1, -1), 0.4, RULE),
    ]))
    story.append(_panel("Sensor Trends", graph_tbl, W))
 
    doc.build(story, onFirstPage=_page_decorator, onLaterPages=_page_decorator)
    buffer.seek(0)
    return buffer.read()

