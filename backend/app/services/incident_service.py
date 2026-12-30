"""
SentinelAI - Incident Recording & Alert Orchestration Service
Enforces alert cooldown, saves evidence snapshots, logs to SQLite,
and dispatches SMTP email alerts asynchronously on a daemon thread.
"""

import logging
import threading
import time
from datetime import datetime
from typing import Optional

import cv2
import numpy as np

from database import insert_incident
from ..alerts import send_violence_alert
from ..config import ALERT_COOLDOWN_SECONDS, SNAPSHOTS_DIR
from .geocoding import get_current_gps

logger = logging.getLogger("sentinel.incidents")

_alert_lock = threading.Lock()
_last_alert_time: float = 0.0


def trigger_incident_alert(
    source: str,
    confidence: float,
    weapon: Optional[str],
    annotated_frame: np.ndarray,
) -> bool:
    """
    Save snapshot, persist incident in SQLite, and dispatch SMTP alert asynchronously.
    Returns True if triggered, False if skipped due to cooldown.
    """
    global _last_alert_time

    now = time.time()
    with _alert_lock:
        if now - _last_alert_time < ALERT_COOLDOWN_SECONDS:
            return False
        _last_alert_time = now

    timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    snapshot_filename = f"alert_{int(now)}.jpg"
    snapshot_fs_path = SNAPSHOTS_DIR / snapshot_filename
    snapshot_db_path = f"static/snapshots/{snapshot_filename}"

    try:
        cv2.imwrite(str(snapshot_fs_path), annotated_frame)
    except Exception as exc:
        logger.error("[Alerts] Failed to save snapshot '%s': %s", snapshot_fs_path, exc)

    gps = get_current_gps()
    lat, lon, address = gps.get("lat"), gps.get("lon"), gps.get("address")

    try:
        insert_incident(
            timestamp=timestamp_str,
            source=source,
            confidence=float(confidence),
            weapon=weapon,
            latitude=lat,
            longitude=lon,
            address=address,
            snapshot_path=snapshot_db_path,
        )
        logger.info("[Database] Incident logged: %s (%.1f%%)", source, confidence * 100)
    except Exception as exc:
        logger.error("[Database] Failed to insert incident: %s", exc)

    threading.Thread(
        target=send_violence_alert,
        kwargs={
            "timestamp": timestamp_str,
            "source": source,
            "confidence": confidence,
            "weapon": weapon,
            "lat": lat,
            "lon": lon,
            "address": address,
            "snapshot_path": str(snapshot_fs_path),
        },
        daemon=True,
    ).start()

    return True
