"""
SentinelAI - FastAPI Application Entrypoint (Backend Tier)
Run from the project root:
    python3 -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from database import DB_PATH, init_db
from .auth import is_firebase_ready
from .config import (
    CORS_ORIGINS,
    FRONTEND_DIST_DIR,
    SECRET_KEY,
    SESSION_MAX_AGE_SECONDS,
    STATIC_DIR,
)
from .detector import get_detector
from .routes import auth, gps, incidents, stream

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("sentinel.api")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema and warm up the AI inference engine on startup."""
    init_db()
    logger.info("SQLite database ready at %s", DB_PATH)
    yield


app = FastAPI(
    title="SentinelAI API",
    description="Backend REST & MJPEG Streaming API for Real-Time Violence Detection",
    version="3.0.0",
    lifespan=lifespan,
)

# Cross-Origin Resource Sharing for decoupled React/Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Signed cookie-based sessions
app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    max_age=SESSION_MAX_AGE_SECONDS,
    same_site="lax",
)

# Static evidence snapshots
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Register API routers
app.include_router(auth.router)
app.include_router(gps.router)
app.include_router(incidents.router)
app.include_router(stream.router)


@app.get("/api/health", tags=["system"])
async def health_check():
    """Health endpoint for frontend & deployment probes."""
    return JSONResponse(
        content={
            "status": "ok",
            "firebase_ready": is_firebase_ready(),
            "database_path": DB_PATH,
        }
    )


# Optional: serve production React build when `frontend/dist` exists
if FRONTEND_DIST_DIR.exists():
    assets_dir = FRONTEND_DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str):
        candidate = FRONTEND_DIST_DIR / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST_DIR / "index.html"))
else:
    @app.get("/", include_in_schema=False)
    async def root_info():
        return JSONResponse(
            content={
                "service": "SentinelAI Backend API",
                "status": "running",
                "docs": "/docs",
                "health": "/api/health",
                "frontend_dev_url": "http://localhost:5173",
            }
        )


def warm_up_detector() -> None:
    """Explicit helper if an operator wants eager model loading."""
    get_detector()
