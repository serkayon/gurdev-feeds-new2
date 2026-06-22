# Backend App Structure Guide

Use this map to quickly find where to make changes.

## API Layer
- `api/routes/` - all endpoint handlers grouped by domain (`auth`, `config`, `dispatch`, `plc`, `production`, `raw_material`, `stock`)
- `api/common.py` - shared request/response helpers and validation utilities
- `api/blueprint_compat.py` - blueprint compatibility helpers used by route modules

## Service Layer
- `services/` - business logic that route handlers call
- `services/plc/` - PLC-specific sync/state/monitoring modules
- `services/material_row_helpers.py` - shared row mapping helpers for recipe/dispatch/production style tables

## Data Models
- `models/` - SQLAlchemy models used by app routes and services
- `schemas/` - request/response schema definitions
- `db.py` - database session and engine wiring

## Cross-Cutting Utilities
- `middleware/api_logging.py` - request/response logging middleware
- `utils/export/` - split export utilities (csv/pdf/excel) by domain
- `utils/timezone.py` - centralized timezone/date helpers

## App Bootstrap
- `factory.py` - `FastAPI` app creation and middleware/router setup
- `main.py` - application entrypoint
