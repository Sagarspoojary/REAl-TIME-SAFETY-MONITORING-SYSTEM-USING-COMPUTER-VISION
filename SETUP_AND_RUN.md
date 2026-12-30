# SentinelAI: 3-Tier Full-Stack Setup & Run Guide

SentinelAI is structured into three decoupled layers:

- **`frontend/`** — React + Vite + Tailwind CSS SPA (Firebase JS SDK, port `5173`)
- **`backend/`** — FastAPI REST & MJPEG streaming server + YOLO/MoViNet AI engine (port `8000`)
- **`database/`** — SQLite schema (`schema.sql`), repository helpers (`db.py`), and seed CLI (`seed.py`)

---

## 1. Prerequisites & Environment Variables

Navigate to the project root:
```bash
cd /Users/sagars/Documents/sentinel-ai
```

### 1.1 Backend `.env` (project root)
Ensure `.env` exists (copy from `.env.example` if needed) with:
- `SECRET_KEY`
- `DATABASE_URL=sentinel.db` *(automatically stored at `database/sentinel.db`)*
- `FIREBASE_CREDENTIALS_PATH=firebase-service-account.json`
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `ALERT_RECIPIENT`

Place `firebase-service-account.json` in the project root.

### 1.2 Frontend `frontend/.env`
Copy `frontend/.env.example` to `frontend/.env` and fill in your Firebase Web App config:
```ini
VITE_FIREBASE_API_KEY=your-firebase-web-api-key
VITE_FIREBASE_AUTH_DOMAIN=your-project-id.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=your-project-id
VITE_API_BASE_URL=
```
Leave `VITE_API_BASE_URL` blank during development so Vite's proxy forwards `/api`, `/static`, and `/video_feed` to `http://127.0.0.1:8000` with seamless session cookies.

---

## 2. Install Dependencies

### Backend
```bash
pip install -r backend/requirements.txt
```

### Frontend
```bash
cd frontend
npm install
cd ..
```

---

## 3. Initialize the Database

```bash
python3.14 -m database.seed
```
Creates/verifies `database/sentinel.db`, applies `database/schema.sql`, and seeds `admin@sentinel.ai` if missing.

---

## 4. Run in Development (Two Terminals)

### Terminal 1 — Backend API (`http://localhost:8000`)
```bash
cd /Users/sagars/Documents/sentinel-ai
python3.14 -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
*(Use `python3` instead of `python3.14` if you installed packages into a virtual environment or your default Python.)*
- API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/api/health

### Terminal 2 — Frontend UI (`http://localhost:5173`)
```bash
cd /Users/sagars/Documents/sentinel-ai/frontend
npm run dev
```
- App URL: http://localhost:5173

---

## 5. Optional: Single-Server Production Build

Build the React frontend into `frontend/dist/`. When `frontend/dist/` exists, FastAPI automatically serves it on port `8000`:
```bash
cd /Users/sagars/Documents/sentinel-ai/frontend
npm run build
cd ..
python3 -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

---

## 6. Optional: MoViNet Fine-Tuning

Place clips in `backend/dataset/train/{Violence,NonViolence}` and `backend/dataset/val/{Violence,NonViolence}`, then run:
```bash
python3 backend/ml/train_movinet.py --epochs 10 --batch-size 4 --lr 3e-4
```
The best checkpoint saves to `backend/models/movinet_violence_model/` and is loaded automatically on startup.
