from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import ALL_BLUEPRINTS
from .middleware import ApiLoggingMiddleware
from .services.plc.monitoring import ensure_plc_raw_monitoring_view


# Create app.

def create_app() -> FastAPI:
    """Create app."""
    app = FastAPI(title="Poultry ERP API")
    app.router.redirect_slashes = False
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(ApiLoggingMiddleware)

    @app.on_event("startup")
    def _ensure_plc_monitoring_view() -> None:
        """Ensure plc monitoring view."""
        ensure_plc_raw_monitoring_view()

    for blueprint in ALL_BLUEPRINTS:
        app.include_router(blueprint.router)

    return app

