"""
SentinelAI - Live Webcam MJPEG Stream & Video Upload Forensics Routes
"""

import logging
import os
import uuid
from typing import Any, Dict, Optional

import cv2
import numpy as np
from fastapi import APIRouter, BackgroundTasks, File, HTTPException, Request, UploadFile, status
from fastapi.responses import JSONResponse, StreamingResponse

from ..config import UPLOADS_DIR
from ..detector import get_detector
from ..services.incident_service import trigger_incident_alert
from .auth import require_user

logger = logging.getLogger("sentinel.routes.stream")
router = APIRouter(tags=["streaming"])

ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mkv", ".mov"}
upload_jobs: Dict[str, Dict[str, Any]] = {}


def generate_webcam():
    """Yield MJPEG frames from local webcam (index 0) with live AI annotation."""
    cap = cv2.VideoCapture(0)
    detector = get_detector()
    detector.reset()

    try:
        while True:
            success, frame = cap.read()
            if not success:
                blank = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(
                    blank,
                    "Camera Stream Offline / Unavailable",
                    (50, 240),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 0, 255),
                    2,
                )
                ret, buffer = cv2.imencode(".jpg", blank)
                if ret:
                    yield (
                        b"--frame\r\n"
                        b"Content-Type: image/jpeg\r\n\r\n" + buffer.tobytes() + b"\r\n"
                    )
                break

            annotated, is_violent, confidence, weapon = detector.process_frame(frame)
            if is_violent:
                trigger_incident_alert(
                    source="Live Webcam",
                    confidence=confidence,
                    weapon=weapon,
                    annotated_frame=annotated,
                )

            ret, buffer = cv2.imencode(".jpg", annotated)
            if not ret:
                continue

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + buffer.tobytes() + b"\r\n"
            )
    finally:
        cap.release()
        logger.info("[Webcam] Video capture released.")


@router.get("/api/video-feed")
@router.get("/video_feed", include_in_schema=False)
async def video_feed(request: Request):
    require_user(request)
    return StreamingResponse(
        generate_webcam(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


def analyze_uploaded_video(file_path: str, job_id: str) -> None:
    """Process every frame of an uploaded video clip using the shared detector."""
    logger.info("[Video Analysis] Starting job %s (%s)", job_id, file_path)
    cap = cv2.VideoCapture(file_path)
    if not cap.isOpened():
        upload_jobs[job_id]["status"] = "error"
        upload_jobs[job_id]["error"] = "Failed to open video file for decoding."
        return

    detector = get_detector()
    detector.reset()

    frames_count = 0
    violence_detected = False
    max_confidence = 0.0
    detected_weapon: Optional[str] = None
    peak_frame: Optional[np.ndarray] = None

    try:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            frames_count += 1
            annotated, is_violent, confidence, weapon = detector.process_frame(frame)

            if is_violent:
                violence_detected = True
            if confidence > max_confidence:
                max_confidence = confidence
                peak_frame = annotated.copy()
            if weapon and not detected_weapon:
                detected_weapon = weapon

            if frames_count % 10 == 0:
                upload_jobs[job_id].update(
                    {
                        "frames_processed": frames_count,
                        "violence_detected": violence_detected,
                        "max_confidence": round(float(max_confidence), 4),
                        "weapon": detected_weapon,
                    }
                )

        if violence_detected and peak_frame is not None:
            trigger_incident_alert(
                source=f"Uploaded Video ({upload_jobs[job_id].get('filename', 'video')})",
                confidence=max_confidence,
                weapon=detected_weapon,
                annotated_frame=peak_frame,
            )

        upload_jobs[job_id].update(
            {
                "status": "completed",
                "frames_processed": frames_count,
                "violence_detected": violence_detected,
                "max_confidence": round(float(max_confidence), 4),
                "weapon": detected_weapon,
            }
        )
        logger.info(
            "[Video Analysis] Completed job %s: %d frames, violent=%s, max_conf=%.1f%%, weapon=%s",
            job_id,
            frames_count,
            violence_detected,
            max_confidence * 100,
            detected_weapon,
        )
    except Exception as exc:
        logger.error("[Video Analysis] Error in job %s: %s", job_id, exc)
        upload_jobs[job_id]["status"] = "error"
        upload_jobs[job_id]["error"] = str(exc)
    finally:
        cap.release()


@router.post("/api/upload-video")
@router.post("/upload-video", include_in_schema=False)
async def upload_video(
    background_tasks: BackgroundTasks,
    request: Request,
    video: UploadFile = File(...),
):
    require_user(request)
    original_name = video.filename or "upload.mp4"
    ext = os.path.splitext(original_name)[1].lower()
    if ext not in ALLOWED_VIDEO_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported format. Please upload .mp4, .avi, .mkv, or .mov files.",
        )

    job_id = str(uuid.uuid4())
    save_path = UPLOADS_DIR / f"{job_id}{ext}"

    content = await video.read()
    save_path.write_bytes(content)

    upload_jobs[job_id] = {
        "status": "processing",
        "filename": original_name,
        "frames_processed": 0,
        "violence_detected": False,
        "max_confidence": 0.0,
        "weapon": None,
        "error": None,
    }

    background_tasks.add_task(analyze_uploaded_video, str(save_path), job_id)
    return JSONResponse(content={"job_id": job_id, "status": "processing"})


@router.get("/api/upload-status/{job_id}")
async def get_upload_status(job_id: str, request: Request):
    require_user(request)
    job = upload_jobs.get(job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job ID not found.",
        )
    return JSONResponse(content=job)


@router.delete("/api/uploads")
async def clear_uploaded_videos(request: Request):
    """Permanently delete all uploaded video files from backend/uploads/."""
    require_user(request)
    deleted_files = 0
    if UPLOADS_DIR.exists():
        for entry in UPLOADS_DIR.iterdir():
            if entry.is_file() and entry.name != ".gitkeep":
                try:
                    entry.unlink()
                    deleted_files += 1
                except Exception as exc:
                    logger.warning("Failed to delete upload '%s': %s", entry, exc)

    upload_jobs.clear()
    logger.info("[Uploads] Cleared %d uploaded video files.", deleted_files)
    return JSONResponse(content={"status": "ok", "deleted_files": deleted_files})
