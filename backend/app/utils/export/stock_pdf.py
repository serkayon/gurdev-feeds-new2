"""Stock report PDF exports (RM, feed, overall)."""

import io
from collections import OrderedDict

from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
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

# Export rm stock report as PDF bytes.
def export_rm_stock_report_pdf(
    headers: list,
    rows: list,
    company_name: str = "GURDEV FEEDS INDIA PVT LTD.",
    date_column_index: int = 0,
) -> bytes:
 
    """Export rm stock report pdf."""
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
 
    PAGE_W, PAGE_H = A4
    MARGIN_H   = 18 * mm
    MARGIN_TOP = 36 * mm
    MARGIN_BOT = 20 * mm
    AVAIL_W    = PAGE_W - 2 * MARGIN_H
 
    generated_at    = app_now().strftime("%d %B %Y, %H:%M")
    normalized_rows = [list(r) if not isinstance(r, list) else r for r in rows]
    styles          = getSampleStyleSheet()
 
    grouped: OrderedDict[str, list] = OrderedDict()
    for row in normalized_rows:
        date_key = str(row[date_column_index]).strip()
        try:
            display_date = datetime.strptime(date_key, "%Y-%m-%d").strftime("%d %B %Y")
        except ValueError:
            display_date = date_key
        grouped.setdefault(display_date, []).append(row)
 
    # Handle decorator.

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
        canvas.drawString(18 * mm, H - 20 * mm, "RAW MATERIAL STOCK REPORT")
        meta_x = W - 18 * mm
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica", 7)
        canvas.drawRightString(meta_x, H - 11 * mm, f"Generated: {generated_at}")
        canvas.drawRightString(meta_x, H - 18 * mm, f"Total Rows: {len(normalized_rows)}")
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
        canvas.drawString(18 * mm, 5.5 * mm, f"© {app_now().year} {company_name}  |  Confidential – Internal Use Only")
        canvas.drawRightString(W - 18 * mm, 5.5 * mm, "Raw Material Management System")
        canvas.restoreState()
 
    header_cell_style = ParagraphStyle("RMSRHeaderCell", parent=styles["Normal"], fontSize=8, textColor=WHITE, fontName="Helvetica-Bold", leading=11)
    data_cell_style   = ParagraphStyle("RMSRDataCell",   parent=styles["Normal"], fontSize=8, textColor=GREY_DARK, leading=11)
    summary_label_style = ParagraphStyle("RMSRSummaryLabel", parent=styles["Normal"], fontSize=8, textColor=NAVY, fontName="Helvetica-Bold")
    summary_value_style = ParagraphStyle("RMSRSummaryValue", parent=styles["Normal"], fontSize=8, textColor=GREY_MID)
    date_heading_style  = ParagraphStyle("RMSRDateHeading",  parent=styles["Normal"], fontSize=9, textColor=NAVY, fontName="Helvetica-Bold", leading=13)
    date_sub_style      = ParagraphStyle("RMSRDateSub",      parent=styles["Normal"], fontSize=7.5, textColor=GREY_MID, leading=11)
 
    summary_data = [[
        Paragraph("RM STOCK LEDGER", summary_label_style),
        Paragraph(f"Total Rows: <b>{len(normalized_rows)}</b>", summary_value_style),
        Paragraph(f"Days: <b>{len(grouped)}</b>", summary_value_style),
        Paragraph(f"Generated: <b>{generated_at}</b>", summary_value_style),
    ]]
    summary_tbl = Table(summary_data, colWidths=[AVAIL_W * w for w in (0.28, 0.18, 0.18, 0.36)])
    summary_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), GOLD_LIGHT),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),  ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW",     (0, 0), (-1, -1), 1.5, GOLD),
        ("BOX",           (0, 0), (-1, -1), 0.6, RULE),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
 
    # Build day table.

    def build_day_table(day_rows):
        """Build day table."""
        col_w = AVAIL_W / max(len(headers), 1)
        td = [[Paragraph(str(h), header_cell_style) for h in headers]]
        for row in day_rows:
            td.append([Paragraph(str(cell), data_cell_style) for cell in row])
        tbl = Table(td, colWidths=[col_w] * len(headers), repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND",     (0, 0), (-1, 0),  NAVY),
            ("TOPPADDING",     (0, 0), (-1, 0),  9), ("BOTTOMPADDING", (0, 0), (-1, 0), 9),
            ("TOPPADDING",     (0, 1), (-1, -1), 6), ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, ROW_ALT]),
            ("LEFTPADDING",    (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("VALIGN",         (0, 0), (-1, -1), "MIDDLE"),
            ("LINEBELOW",      (0, 0), (-1, 0),  1.5, GOLD),
            ("LINEBELOW",      (0, 1), (-1, -1), 0.4, RULE),
            ("LINEAFTER",      (0, 0), (-2, -1), 0.4, RULE),
            ("BOX",            (0, 0), (-1, -1), 0.8, RULE),
        ]))
        return tbl
 
    # Build date banner.

    def build_date_banner(display_date, row_count):
        """Build date banner."""
        bd = [[
            Paragraph(display_date, date_heading_style),
            Paragraph(f"{row_count} entr{'y' if row_count == 1 else 'ies'}", date_sub_style),
        ]]
        b = Table(bd, colWidths=[AVAIL_W * 0.75, AVAIL_W * 0.25])
        b.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), DATE_BG),
            ("LEFTPADDING",   (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING",    (0, 0), (-1, -1), 7),  ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ("LINEBEFORE",    (0, 0), (0, -1),  3, NAVY),
            ("LINEBELOW",     (0, 0), (-1, -1), 0.5, RULE),
            ("ALIGN",         (1, 0), (1, 0),   "RIGHT"),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ]))
        return b
 
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=MARGIN_H, rightMargin=MARGIN_H, topMargin=MARGIN_TOP, bottomMargin=MARGIN_BOT)
 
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

# Export rm individual stock report as PDF bytes.
def export_rm_individual_stock_report_pdf(
    headers: list,
    rows: list,
    company_name: str = "GURDEV FEEDS INDIA PVT LTD.",
) -> bytes:
 
    # ── Palette ───────────────────────────────────────────────────────────────
    """Export rm individual stock report pdf."""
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
    ZERO_FG     = HexColor("#991B1B")   # red text for zero/empty stock
    ZERO_BG     = HexColor("#FEF2F2")
    LOW_FG      = HexColor("#92400E")   # amber for low stock
    LOW_BG      = HexColor("#FFFBEB")
 
    # ── Constants ─────────────────────────────────────────────────────────────
    PAGE_W, PAGE_H = A4
    MARGIN_H   = 18 * mm
    MARGIN_TOP = 36 * mm
    MARGIN_BOT = 20 * mm
    AVAIL_W    = PAGE_W - 2 * MARGIN_H
 
    generated_at    = app_now().strftime("%d %B %Y, %H:%M")
    normalized_rows = [list(r) if not isinstance(r, list) else r for r in rows]
    styles          = getSampleStyleSheet()
 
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
        canvas.drawString(18 * mm, H - 20 * mm, "RAW MATERIAL STOCK SUMMARY")
 
        meta_x = W - 18 * mm
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica", 7)
        canvas.drawRightString(meta_x, H - 11 * mm, f"Generated: {generated_at}")
        canvas.drawRightString(meta_x, H - 18 * mm, f"Total Items: {len(normalized_rows)}")
 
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
        canvas.drawRightString(W - 18 * mm, 5.5 * mm, "Raw Material Management System")
 
        canvas.restoreState()
 
    # ── Paragraph styles ──────────────────────────────────────────────────────
    header_style = ParagraphStyle(
        "RMSHeader", parent=styles["Normal"],
        fontSize=8, textColor=WHITE, fontName="Helvetica-Bold", leading=11,
    )
    cell_style = ParagraphStyle(
        "RMSCell", parent=styles["Normal"],
        fontSize=8, textColor=GREY_DARK, leading=11,
    )
    zero_style = ParagraphStyle(
        "RMSZero", parent=styles["Normal"],
        fontSize=8, textColor=ZERO_FG, fontName="Helvetica-Bold", leading=11,
    )
    low_style = ParagraphStyle(
        "RMSLow", parent=styles["Normal"],
        fontSize=8, textColor=LOW_FG, fontName="Helvetica-Bold", leading=11,
    )
    summary_label_style = ParagraphStyle(
        "RMSSummaryLabel", parent=styles["Normal"],
        fontSize=8, textColor=NAVY, fontName="Helvetica-Bold",
    )
    summary_value_style = ParagraphStyle(
        "RMSSummaryValue", parent=styles["Normal"],
        fontSize=8, textColor=GREY_MID,
    )
    section_style = ParagraphStyle(
        "RMSSection", parent=styles["Normal"],
        fontSize=9, textColor=NAVY, fontName="Helvetica-Bold", spaceAfter=4,
    )
 
    # ── Compute summary stats ─────────────────────────────────────────────────
    stock_values = []
    for r in normalized_rows:
        try:
            stock_values.append(float(r[1]))
        except (IndexError, ValueError, TypeError):
            stock_values.append(0.0)
 
    total_stock  = sum(stock_values)
    zero_count   = sum(1 for v in stock_values if v == 0)
    low_count    = sum(1 for v in stock_values if 0 < v < 500)
 
    # ── Summary strip ─────────────────────────────────────────────────────────
    summary_data = [[
        Paragraph("STOCK OVERVIEW", summary_label_style),
        Paragraph(f"Total Items: <b>{len(normalized_rows)}</b>", summary_value_style),
        Paragraph(f"Total Stock: <b>{total_stock:,.1f} kg</b>", summary_value_style),
        Paragraph(f"Zero Stock: <b>{zero_count}</b>", summary_value_style),
        Paragraph(f"Low Stock (&lt;500kg): <b>{low_count}</b>", summary_value_style),
    ]]
    summary_tbl = Table(
        summary_data,
        colWidths=[AVAIL_W * w for w in (0.22, 0.18, 0.24, 0.18, 0.18)],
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
 
    # ── Stock table ───────────────────────────────────────────────────────────
    # Use a wider left column for RM name, narrower right for stock value
    COL_NAME  = AVAIL_W * 0.60
    COL_STOCK = AVAIL_W * 0.40
 
    table_data = [[Paragraph(str(h), header_style) for h in (headers or ["RM Type", "Current Stock (kg)"])]]
 
    row_cmds = []
    for i, (row, stock_val) in enumerate(zip(normalized_rows, stock_values), start=1):
        name = str(row[0]) if len(row) > 0 else "—"
        val  = str(row[1]) if len(row) > 1 else "—"
 
        if stock_val == 0:
            name_p = Paragraph(name, zero_style)
            val_p  = Paragraph(val,  zero_style)
            row_cmds.append(("BACKGROUND", (0, i), (-1, i), ZERO_BG))
        elif stock_val < 500:
            name_p = Paragraph(name, low_style)
            val_p  = Paragraph(val,  low_style)
            row_cmds.append(("BACKGROUND", (0, i), (-1, i), LOW_BG))
        else:
            name_p = Paragraph(name, cell_style)
            val_p  = Paragraph(val,  cell_style)
            bg = WHITE if i % 2 == 1 else ROW_ALT
            row_cmds.append(("BACKGROUND", (0, i), (-1, i), bg))
 
        table_data.append([name_p, val_p])
 
    stock_tbl = Table(table_data, colWidths=[COL_NAME, COL_STOCK], repeatRows=1)
    stock_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),  NAVY),
        ("TOPPADDING",    (0, 0), (-1, 0),  9),
        ("BOTTOMPADDING", (0, 0), (-1, 0),  9),
        ("TOPPADDING",    (0, 1), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN",         (1, 0), (1, -1),  "RIGHT"),   # stock values right-aligned
        ("LINEBELOW",     (0, 0), (-1, 0),  1.5, GOLD),
        ("LINEBELOW",     (0, 1), (-1, -1), 0.4, RULE),
        ("LINEAFTER",     (0, 0), (0, -1),  0.4, RULE),
        ("BOX",           (0, 0), (-1, -1), 0.8, RULE),
    ] + row_cmds))
 
    # ── Legend ────────────────────────────────────────────────────────────────
    legend_data = [[
        Paragraph("■", ParagraphStyle("lz", parent=styles["Normal"], fontSize=8, textColor=ZERO_FG)),
        Paragraph("Zero Stock", ParagraphStyle("lzt", parent=styles["Normal"], fontSize=7.5, textColor=ZERO_FG)),
        Paragraph("■", ParagraphStyle("ll", parent=styles["Normal"], fontSize=8, textColor=LOW_FG)),
        Paragraph("Low Stock (&lt;500 kg)", ParagraphStyle("llt", parent=styles["Normal"], fontSize=7.5, textColor=LOW_FG)),
    ]]
    legend = Table(legend_data, colWidths=[5 * mm, 30 * mm, 5 * mm, 40 * mm])
    legend.setStyle(TableStyle([
        ("LEFTPADDING",   (0, 0), (-1, -1), 2),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 4),
        ("TOPPADDING",    (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
 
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
        Paragraph("Current Stock Levels", section_style),
        HRFlowable(width="100%", thickness=0.6, color=RULE, spaceAfter=4),
        stock_tbl,
        Spacer(1, 3 * mm),
        legend,
    ]
    doc.build(story, onFirstPage=decorator, onLaterPages=decorator)
    buffer.seek(0)
    return buffer.read()

# Export feed individual stock report as PDF bytes.
def export_feed_individual_stock_report_pdf(
    headers: list,
    rows: list,
    company_name: str = "GURDEV FEEDS INDIA PVT LTD.",
) -> bytes:
 
    # ── Palette ───────────────────────────────────────────────────────────────
    """Export feed individual stock report pdf."""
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
    ZERO_FG     = HexColor("#991B1B")   # red text for zero/empty stock
    ZERO_BG     = HexColor("#FEF2F2")
    LOW_FG      = HexColor("#92400E")   # amber for low stock
    LOW_BG      = HexColor("#FFFBEB")
 
    # ── Constants ─────────────────────────────────────────────────────────────
    PAGE_W, PAGE_H = A4
    MARGIN_H   = 18 * mm
    MARGIN_TOP = 36 * mm
    MARGIN_BOT = 20 * mm
    AVAIL_W    = PAGE_W - 2 * MARGIN_H
 
    generated_at    = app_now().strftime("%d %B %Y, %H:%M")
    normalized_rows = [list(r) if not isinstance(r, list) else r for r in rows]
    styles          = getSampleStyleSheet()
 
    # ── Page decorator ────────────────────────────────────────────────────────

    def decorator(canvas, doc):
        """Decorator."""
        canvas.saveState()
        W, H = A4
 
        # Header bar
        canvas.setFillColor(NAVY)
        canvas.rect(0, H - 28 * mm, W, 28 * mm, fill=True, stroke=False)
        canvas.setFillColor(GOLD)
        canvas.rect(0, H - 29.5 * mm, W, 1.5 * mm, fill=True, stroke=False)
 
        # Company name
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica-Bold", 13)
        canvas.drawString(18 * mm, H - 12 * mm, company_name.upper())
 
        # Report subtitle
        canvas.setFillColor(GOLD_LIGHT)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(18 * mm, H - 20 * mm, "FEED STOCK SUMMARY")
 
        # Meta info (right-aligned)
        meta_x = W - 18 * mm
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica", 7)
        canvas.drawRightString(meta_x, H - 11 * mm, f"Generated: {generated_at}")
        canvas.drawRightString(meta_x, H - 18 * mm, f"Total Items: {len(normalized_rows)}")
 
        # Page number badge
        canvas.setFillColor(NAVY_LIGHT)
        canvas.roundRect(W - 36 * mm, H - 27 * mm, 16 * mm, 6 * mm, 1.5 * mm, fill=True, stroke=False)
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica-Bold", 7)
        canvas.drawCentredString(W - 28 * mm, H - 24.2 * mm, f"Page {doc.page}")
 
        # Footer bar
        canvas.setFillColor(GREY_LIGHT)
        canvas.rect(0, 0, W, 14 * mm, fill=True, stroke=False)
        canvas.setFillColor(RULE)
        canvas.rect(0, 14 * mm, W, 0.4 * mm, fill=True, stroke=False)
        canvas.setFillColor(GREY_MID)
        canvas.setFont("Helvetica", 7)
        canvas.drawString(18 * mm, 5.5 * mm,
            f"© {app_now().year} {company_name}  |  Confidential – Internal Use Only")
        canvas.drawRightString(W - 18 * mm, 5.5 * mm, "Feed Stock Management System")
 
        canvas.restoreState()
 
    # ── Paragraph styles ──────────────────────────────────────────────────────
    header_style = ParagraphStyle(
        "FeedHeader", parent=styles["Normal"],
        fontSize=8, textColor=WHITE, fontName="Helvetica-Bold", leading=11,
    )
    cell_style = ParagraphStyle(
        "FeedCell", parent=styles["Normal"],
        fontSize=8, textColor=GREY_DARK, leading=11,
    )
    zero_style = ParagraphStyle(
        "FeedZero", parent=styles["Normal"],
        fontSize=8, textColor=ZERO_FG, fontName="Helvetica-Bold", leading=11,
    )
    low_style = ParagraphStyle(
        "FeedLow", parent=styles["Normal"],
        fontSize=8, textColor=LOW_FG, fontName="Helvetica-Bold", leading=11,
    )
    summary_label_style = ParagraphStyle(
        "FeedSummaryLabel", parent=styles["Normal"],
        fontSize=8, textColor=NAVY, fontName="Helvetica-Bold",
    )
    summary_value_style = ParagraphStyle(
        "FeedSummaryValue", parent=styles["Normal"],
        fontSize=8, textColor=GREY_MID,
    )
    section_style = ParagraphStyle(
        "FeedSection", parent=styles["Normal"],
        fontSize=9, textColor=NAVY, fontName="Helvetica-Bold", spaceAfter=4,
    )
 
    # ── Compute summary stats ─────────────────────────────────────────────────
    # Stock value is the LAST column (index -1 or index 2 for a 3-col layout)
    stock_values = []
    for r in normalized_rows:
        try:
            stock_values.append(float(r[-1]))
        except (IndexError, ValueError, TypeError):
            stock_values.append(0.0)
 
    total_stock = sum(stock_values)
    zero_count  = sum(1 for v in stock_values if v == 0)
    low_count   = sum(1 for v in stock_values if 0 < v < 500)
 
    # ── Summary strip ─────────────────────────────────────────────────────────
    summary_data = [[
        Paragraph("STOCK OVERVIEW", summary_label_style),
        Paragraph(f"Total Items: <b>{len(normalized_rows)}</b>", summary_value_style),
        Paragraph(f"Total Stock: <b>{total_stock:,.1f} kg</b>", summary_value_style),
        Paragraph(f"Zero Stock: <b>{zero_count}</b>", summary_value_style),
        Paragraph(f"Low Stock (&lt;500kg): <b>{low_count}</b>", summary_value_style),
    ]]
    summary_tbl = Table(
        summary_data,
        colWidths=[AVAIL_W * w for w in (0.22, 0.18, 0.24, 0.18, 0.18)],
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
 
    # ── Feed table ────────────────────────────────────────────────────────────
    # 3-column layout: Feed Type | Bag Size Mix | Available Stock (kg)
    resolved_headers = headers or ["Feed Type", "Bag Size Mix", "Available Stock (kg)"]
    num_cols = len(resolved_headers)
 
    if num_cols == 3:
        col_widths = [AVAIL_W * 0.42, AVAIL_W * 0.28, AVAIL_W * 0.30]
    elif num_cols == 2:
        col_widths = [AVAIL_W * 0.60, AVAIL_W * 0.40]
    else:
        # Distribute evenly
        col_widths = [AVAIL_W / num_cols] * num_cols
 
    table_data = [[Paragraph(str(h), header_style) for h in resolved_headers]]
 
    row_cmds = []
    for i, (row, stock_val) in enumerate(zip(normalized_rows, stock_values), start=1):
        # Pad or trim row to match column count
        padded = list(row) + ["—"] * num_cols
        padded = padded[:num_cols]
 
        if stock_val == 0:
            styled = [Paragraph(str(v), zero_style) for v in padded]
            row_cmds.append(("BACKGROUND", (0, i), (-1, i), ZERO_BG))
        elif stock_val < 500:
            styled = [Paragraph(str(v), low_style) for v in padded]
            row_cmds.append(("BACKGROUND", (0, i), (-1, i), LOW_BG))
        else:
            styled = [Paragraph(str(v), cell_style) for v in padded]
            bg = WHITE if i % 2 == 1 else ROW_ALT
            row_cmds.append(("BACKGROUND", (0, i), (-1, i), bg))
 
        table_data.append(styled)
 
    feed_tbl = Table(table_data, colWidths=col_widths, repeatRows=1)
 
    # Build vertical divider commands for every interior column boundary
    divider_cmds = [
        ("LINEAFTER", (c, 0), (c, -1), 0.4, RULE)
        for c in range(num_cols - 1)
    ]
 
    feed_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),  NAVY),
        ("TOPPADDING",    (0, 0), (-1, 0),  9),
        ("BOTTOMPADDING", (0, 0), (-1, 0),  9),
        ("TOPPADDING",    (0, 1), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN",         (num_cols - 1, 0), (num_cols - 1, -1), "RIGHT"),   # stock col right-aligned
        ("LINEBELOW",     (0, 0), (-1, 0),  1.5, GOLD),
        ("LINEBELOW",     (0, 1), (-1, -1), 0.4, RULE),
        ("BOX",           (0, 0), (-1, -1), 0.8, RULE),
    ] + divider_cmds + row_cmds))
 
    # ── Legend ────────────────────────────────────────────────────────────────
    legend_data = [[
        Paragraph("■", ParagraphStyle("flz",  parent=styles["Normal"], fontSize=8,   textColor=ZERO_FG)),
        Paragraph("Zero Stock",         ParagraphStyle("flzt", parent=styles["Normal"], fontSize=7.5, textColor=ZERO_FG)),
        Paragraph("■", ParagraphStyle("fll",  parent=styles["Normal"], fontSize=8,   textColor=LOW_FG)),
        Paragraph("Low Stock (&lt;500 kg)", ParagraphStyle("fllt", parent=styles["Normal"], fontSize=7.5, textColor=LOW_FG)),
    ]]
    legend = Table(legend_data, colWidths=[5 * mm, 30 * mm, 5 * mm, 40 * mm])
    legend.setStyle(TableStyle([
        ("LEFTPADDING",   (0, 0), (-1, -1), 2),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 4),
        ("TOPPADDING",    (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
 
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
        Paragraph("Current Feed Stock Levels", section_style),
        HRFlowable(width="100%", thickness=0.6, color=RULE, spaceAfter=4),
        feed_tbl,
        Spacer(1, 3 * mm),
        legend,
    ]
    doc.build(story, onFirstPage=decorator, onLaterPages=decorator)
    buffer.seek(0)
    return buffer.read()

# Export feed stock report as PDF bytes.
def export_feed_stock_report_pdf(
    headers: list,
    rows: list,
    company_name: str = "GURDEV FEEDS INDIA PVT LTD.",
    date_column_index: int = 0,
) -> bytes:
 
    """Export feed stock report pdf."""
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
 
    PAGE_W, PAGE_H = A4
    MARGIN_H   = 18 * mm
    MARGIN_TOP = 36 * mm
    MARGIN_BOT = 20 * mm
    AVAIL_W    = PAGE_W - 2 * MARGIN_H
 
    generated_at    = app_now().strftime("%d %B %Y, %H:%M")
    normalized_rows = [list(r) if not isinstance(r, list) else r for r in rows]
    styles          = getSampleStyleSheet()
 
    grouped: OrderedDict[str, list] = OrderedDict()
    for row in normalized_rows:
        date_key = str(row[date_column_index]).strip()
        try:
            display_date = datetime.strptime(date_key, "%Y-%m-%d").strftime("%d %B %Y")
        except ValueError:
            display_date = date_key
        grouped.setdefault(display_date, []).append(row)
 
    # Handle decorator.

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
        canvas.drawString(18 * mm, H - 20 * mm, "FEED STOCK REPORT")
        meta_x = W - 18 * mm
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica", 7)
        canvas.drawRightString(meta_x, H - 11 * mm, f"Generated: {generated_at}")
        canvas.drawRightString(meta_x, H - 18 * mm, f"Total Rows: {len(normalized_rows)}")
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
        canvas.drawString(18 * mm, 5.5 * mm, f"© {app_now().year} {company_name}  |  Confidential – Internal Use Only")
        canvas.drawRightString(W - 18 * mm, 5.5 * mm, "Feed Management System")
        canvas.restoreState()
 
    header_cell_style  = ParagraphStyle("FSHeaderCell",    parent=styles["Normal"], fontSize=8, textColor=WHITE,     fontName="Helvetica-Bold", leading=11)
    data_cell_style    = ParagraphStyle("FSDataCell",      parent=styles["Normal"], fontSize=8, textColor=GREY_DARK, leading=11)
    summary_label_style= ParagraphStyle("FSSummaryLabel",  parent=styles["Normal"], fontSize=8, textColor=NAVY,      fontName="Helvetica-Bold")
    summary_value_style= ParagraphStyle("FSSummaryValue",  parent=styles["Normal"], fontSize=8, textColor=GREY_MID)
    date_heading_style = ParagraphStyle("FSDateHeading",   parent=styles["Normal"], fontSize=9, textColor=NAVY,      fontName="Helvetica-Bold", leading=13)
    date_sub_style     = ParagraphStyle("FSDateSub",       parent=styles["Normal"], fontSize=7.5, textColor=GREY_MID, leading=11)
 
    summary_data = [[
        Paragraph("FEED STOCK SUMMARY", summary_label_style),
        Paragraph(f"Total Rows: <b>{len(normalized_rows)}</b>", summary_value_style),
        Paragraph(f"Days: <b>{len(grouped)}</b>", summary_value_style),
        Paragraph(f"Generated: <b>{generated_at}</b>", summary_value_style),
    ]]
    summary_tbl = Table(summary_data, colWidths=[AVAIL_W * w for w in (0.28, 0.18, 0.18, 0.36)])
    summary_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), GOLD_LIGHT),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10), ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),  ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW",     (0, 0), (-1, -1), 1.5, GOLD),
        ("BOX",           (0, 0), (-1, -1), 0.6, RULE),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
 
    # Build day table.

    def build_day_table(day_rows):
        """Build day table."""
        col_w = AVAIL_W / max(len(headers), 1)
        td = [[Paragraph(str(h), header_cell_style) for h in headers]]
        for row in day_rows:
            td.append([Paragraph(str(cell), data_cell_style) for cell in row])
        tbl = Table(td, colWidths=[col_w] * len(headers), repeatRows=1)
        tbl.setStyle(TableStyle([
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
        ]))
        return tbl
 
    # Build date banner.

    def build_date_banner(display_date, row_count):
        """Build date banner."""
        bd = [[
            Paragraph(display_date, date_heading_style),
            Paragraph(f"{row_count} entr{'y' if row_count == 1 else 'ies'}", date_sub_style),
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
 
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=MARGIN_H, rightMargin=MARGIN_H, topMargin=MARGIN_TOP, bottomMargin=MARGIN_BOT)
 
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

# Export overall stock report as PDF bytes.
def export_overall_stock_report_pdf(
    sections: list[dict],
    company_name: str = "GURDEV FEEDS INDIA PVT LTD.",
) -> bytes:
 
    # ── Palette ───────────────────────────────────────────────────────────────
    """Export overall stock report pdf."""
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
    ZERO_FG     = HexColor("#991B1B")   # red text for zero/empty stock
    ZERO_BG     = HexColor("#FEF2F2")
    LOW_FG      = HexColor("#92400E")   # amber for low stock
    LOW_BG      = HexColor("#FFFBEB")
 
    # ── Constants ─────────────────────────────────────────────────────────────
    PAGE_W, PAGE_H = A4
    MARGIN_H   = 18 * mm
    MARGIN_TOP = 36 * mm
    MARGIN_BOT = 20 * mm
    AVAIL_W    = PAGE_W - 2 * MARGIN_H
 
    generated_at = app_now().strftime("%d %B %Y, %H:%M")
    styles       = getSampleStyleSheet()
 
    # ── Normalise all sections up-front (needed for summary stats + decorator) ─
    normalised_sections = []
    for sec in (sections or []):
        title   = sec.get("title") or "Section"
        headers = list(sec.get("headers") or [])
        raw     = sec.get("rows") or []
        rows    = [list(r) if not isinstance(r, list) else r for r in raw]
        if not rows:
            rows    = [["No data available"]]
            headers = headers or ["Data"]
        normalised_sections.append({"title": title, "headers": headers, "rows": rows})
 
    # ── Aggregate counts across all sections for the summary strip ────────────
    all_stock_values = []
    total_item_count = 0
    for sec in normalised_sections:
        for row in sec["rows"]:
            total_item_count += 1
            try:
                all_stock_values.append(float(row[-1]))
            except (IndexError, ValueError, TypeError):
                all_stock_values.append(0.0)
 
    total_stock = sum(all_stock_values)
    zero_count  = sum(1 for v in all_stock_values if v == 0)
    low_count   = sum(1 for v in all_stock_values if 0 < v < 500)
 
    # ── Page decorator ────────────────────────────────────────────────────────

    def decorator(canvas, doc):
        """Decorator."""
        canvas.saveState()
        W, H = A4
 
        # Header bar
        canvas.setFillColor(NAVY)
        canvas.rect(0, H - 28 * mm, W, 28 * mm, fill=True, stroke=False)
        canvas.setFillColor(GOLD)
        canvas.rect(0, H - 29.5 * mm, W, 1.5 * mm, fill=True, stroke=False)
 
        # Company name
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica-Bold", 13)
        canvas.drawString(18 * mm, H - 12 * mm, company_name.upper())
 
        # Report subtitle
        canvas.setFillColor(GOLD_LIGHT)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(18 * mm, H - 20 * mm, "OVERALL STOCK REPORT")
 
        # Meta info (right-aligned)
        meta_x = W - 18 * mm
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica", 7)
        canvas.drawRightString(meta_x, H - 11 * mm, f"Generated: {generated_at}")
        canvas.drawRightString(meta_x, H - 18 * mm,
            f"Sections: {len(normalised_sections)}  |  Total Items: {total_item_count}")
 
        # Page number badge
        canvas.setFillColor(NAVY_LIGHT)
        canvas.roundRect(W - 36 * mm, H - 27 * mm, 16 * mm, 6 * mm, 1.5 * mm, fill=True, stroke=False)
        canvas.setFillColor(WHITE)
        canvas.setFont("Helvetica-Bold", 7)
        canvas.drawCentredString(W - 28 * mm, H - 24.2 * mm, f"Page {doc.page}")
 
        # Footer bar
        canvas.setFillColor(GREY_LIGHT)
        canvas.rect(0, 0, W, 14 * mm, fill=True, stroke=False)
        canvas.setFillColor(RULE)
        canvas.rect(0, 14 * mm, W, 0.4 * mm, fill=True, stroke=False)
        canvas.setFillColor(GREY_MID)
        canvas.setFont("Helvetica", 7)
        canvas.drawString(18 * mm, 5.5 * mm,
            f"© {app_now().year} {company_name}  |  Confidential – Internal Use Only")
        canvas.drawRightString(W - 18 * mm, 5.5 * mm, "Stock Management System")
 
        canvas.restoreState()
 
    # ── Paragraph styles ──────────────────────────────────────────────────────
    header_style = ParagraphStyle(
        "OvrHeader", parent=styles["Normal"],
        fontSize=8, textColor=WHITE, fontName="Helvetica-Bold", leading=11,
    )
    cell_style = ParagraphStyle(
        "OvrCell", parent=styles["Normal"],
        fontSize=8, textColor=GREY_DARK, leading=11,
    )
    zero_style = ParagraphStyle(
        "OvrZero", parent=styles["Normal"],
        fontSize=8, textColor=ZERO_FG, fontName="Helvetica-Bold", leading=11,
    )
    low_style = ParagraphStyle(
        "OvrLow", parent=styles["Normal"],
        fontSize=8, textColor=LOW_FG, fontName="Helvetica-Bold", leading=11,
    )
    summary_label_style = ParagraphStyle(
        "OvrSummaryLabel", parent=styles["Normal"],
        fontSize=8, textColor=NAVY, fontName="Helvetica-Bold",
    )
    summary_value_style = ParagraphStyle(
        "OvrSummaryValue", parent=styles["Normal"],
        fontSize=8, textColor=GREY_MID,
    )
    section_title_style = ParagraphStyle(
        "OvrSectionTitle", parent=styles["Normal"],
        fontSize=9, textColor=NAVY, fontName="Helvetica-Bold", spaceAfter=4,
    )
 
    # ── Summary strip (combined totals across all sections) ───────────────────
    summary_data = [[
        Paragraph("STOCK OVERVIEW", summary_label_style),
        Paragraph(f"Sections: <b>{len(normalised_sections)}</b>", summary_value_style),
        Paragraph(f"Total Stock: <b>{total_stock:,.1f} kg</b>", summary_value_style),
        Paragraph(f"Zero Stock: <b>{zero_count}</b>", summary_value_style),
        Paragraph(f"Low Stock (&lt;500kg): <b>{low_count}</b>", summary_value_style),
    ]]
    summary_tbl = Table(
        summary_data,
        colWidths=[AVAIL_W * w for w in (0.22, 0.18, 0.24, 0.18, 0.18)],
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
 
    # ── Helper: build one section's styled table ───────────────────────────────

    def build_section_table(headers, rows):
        """Build section table."""
        num_cols   = len(headers)
        col_widths = [AVAIL_W / num_cols] * num_cols  # distribute evenly
 
        # Stock col is assumed to be the last column
        table_data = [[Paragraph(str(h), header_style) for h in headers]]
        row_cmds   = []
 
        for i, row in enumerate(rows, start=1):
            padded = (list(row) + ["—"] * num_cols)[:num_cols]
 
            try:
                stock_val = float(row[-1])
            except (IndexError, ValueError, TypeError):
                stock_val = 0.0
 
            if stock_val == 0:
                styled = [Paragraph(str(v), zero_style) for v in padded]
                row_cmds.append(("BACKGROUND", (0, i), (-1, i), ZERO_BG))
            elif stock_val < 500:
                styled = [Paragraph(str(v), low_style) for v in padded]
                row_cmds.append(("BACKGROUND", (0, i), (-1, i), LOW_BG))
            else:
                styled = [Paragraph(str(v), cell_style) for v in padded]
                bg = WHITE if i % 2 == 1 else ROW_ALT
                row_cmds.append(("BACKGROUND", (0, i), (-1, i), bg))
 
            table_data.append(styled)
 
        tbl = Table(table_data, colWidths=col_widths, repeatRows=1)
 
        divider_cmds = [
            ("LINEAFTER", (c, 0), (c, -1), 0.4, RULE)
            for c in range(num_cols - 1)
        ]
 
        tbl.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0),  NAVY),
            ("TOPPADDING",    (0, 0), (-1, 0),  9),
            ("BOTTOMPADDING", (0, 0), (-1, 0),  9),
            ("TOPPADDING",    (0, 1), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
            ("LEFTPADDING",   (0, 0), (-1, -1), 10),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN",         (num_cols - 1, 0), (num_cols - 1, -1), "RIGHT"),
            ("LINEBELOW",     (0, 0), (-1, 0),  1.5, GOLD),
            ("LINEBELOW",     (0, 1), (-1, -1), 0.4, RULE),
            ("BOX",           (0, 0), (-1, -1), 0.8, RULE),
        ] + divider_cmds + row_cmds))
 
        return tbl
 
    # ── Legend ────────────────────────────────────────────────────────────────
    legend_data = [[
        Paragraph("■", ParagraphStyle("olz",  parent=styles["Normal"], fontSize=8,   textColor=ZERO_FG)),
        Paragraph("Zero Stock",             ParagraphStyle("olzt", parent=styles["Normal"], fontSize=7.5, textColor=ZERO_FG)),
        Paragraph("■", ParagraphStyle("oll",  parent=styles["Normal"], fontSize=8,   textColor=LOW_FG)),
        Paragraph("Low Stock (&lt;500 kg)", ParagraphStyle("ollt", parent=styles["Normal"], fontSize=7.5, textColor=LOW_FG)),
    ]]
    legend = Table(legend_data, colWidths=[5 * mm, 30 * mm, 5 * mm, 40 * mm])
    legend.setStyle(TableStyle([
        ("LEFTPADDING",   (0, 0), (-1, -1), 2),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 4),
        ("TOPPADDING",    (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
 
    # ── Assemble story ────────────────────────────────────────────────────────
    story = [
        summary_tbl,
        Spacer(1, 6 * mm),
    ]
 
    for sec in normalised_sections:
        story.append(Paragraph(sec["title"], section_title_style))
        story.append(HRFlowable(width="100%", thickness=0.6, color=RULE, spaceAfter=4))
        story.append(build_section_table(sec["headers"], sec["rows"]))
        story.append(Spacer(1, 6 * mm))
 
    # Replace the last spacer with a tighter gap before the legend
    if story and isinstance(story[-1], Spacer):
        story[-1] = Spacer(1, 3 * mm)
 
    story.append(legend)
 
    # ── Build PDF ─────────────────────────────────────────────────────────────
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=MARGIN_H, rightMargin=MARGIN_H,
        topMargin=MARGIN_TOP, bottomMargin=MARGIN_BOT,
    )
    doc.build(story, onFirstPage=decorator, onLaterPages=decorator)
    buffer.seek(0)
    return buffer.read()

