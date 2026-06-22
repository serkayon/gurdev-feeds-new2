"""PDF, Excel, and CSV report exports."""

from .csv import export_table_to_csv
from .dispatch import (
    export_dispatch_entry_report_excel,
    export_dispatch_entry_report_pdf,
    export_dispatch_report_excel,
    export_dispatch_report_pdf,
)
from .production import (
    export_production_report_excel,
    export_production_report_pdf,
)
from .raw_material import (
    export_raw_material_entry_report_excel,
    export_raw_material_entry_report_pdf,
    export_raw_material_report_excel,
    export_raw_material_report_pdf,
)
from .stock_excel import (
    export_feed_individual_stock_report_excel,
    export_feed_stock_report_excel,
    export_overall_stock_report_excel,
    export_rm_individual_stock_report_excel,
    export_rm_stock_report_excel,
)
from .stock_pdf import (
    export_feed_individual_stock_report_pdf,
    export_feed_stock_report_pdf,
    export_overall_stock_report_pdf,
    export_rm_individual_stock_report_pdf,
    export_rm_stock_report_pdf,
)

__all__ = [
    "export_dispatch_report_pdf",
    "export_dispatch_entry_report_pdf",
    "export_dispatch_report_excel",
    "export_dispatch_entry_report_excel",
    "export_raw_material_report_pdf",
    "export_raw_material_entry_report_pdf",
    "export_raw_material_report_excel",
    "export_raw_material_entry_report_excel",
    "export_production_report_pdf",
    "export_production_report_excel",
    "export_batch_consumption_report_pdf",
    "export_batch_report_excel",
    "export_batch_consumption_report_excel",
    "export_batch_report_pdf",
    "export_rm_stock_report_pdf",
    "export_rm_individual_stock_report_pdf",
    "export_feed_individual_stock_report_pdf",
    "export_feed_stock_report_pdf",
    "export_overall_stock_report_pdf",
    "export_rm_stock_report_excel",
    "export_rm_individual_stock_report_excel",
    "export_feed_individual_stock_report_excel",
    "export_feed_stock_report_excel",
    "export_overall_stock_report_excel",
    "export_table_to_csv",
]

_BATCH_EXPORTS = {
    "export_batch_consumption_report_pdf",
    "export_batch_report_excel",
    "export_batch_consumption_report_excel",
    "export_batch_report_pdf",
}


def __getattr__(name: str):
    """Getattr."""
    if name in _BATCH_EXPORTS:
        from . import batch

        return getattr(batch, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
