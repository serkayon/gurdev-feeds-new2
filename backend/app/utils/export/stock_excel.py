"""Stock report Excel exports (RM, feed, overall)."""

import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from .excel_common import (
    _excel_apply_table_style,
    _excel_autofit_columns,
    _excel_fill,
    _generated_at_text,
    _normalize_rows,
)

# Export rm stock report as Excel bytes.
def export_rm_stock_report_excel(headers: list, rows: list) -> bytes:
    """Export rm stock report excel."""
    wb = Workbook()
    ws = wb.active
    ws.title = "RM Stock"

    normalized_rows = _normalize_rows(rows)
    col_count = max(len(headers), 1)
    table_headers = headers or [f"Column {i + 1}" for i in range(col_count)]

    ws.append(["RM Stock Report"])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col_count)
    ws["A1"].font = Font(bold=True, color="FFFFFF", size=13)
    ws["A1"].alignment = Alignment(horizontal="center")
    ws["A1"].fill = _excel_fill("115E59")

    ws.append([f"Generated: {_generated_at_text()} | Rows: {len(normalized_rows)}"])
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col_count)
    ws["A2"].font = Font(italic=True, color="134E4A", size=10)
    ws["A2"].alignment = Alignment(horizontal="center")
    ws["A2"].fill = _excel_fill("E6F8F6")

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
        alt_row_fill=_excel_fill("F2FCFA"),
        border_color="8CBDB7",
    )
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:{ws.cell(row=header_row, column=col_count).coordinate[:-len(str(header_row))]}{last_data_row}"
    _excel_autofit_columns(ws)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()

# Export rm individual stock report as Excel bytes.
def export_rm_individual_stock_report_excel(headers: list, rows: list) -> bytes:
    """Export rm individual stock report excel."""
    wb = Workbook()
    ws = wb.active
    ws.title = "RM Individual"

    normalized_rows = _normalize_rows(rows)
    col_count = max(len(headers), 1)
    table_headers = headers or [f"Column {i + 1}" for i in range(col_count)]

    ws.append(["Individual Raw Material Stock"])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col_count)
    ws["A1"].font = Font(bold=True, color="FFFFFF", size=13)
    ws["A1"].alignment = Alignment(horizontal="center")
    ws["A1"].fill = _excel_fill("1F2937")

    ws.append([f"Generated: {_generated_at_text()} | Items: {len(normalized_rows)}"])
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col_count)
    ws["A2"].font = Font(italic=True, color="334155", size=10)
    ws["A2"].alignment = Alignment(horizontal="center")
    ws["A2"].fill = _excel_fill("EEF2F7")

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
        header_fill=_excel_fill("334155"),
        alt_row_fill=_excel_fill("F8FAFC"),
        border_color="B6BDC8",
    )
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:{ws.cell(row=header_row, column=col_count).coordinate[:-len(str(header_row))]}{last_data_row}"
    _excel_autofit_columns(ws)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()

# Export feed individual stock report as Excel bytes.
def export_feed_individual_stock_report_excel(headers: list, rows: list) -> bytes:
    """Export feed individual stock report excel."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Feed Individual"

    normalized_rows = _normalize_rows(rows)
    col_count = max(len(headers), 1)
    table_headers = headers or ["Feed Type", "Bag Size Mix", "Available Stock (kg)"]

    ws.append(["Individual Feed Available Stock"])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col_count)
    ws["A1"].font = Font(bold=True, color="FFFFFF", size=13)
    ws["A1"].alignment = Alignment(horizontal="center")
    ws["A1"].fill = _excel_fill("1E3A8A")

    ws.append([f"Generated: {_generated_at_text()} | Items: {len(normalized_rows)}"])
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col_count)
    ws["A2"].font = Font(italic=True, color="1E3A8A", size=10)
    ws["A2"].alignment = Alignment(horizontal="center")
    ws["A2"].fill = _excel_fill("EAF0FF")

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
        header_fill=_excel_fill("1E3A8A"),
        alt_row_fill=_excel_fill("F5F8FF"),
        border_color="A6B6DF",
    )
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:{ws.cell(row=header_row, column=col_count).coordinate[:-len(str(header_row))]}{last_data_row}"
    _excel_autofit_columns(ws)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()

# Export feed stock report as Excel bytes.
def export_feed_stock_report_excel(headers: list, rows: list) -> bytes:
    """Export feed stock report excel."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Feed Stock"

    normalized_rows = _normalize_rows(rows)
    col_count = max(len(headers), 1)
    table_headers = headers or [f"Column {i + 1}" for i in range(col_count)]

    ws.append(["Feed Stock Report"])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col_count)
    ws["A1"].font = Font(bold=True, color="FFFFFF", size=13)
    ws["A1"].alignment = Alignment(horizontal="center")
    ws["A1"].fill = _excel_fill("1E3A8A")

    ws.append([f"Generated: {_generated_at_text()} | Rows: {len(normalized_rows)}"])
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col_count)
    ws["A2"].font = Font(italic=True, color="1E3A8A", size=10)
    ws["A2"].alignment = Alignment(horizontal="center")
    ws["A2"].fill = _excel_fill("E9EFFF")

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
        alt_row_fill=_excel_fill("F2F7FF"),
        border_color="9DB4E6",
    )
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:{ws.cell(row=header_row, column=col_count).coordinate[:-len(str(header_row))]}{last_data_row}"
    _excel_autofit_columns(ws)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()

# Export overall stock report as Excel bytes.
def export_overall_stock_report_excel(sections: list[dict]) -> bytes:
    """Export overall stock report excel."""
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

        ws.append(["Overall Stock Report"])
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col_count)
        ws["A1"].font = Font(bold=True, color="FFFFFF", size=13)
        ws["A1"].alignment = Alignment(horizontal="center")
        ws["A1"].fill = _excel_fill("111827")

        ws.append([f"{title} | Generated: {_generated_at_text()}"])
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col_count)
        ws["A2"].font = Font(italic=True, color="0F172A", size=10)
        ws["A2"].alignment = Alignment(horizontal="center")
        ws["A2"].fill = _excel_fill("EAEFF6")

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
            header_fill=_excel_fill("0F172A"),
            alt_row_fill=_excel_fill("F7F9FC"),
            border_color="A7B1C2",
        )
        ws.freeze_panes = "A5"
        ws.auto_filter.ref = f"A4:{ws.cell(row=header_row, column=col_count).coordinate[:-len(str(header_row))]}{last_data_row}"
        _excel_autofit_columns(ws)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()

