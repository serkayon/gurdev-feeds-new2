"""Production API blueprint registration."""

from ...blueprint_compat import Blueprint

production_bp = Blueprint("production", __name__, url_prefix="/api/production")
