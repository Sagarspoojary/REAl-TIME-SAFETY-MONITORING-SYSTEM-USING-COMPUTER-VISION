"""
SentinelAI - GPS Telemetry & Reverse Geocoding Service
"""

import logging
import threading
from typing import Any, Dict

import httpx

from ..config import NOMINATIM_URL, NOMINATIM_USER_AGENT

logger = logging.getLogger("sentinel.gps")

_gps_lock = threading.Lock()
_current_gps: Dict[str, Any] = {
    "lat": None,
    "lon": None,
    "address": "Awaiting browser GPS...",
}


def reverse_geocode(lat: float, lon: float) -> str:
    """Resolve latitude/longitude into a street address via OpenStreetMap Nominatim."""
    params = {"format": "json", "lat": lat, "lon": lon}
    headers = {"User-Agent": NOMINATIM_USER_AGENT}
    try:
        with httpx.Client(timeout=4.0) as client:
            resp = client.get(NOMINATIM_URL, params=params, headers=headers)
            if resp.status_code == 200:
                display_name = resp.json().get("display_name")
                if display_name:
                    return display_name
    except Exception as exc:
        logger.warning("[GPS] Reverse-geocoding failed: %s", exc)
    return f"{lat:.5f}, {lon:.5f}"


def get_current_gps() -> Dict[str, Any]:
    with _gps_lock:
        return dict(_current_gps)


def update_current_gps(lat: float, lon: float) -> Dict[str, Any]:
    address = reverse_geocode(lat, lon)
    with _gps_lock:
        _current_gps["lat"] = lat
        _current_gps["lon"] = lon
        _current_gps["address"] = address
        snapshot = dict(_current_gps)
    logger.info("[GPS] Updated: %.5f, %.5f -> %s", lat, lon, address)
    return snapshot
