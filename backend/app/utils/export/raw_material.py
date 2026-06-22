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

# Export raw material report as PDF bytes.
def export_raw_material_report_pdf(
    headers: list,
    rows: list,
    company_name: str = "GURDEV FEEDS INDIA PVT LTD.",
    date_column_index: int = 0,
) -> bytes:
 
    # ── Palette ───────────────────────────────────────────────────────────────
    """Export raw material report pdf."""
    NAVY       = HexColor("#0D2545")
    NAVY_LIGHT = HexColor("#1A3A6B")
    GOLD       = HexColor("#C8922A")
    GOLD_LIGHT = HexColor("#F5E6C8")
    GREY_DARK  = HexColor("#3D3D3D")
    GREY_MID   = HexColor("#6B6B6B")
    GREY_LIGHT = HexColor("#F2F4F7")
    WHITE      = HexColor("#FFFFFF")
    ROW_ALT    = HexColor("#F8FAFC")
    RULE       = HexColor("#D9DDE6")
    DATE_BG    = HexColor("#E8EEF7")
 
    # ── Constants ─────────────────────────────────────────────────────────────
    PAGE_W, PAGE_H = A4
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
        W, H = A4
 
        # Header band
        canvas.setFillColor(NAVY)
        canvas.rect(0, H - 28 * mm, W, 28 * mm, fill=True, stroke=False)
 
        # Gold accent stripe
        canvas.setFillColor(GOLD)
        canvas.rect(0, H - 29.5 * mm, W, 1.5 * mm, fill=True, stroke=False)
 
        # Company name
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica-Bold", 13)
        canvas.drawString(18 * mm, H - 12 * mm, company_name.upper())
 
        # Report subtitle
        canvas.setFillColor(GOLD_LIGHT)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(18 * mm, H - 20 * mm, "RAW MATERIAL INWARD REPORT")
 
        # Meta — right side
        meta_x = W - 18 * mm
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica", 7)
        canvas.drawRightString(meta_x, H - 11 * mm, f"Generated: {generated_at}")
        canvas.drawRightString(meta_x, H - 18 * mm, f"Total Entries: {len(normalized_rows)}")
 
        # Page number pill
        canvas.setFillColor(NAVY_LIGHT)
        canvas.roundRect(W - 36 * mm, H - 27 * mm, 16 * mm, 6 * mm, 1.5 * mm, fill=True, stroke=False)
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica-Bold", 7)
        canvas.drawCentredString(W - 28 * mm, H - 24.2 * mm, f"Page {doc.page}")
 
        # Footer band
        canvas.setFillColor(GREY_LIGHT)
        canvas.rect(0, 0, W, 14 * mm, fill=True, stroke=False)
        canvas.setFillColor(RULE)
        canvas.rect(0, 14 * mm, W, 0.4 * mm, fill=True, stroke=False)
        canvas.setFillColor(GREY_MID)
        canvas.setFont("Helvetica", 7)
        canvas.drawString(18 * mm, 5.5 * mm,
            f"© {app_now().year} {company_name}  |  Confidential – Internal Use Only")
        canvas.drawRightString(W - 18 * mm, 5.5 * mm, "Raw Material Management System")
 
        canvas.restoreState()
 
    # ── Paragraph styles ──────────────────────────────────────────────────────
    header_cell_style = ParagraphStyle(
        "RMHeaderCell", parent=styles["Normal"],
        fontSize=8, textColor=WHITE, fontName="Helvetica-Bold", leading=11,
    )
    data_cell_style = ParagraphStyle(
        "RMDataCell", parent=styles["Normal"],
        fontSize=8, textColor=GREY_DARK, leading=11,
    )
    summary_label_style = ParagraphStyle(
        "RMSummaryLabel", parent=styles["Normal"],
        fontSize=8, textColor=NAVY, fontName="Helvetica-Bold",
    )
    summary_value_style = ParagraphStyle(
        "RMSummaryValue", parent=styles["Normal"],
        fontSize=8, textColor=GREY_MID,
    )
    date_heading_style = ParagraphStyle(
        "RMDateHeading", parent=styles["Normal"],
        fontSize=9, textColor=NAVY, fontName="Helvetica-Bold", leading=13,
    )
    date_sub_style = ParagraphStyle(
        "RMDateSub", parent=styles["Normal"],
        fontSize=7.5, textColor=GREY_MID, leading=11,
    )
 
    # ── Summary strip ─────────────────────────────────────────────────────────
    summary_data = [[
        Paragraph("REPORT SUMMARY", summary_label_style),
        Paragraph(f"Total Entries: <b>{len(normalized_rows)}</b>", summary_value_style),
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

    def build_date_banner(display_date: str, entry_count: int) -> Table:
        """Build date banner."""
        banner_data = [[
            Paragraph(display_date, date_heading_style),
            Paragraph(f"{entry_count} entr{'y' if entry_count == 1 else 'ies'}", date_sub_style),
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

# Export raw material entry report as PDF bytes.
def export_raw_material_entry_report_pdf(
    sections: list[dict],
    company_name: str = "GURDEV FEEDS INDIA PVT LTD.",
) -> bytes:
 
    # ── Palette ───────────────────────────────────────────────────────────────
    """Export raw material entry report pdf."""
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
    FIELD_LABEL = HexColor("#1E3A5F")
    FIELD_BG    = HexColor("#EEF3FA")
 
    # ── Constants ─────────────────────────────────────────────────────────────
    PAGE_W, PAGE_H = A4
    MARGIN_H   = 18 * mm
    MARGIN_TOP = 36 * mm
    MARGIN_BOT = 20 * mm
    AVAIL_W    = PAGE_W - 2 * MARGIN_H
 
    generated_at = app_now().strftime("%d %B %Y, %H:%M")
    styles = getSampleStyleSheet()
 
    # Pull basic meta from first section for the header badge
    first_rows = list(sections[0].get("rows") or []) if sections else []
    meta = {str(r[0]): str(r[1]) for r in first_rows if len(r) >= 2}
    entry_code = meta.get("Entry Code") or "—"
    rm_type  = meta.get("RM Type",  "—")
    date_str = meta.get("Date",     "—")
 
    # ── Page decorator ────────────────────────────────────────────────────────

    def decorator(canvas, doc):
        """Decorator."""
        canvas.saveState()
        W, H = A4
 
        # Header band
        canvas.setFillColor(NAVY)
        canvas.rect(0, H - 28 * mm, W, 28 * mm, fill=True, stroke=False)
        canvas.setFillColor(GOLD)
        canvas.rect(0, H - 29.5 * mm, W, 1.5 * mm, fill=True, stroke=False)
 
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica-Bold", 13)
        canvas.drawString(18 * mm, H - 12 * mm, company_name.upper())
 
        canvas.setFillColor(GOLD_LIGHT)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(18 * mm, H - 20 * mm, "RAW MATERIAL ENTRY REPORT")
 
        meta_x = W - 18 * mm
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica", 7)
        canvas.drawRightString(meta_x, H - 11 * mm, f"Generated: {generated_at}")
        canvas.drawRightString(meta_x, H - 18 * mm, f"Entry Code: {entry_code}  |  {rm_type}")
 
        canvas.setFillColor(NAVY_LIGHT)
        canvas.roundRect(W - 36 * mm, H - 27 * mm, 16 * mm, 6 * mm, 1.5 * mm, fill=True, stroke=False)
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica-Bold", 7)
        canvas.drawCentredString(W - 28 * mm, H - 24.2 * mm, f"Page {doc.page}")
 
        # Footer
        canvas.setFillColor(GREY_LIGHT)
        canvas.rect(0, 0, W, 14 * mm, fill=True, stroke=False)
        canvas.setFillColor(RULE)
        canvas.rect(0, 14 * mm, W, 0.4 * mm, fill=True, stroke=False)
        canvas.setFillColor(GREY_MID)
        canvas.setFont("Helvetica", 7)
        canvas.drawString(18 * mm, 5.5 * mm,
            f"© {app_now().year} {company_name}  |  Confidential – Internal Use Only")
        canvas.drawRightString(W - 18 * mm, 5.5 * mm, "Raw Material Management System")
 
        canvas.restoreState()
 
    # ── Paragraph styles ──────────────────────────────────────────────────────
    label_style = ParagraphStyle(
        "RMELabel", parent=styles["Normal"],
        fontSize=8, textColor=FIELD_LABEL, fontName="Helvetica-Bold", leading=11,
    )
    value_style = ParagraphStyle(
        "RMEValue", parent=styles["Normal"],
        fontSize=8, textColor=GREY_DARK, leading=11,
    )
    section_title_style = ParagraphStyle(
        "RMESectionTitle", parent=styles["Normal"],
        fontSize=9, textColor=WHITE, fontName="Helvetica-Bold",
    )
 
    # ── Helper: section heading bar ───────────────────────────────────────────

    def build_section_heading(title: str) -> Table:
        """Build section heading."""
        t = Table([[Paragraph(title, section_title_style)]], colWidths=[AVAIL_W])
        t.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), NAVY),
            ("LEFTPADDING",   (0, 0), (-1, -1), 10),
            ("TOPPADDING",    (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ("LINEBEFORE",    (0, 0), (0, -1),  4, GOLD),
        ]))
        return t
 
    # ── Helper: Field/Value or Parameter/Value — 2-column card ───────────────

    def build_field_value_table(rows: list) -> Table:
        """Build field value table."""
        normalized = [list(r) for r in (rows or [])]
        if not normalized:
            normalized = [["No data available", "—"]]
 
        # Layout: pair rows into 4-column grid [label, value, label, value]
        paired = []
        for i in range(0, len(normalized), 2):
            left_k  = str(normalized[i][0])   if len(normalized[i]) > 0 else ""
            left_v  = str(normalized[i][1])   if len(normalized[i]) > 1 else ""
            if i + 1 < len(normalized):
                right_k = str(normalized[i+1][0]) if len(normalized[i+1]) > 0 else ""
                right_v = str(normalized[i+1][1]) if len(normalized[i+1]) > 1 else ""
            else:
                right_k, right_v = "", ""
 
            paired.append([
                Paragraph(left_k,  label_style),
                Paragraph(left_v,  value_style),
                Paragraph(right_k, label_style),
                Paragraph(right_v, value_style),
            ])
 
        col_widths = [AVAIL_W * w for w in (0.22, 0.28, 0.22, 0.28)]
        tbl = Table(paired, colWidths=col_widths)
 
        row_cmds = [
            ("BACKGROUND", (0, i), (-1, i), FIELD_BG if i % 2 == 0 else WHITE)
            for i in range(len(paired))
        ]
        tbl.setStyle(TableStyle([
            # Label columns always tinted
            ("BACKGROUND",    (0, 0), (0, -1),  FIELD_BG),
            ("BACKGROUND",    (2, 0), (2, -1),  FIELD_BG),
            ("LEFTPADDING",   (0, 0), (-1, -1), 9),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 9),
            ("TOPPADDING",    (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("LINEAFTER",     (0, 0), (0, -1),  0.4, RULE),
            ("LINEAFTER",     (1, 0), (1, -1),  1.0, RULE),   # centre divider
            ("LINEAFTER",     (2, 0), (2, -1),  0.4, RULE),
            ("LINEBELOW",     (0, 0), (-1, -2), 0.4, RULE),
            ("BOX",           (0, 0), (-1, -1), 0.8, RULE),
        ] + row_cmds))
        return tbl
 
    # ── Entry banner ──────────────────────────────────────────────────────────
    banner_id_style = ParagraphStyle(
        "RMEBannerId", parent=styles["Normal"],
        fontSize=12, textColor=NAVY, fontName="Helvetica-Bold", leading=15,
    )
    banner_sub_style = ParagraphStyle(
        "RMEBannerSub", parent=styles["Normal"],
        fontSize=7.5, textColor=GREY_MID, leading=11,
    )
    banner_tag_style = ParagraphStyle(
        "RMEBannerTag", parent=styles["Normal"],
        fontSize=7, textColor=NAVY, fontName="Helvetica-Bold", alignment=2,
    )
 
    banner_data = [[
        [
            Paragraph(f"Entry #{entry_code} — {rm_type}", banner_id_style),
            Paragraph(f"Inward Date: {date_str}", banner_sub_style),
        ],
        [Paragraph("ENTRY RECORD", banner_tag_style)],
    ]]
    banner = Table(banner_data, colWidths=[AVAIL_W * 0.72, AVAIL_W * 0.28])
    banner.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), GOLD_LIGHT),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("TOPPADDING",    (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ("LINEBEFORE",    (0, 0), (0, -1),  4, GOLD),
        ("LINEBELOW",     (0, 0), (-1, -1), 1.5, GOLD),
        ("BOX",           (0, 0), (-1, -1), 0.6, RULE),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN",         (1, 0), (1, -1),  "RIGHT"),
    ]))
 
    # ── Assemble story ────────────────────────────────────────────────────────
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=MARGIN_H, rightMargin=MARGIN_H,
        topMargin=MARGIN_TOP, bottomMargin=MARGIN_BOT,
    )
 
    story = [banner, Spacer(1, 5 * mm)]
 
    for i, section in enumerate(sections or []):
        title   = section.get("title") or "Section"
        rows    = section.get("rows") or []
 
        story.append(KeepTogether([
            build_section_heading(title),
            Spacer(1, 1.5 * mm),
            build_field_value_table(rows),
        ]))
 
        if i < len(sections) - 1:
            story.append(Spacer(1, 5 * mm))
 
    doc.build(story, onFirstPage=decorator, onLaterPages=decorator)
    buffer.seek(0)
    return buffer.read()

# Export raw material report as Excel bytes.
def export_raw_material_report_excel(headers: list, rows: list) -> bytes:
    """Export raw material report excel."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Raw Material"

    normalized_rows = _normalize_rows(rows)
    col_count = max(len(headers), 1)
    table_headers = headers or [f"Column {i + 1}" for i in range(col_count)]

    ws.append(["Raw Material Report"])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col_count)
    ws["A1"].font = Font(bold=True, color="FFFFFF", size=13)
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws["A1"].fill = _excel_fill("5A3A12")

    ws.append([f"Generated: {_generated_at_text()} | Entries: {len(normalized_rows)}"])
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col_count)
    ws["A2"].font = Font(italic=True, color="6B4F2A", size=10)
    ws["A2"].alignment = Alignment(horizontal="center")
    ws["A2"].fill = _excel_fill("F7EEDF")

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
        header_fill=_excel_fill("7C4A03"),
        alt_row_fill=_excel_fill("FCF7EF"),
        border_color="C6A57A",
    )
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:{ws.cell(row=header_row, column=col_count).coordinate[:-len(str(header_row))]}{last_data_row}"
    _excel_autofit_columns(ws)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()

# Export raw material entry report as Excel bytes.
def export_raw_material_entry_report_excel(sections: list[dict]) -> bytes:
    """Export raw material entry report excel."""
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

        ws.append(["Raw Material Entry Report"])
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col_count)
        ws["A1"].font = Font(bold=True, color="FFFFFF", size=13)
        ws["A1"].alignment = Alignment(horizontal="center")
        ws["A1"].fill = _excel_fill("7C2D12")

        ws.append([f"{title} | Generated: {_generated_at_text()}"])
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col_count)
        ws["A2"].font = Font(italic=True, color="7C2D12", size=10)
        ws["A2"].alignment = Alignment(horizontal="center")
        ws["A2"].fill = _excel_fill("FFEDD5")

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
            header_fill=_excel_fill("C2410C"),
            alt_row_fill=_excel_fill("FFF7ED"),
            border_color="E3B28A",
        )
        ws.freeze_panes = "A5"
        ws.auto_filter.ref = f"A4:{ws.cell(row=header_row, column=col_count).coordinate[:-len(str(header_row))]}{last_data_row}"
        _excel_autofit_columns(ws)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()

