# Local Startup Guide

Run each service in its own terminal. Env files live in each folder (`backend/app/.env`, `backend/database/.env`, etc.) — not the root `.env` (that one is for Docker only).

## Prerequisites

- Python 3.10+
- Node.js + npm
- PostgreSQL running locally
- Env files configured in each service folder (copy from `.env.example` if needed)

## Login (demo)

| Field    | Value              |
|----------|--------------------|
| Email    | `client@gmail.com` |
| Password | `open@123`         |

---

## 1) Database schema (run once, or after schema changes)

```powershell
cd backend\database
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python schema.py
```

---

## 2) Backend API — port 8000

```powershell
cd backend\app
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

- API: http://localhost:8000
- Docs: http://localhost:8000/docs

---

## 3) N720 MQTT listener — port 8001

```powershell
cd backend\n720
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn mqtt_listener:app --host 0.0.0.0 --port 8001
```

cd backend\n720 && venv\Scripts\activate && uvicorn mqtt_listener:app --host 0.0.0.0 --port 8001

- Health: http://localhost:8001/health

---

## 4) Frontend dashboard — port 5173

```powershell
cd frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

- Dashboard: http://localhost:5173

---

## 5) Demo HMI — port 5174

```powershell
cd demo-hmi
npm install
npm run dev -- --host 0.0.0.0 --port 5174
```

- HMI: http://localhost:5174

---

## Quick reference

| Service        | Folder              | Port | URL                      |
|----------------|---------------------|------|--------------------------|
| Database init  | `backend/database`  | —    | `python schema.py`       |
| Backend API    | `backend/app`       | 8000 | http://localhost:8000    |
| N720 listener  | `backend/n720`      | 8001 | http://localhost:8001    |
| Frontend       | `frontend`          | 5173 | http://localhost:5173    |
| Demo HMI       | `demo-hmi`          | 5174 | http://localhost:5174    |

## Start order

1. PostgreSQL
2. `python schema.py` (first time / after DB changes)
3. Backend API (`8000`)
4. N720 listener (`8001`) — if using PLC/MQTT
5. Frontend (`5173`)
6. Demo HMI (`5174`) — optional, for MQTT test publishing
