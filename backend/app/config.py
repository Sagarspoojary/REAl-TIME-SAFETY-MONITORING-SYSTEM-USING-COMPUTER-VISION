"""
SentinelAI - Centralized Backend Configuration
Resolves project paths, environment variables, CORS origins, and model locations.
"""

import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent

# Load root .env (falls back to backend/.env if present)
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BACKEND_DIR / ".env")


def _resolve_existing_or_default(env_value: str, fallback: Path) -> Path:
    if not env_value:
        return fallback
    p = Path(env_value)
    if p.is_absolute():
        return p
    if (PROJECT_ROOT / p).exists():
        return PROJECT_ROOT / p
    if (BACKEND_DIR / p).exists():
        return BACKEND_DIR / p
    return fallback


# Security & Session
SECRET_KEY: str = os.getenv("SECRET_KEY", "sentinel-default-secret-key-32-chars-long")
SESSION_MAX_AGE_SECONDS: int = 86400 * 7

# CORS
DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]
_cors_env = os.getenv("CORS_ORIGINS", "")
CORS_ORIGINS: List[str] = (
    [o.strip() for o in _cors_env.split(",") if o.strip()]
    if _cors_env.strip()
    else DEFAULT_CORS_ORIGINS
)

# Storage Directories
STATIC_DIR: Path = BACKEND_DIR / "static"
SNAPSHOTS_DIR: Path = STATIC_DIR / "snapshots"
UPLOADS_DIR: Path = BACKEND_DIR / "uploads"
MODELS_DIR: Path = BACKEND_DIR / "models"
DATASET_DIR: Path = BACKEND_DIR / "dataset"
FRONTEND_DIST_DIR: Path = PROJECT_ROOT / "frontend" / "dist"

for _d in (STATIC_DIR, SNAPSHOTS_DIR, UPLOADS_DIR, MODELS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# Firebase Credentials
FIREBASE_CREDENTIALS_PATH: Path = _resolve_existing_or_default(
    os.getenv("FIREBASE_CREDENTIALS_PATH", "firebase-service-account.json"),
    PROJECT_ROOT / "firebase-service-account.json",
)

# SMTP Alert Settings
SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER: str = os.getenv("SMTP_USER", "")
SMTP_PASS: str = os.getenv("SMTP_PASS", "")
ALERT_RECIPIENT: str = os.getenv("ALERT_RECIPIENT", "")

# Alert Cooldown & Detection Settings
ALERT_COOLDOWN_SECONDS: float = float(os.getenv("ALERT_COOLDOWN_SECONDS", "30"))
VIOLENCE_THRESHOLD: float = float(os.getenv("VIOLENCE_THRESHOLD", "0.75"))
YOLO_PRIMARY_WEIGHTS: Path = MODELS_DIR / "yolov12m.pt"
YOLO_FALLBACK_WEIGHTS: Path = MODELS_DIR / "yolov8m.pt"
MOVINET_FINETUNED_DIR: Path = MODELS_DIR / "movinet_violence_model"
MOVINET_HUB_ID: str = os.getenv("MOVINET_HUB_ID", "kfkas/movinet-a0-stream-pytorch")

# Geocoding
NOMINATIM_URL: str = "https://nominatim.openstreetmap.org/reverse"
NOMINATIM_USER_AGENT: str = "SentinelAI-Surveillance/2.0 (security@sentinel.ai)"
