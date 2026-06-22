"""Legacy entrypoint — use `uvicorn mqtt_listener:app` (do not name this file `app.py`)."""

from mqtt_listener import app

__all__ = ["app"]
