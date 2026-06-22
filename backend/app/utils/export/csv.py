"""CSV table export."""

import io

# Serialize table headers and rows to a CSV string.
def export_table_to_csv(headers: list, rows: list) -> str:
    """Export table to csv."""
    import csv

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(headers)
    writer.writerows(rows)
    return output.getvalue()

