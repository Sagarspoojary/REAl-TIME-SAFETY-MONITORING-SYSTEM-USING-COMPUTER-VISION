"""
SentinelAI - GPS Telemetry API Routes
"""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ..services.geocoding import get_current_gps, update_current_gps
from .auth import require_user

router = APIRouter(tags=["gps"])


class GPSUpdateRequest(BaseModel):
    lat: float
    lon: float


@router.get("/api/gps")
async def read_gps(request: Request):
    require_user(request)
    return JSONResponse(content=get_current_gps())


@router.post("/api/update-gps")
async def update_gps(payload: GPSUpdateRequest, request: Request):
    require_user(request)
    updated = update_current_gps(payload.lat, payload.lon)
    return JSONResponse(content=updated)
