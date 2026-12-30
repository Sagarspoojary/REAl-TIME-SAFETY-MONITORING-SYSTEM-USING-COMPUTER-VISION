# SentinelAI — Real-Time Safety Monitoring System

Full-stack 3-tier application for real-time violence and weapon detection using computer vision (**YOLO** + **MoViNet-Stream**), **Firebase Authentication**, live **GPS telemetry**, **SQLite** incident auditing, **PDF** report export, and automated **SMTP** alerting.

## Architecture

```text
sentinel-ai/
├── frontend/          # React + Vite + Tailwind CSS SPA (port 5173)
│   ├── src/
│   │   ├── api/       # Centralized API client
│   │   ├── components/# Navbar, WebcamMonitor, VideoForensics, IncidentTable, SnapshotModal
│   │   ├── pages/     # IntroPage, LoginPage, DashboardPage
│   │   └── firebase.js
│   └── vite.config.js # Dev proxy to FastAPI backend
│
├── backend/           # FastAPI REST & MJPEG Streaming API + AI Engine (port 8000)
│   ├── app/
│   │   ├── main.py    # FastAPI app, CORS, sessions, static & optional SPA serving
│   │   ├── config.py  # Centralized environment & path config
│   │   ├── auth.py    # Firebase Admin SDK verifier
│   │   ├── alerts.py  # SMTP email alert dispatcher
│   │   ├── detector.py# Dual-model YOLO + MoViNet inference engine
│   │   ├── routes/    # auth, gps, incidents, stream
│   │   └── services/  # geocoding, incident_service, pdf_report
│   ├── ml/            # train_movinet.py fine-tuning script
│   ├── models/        # YOLO weights (*.pt) & optional fine-tuned MoViNet dir
│   ├── static/snapshots/
│   ├── uploads/
│   ├── dataset/
│   └── requirements.txt
│
└── database/          # Dedicated SQLite Database Layer
    ├── schema.sql     # Canonical schema (users, incidents)
    ├── db.py          # Connection & CRUD repository helpers
    ├── seed.py        # Idempotent DB init & admin seed CLI
    └── sentinel.db    # Local database file (gitignored)
```

## Quick Start

See [SETUP_AND_RUN.md](SETUP_AND_RUN.md) for full setup instructions.

### 1. Initialize Database
```bash
python3 -m database.seed
```

### 2. Start Backend (Terminal 1)
```bash
python3 -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 3. Start Frontend (Terminal 2)
```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** (API docs available at **http://localhost:8000/docs**).
