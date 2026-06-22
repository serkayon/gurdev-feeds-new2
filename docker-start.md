# Docker Startup Guide

All services use the root `.env` file. PostgreSQL must be reachable from containers — the root `.env` uses `host.docker.internal` for the database host on Windows/Mac.

## Prerequisites

- Docker Desktop installed and running
- Root `.env` present (merged from folder env files)
- PostgreSQL running on the host

## Ports

| Service         | Port | URL                      |
|-----------------|------|--------------------------|
| Backend API     | 8000 | http://localhost:8000    |
| N720 listener   | 8001 | http://localhost:8001    |
| Frontend        | 5173 | http://localhost:5173    |
| Demo HMI        | 5174 | http://localhost:5174    |
| Database schema | —    | one-shot job             |

---

## Start everything

```bash
# Build all images
docker compose build

# Initialize database tables (run once, or after schema changes)
docker compose run --rm database-schema

# Start all running services
docker compose up -d app n720 frontend demo-hmi
```

Check status:

```bash
docker compose ps
```

Stop all:

```bash
docker compose down
```

View logs:

```bash
docker compose logs -f
docker compose logs -f app
```

---

## Run each service separately

### Database schema (one-shot)

```bash
docker compose build database-schema
docker compose run --rm database-schema
```

### Backend API — port 8000

```bash
docker compose build app
docker compose up -d app
```

Stop:

```bash
docker compose stop app
```

### N720 MQTT listener — port 8001

```bash
docker compose build n720
docker compose up -d n720
```

Stop:

```bash
docker compose stop n720
```

### Frontend — port 5173

```bash
docker compose build frontend
docker compose up -d frontend
```

Stop:

```bash
docker compose stop frontend
```

### Demo HMI — port 5174

```bash
docker compose build demo-hmi
docker compose up -d demo-hmi
```

Stop:

```bash
docker compose stop demo-hmi
```

---

## Rebuild after code changes

Rebuild and restart one service:

```bash
docker compose up -d --build app
docker compose up -d --build n720
docker compose up -d --build frontend
docker compose up -d --build demo-hmi
```

Rebuild everything:

```bash
docker compose build --no-cache
docker compose up -d app n720 frontend demo-hmi
```

---

## Login (demo)

| Field    | Value              |
|----------|--------------------|
| Email    | `client@gmail.com` |
| Password | `open@123`         |
