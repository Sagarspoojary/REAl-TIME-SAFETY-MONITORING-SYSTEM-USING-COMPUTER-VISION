"""
SentinelAI - Incident Audit Registry & PDF Report Routes
"""

import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse, Response

from database import (
    clear_all_incidents,
    delete_incident_by_id,
    get_incident_by_id,
    get_recent_incidents,
)
from ..config import BACKEND_DIR, SNAPSHOTS_DIR
from ..services.pdf_report import build_incident_pdf
from .auth import require_user

logger = logging.getLogger("sentinel.routes.incidents")
router = APIRouter(prefix="/api/incidents", tags=["incidents"])


def _remove_snapshot_file(snapshot_path: str | None) -> None:
    if not snapshot_path:
        return
    p = Path(snapshot_path)
    target = p if p.is_absolute() else BACKEND_DIR / p
    if target.exists() and target.is_file() and target.name != ".gitkeep":
        try:
            target.unlink()
        except Exception as exc:
            logger.warning("Failed to delete snapshot '%s': %s", target, exc)


@router.get("")
async def list_incidents(request: Request, limit: int = Query(15, ge=1, le=100)):
    require_user(request)
    return JSONResponse(content={"incidents": get_recent_incidents(limit=limit)})


@router.delete("")
async def clear_incidents(request: Request):
    """Permanently delete all incident rows and their snapshot JPEGs."""
    require_user(request)
    if SNAPSHOTS_DIR.exists():
        for entry in SNAPSHOTS_DIR.iterdir():
            if entry.is_file() and entry.name != ".gitkeep":
                try:
                    entry.unlink()
                except Exception as exc:
                    logger.warning("Failed to remove snapshot '%s': %s", entry, exc)

    deleted_count = clear_all_incidents()
    logger.info("[Database] Cleared %d incidents and snapshots.", deleted_count)
    return JSONResponse(content={"status": "ok", "deleted_count": deleted_count})


@router.delete("/{incident_id}")
async def delete_incident(incident_id: int, request: Request):
    """Permanently delete a single incident row and its snapshot JPEG."""
    require_user(request)
    incident = get_incident_by_id(incident_id)
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident #{incident_id} not found.",
        )

    _remove_snapshot_file(incident.get("snapshot_path"))
    deleted = delete_incident_by_id(incident_id)
    return JSONResponse(content={"status": "ok", "deleted": deleted})


@router.get("/{incident_id}/report.pdf")
async def download_incident_pdf(incident_id: int, request: Request):
    """Stream a downloadable PDF forensic report for the specified incident."""
    require_user(request)
    incident = get_incident_by_id(incident_id)
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident #{incident_id} not found.",
        )

    pdf_bytes = build_incident_pdf(incident)
    filename = f"SentinelAI_Incident_{incident_id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
