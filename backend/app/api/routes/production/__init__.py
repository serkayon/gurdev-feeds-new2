"""Production API routes package."""

from .blueprint import production_bp

from . import batch_routes, download_routes, hmi_routes, report_routes  # noqa: F401

__all__ = ["production_bp"]
