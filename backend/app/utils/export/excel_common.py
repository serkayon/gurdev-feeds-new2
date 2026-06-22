"""Shared Excel helpers for report exports."""

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from ..timezone import app_now_aware

# Normalize export rows to a list of lists.
def _normalize_rows(rows: list) -> list[list]:
    """Normalize rows."""
    normalized: list[list] = []
    for row in rows or []:
        if isinstance(row, (list, tuple)):
            normalized.append(list(row))
        else:
            normalized.append([row])
    return normalized

# Build an openpyxl solid fill from a hex color.
def _excel_fill(hex_color: str) -> PatternFill:
    """Excel fill."""
    color = str(hex_color or "").strip().lstrip("#")
    return PatternFill(fill_type="solid", start_color=color, end_color=color)

# Auto-fit worksheet column widths from cell content.
def _excel_autofit_columns(ws, min_width: int = 10, max_width: int = 48) -> None:
    """Excel autofit columns."""
    for col_idx, column_cells in enumerate(ws.columns, start=1):
        lengths = []
        for cell in column_cells:
            value = "" if cell.value is None else str(cell.value)
            lengths.append(len(value))
        width = max(lengths) + 2 if lengths else min_width
        column_letter = get_column_letter(col_idx)
        ws.column_dimensions[column_letter].width = max(min_width, min(width, max_width))

# Apply header, borders, and zebra striping to a worksheet table.
def _excel_apply_table_style(
    ws,
    *,
    header_row: int,
    first_data_row: int,
    last_data_row: int,
    col_count: int,
    header_fill: PatternFill,
    alt_row_fill: PatternFill,
    header_text_color: str = "FFFFFF",
    border_color: str = "D1D5DB",
) -> None:
    """Excel apply table style."""
    if col_count <= 0:
        return

    thin = Side(border_style="thin", color=border_color)
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for col in range(1, col_count + 1):
        head = ws.cell(row=header_row, column=col)
        head.fill = header_fill
        head.font = Font(bold=True, color=header_text_color)
        head.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        head.border = border

    for row_idx in range(first_data_row, last_data_row + 1):
        for col in range(1, col_count + 1):
            cell = ws.cell(row=row_idx, column=col)
            if (row_idx - first_data_row) % 2 == 1:
                cell.fill = alt_row_fill
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = border

# Format the current app timezone timestamp for report headers.
def _generated_at_text() -> str:
    """Generated at text."""
    return app_now_aware().strftime("%d %b %Y %I:%M %p")

