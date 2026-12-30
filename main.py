"""
SentinelAI - Core FastAPI Web Application (Phase 6)
Handles landing pages, Firebase Modular SDK authentication, session management,
live webcam MJPEG streaming with real-time AI inference, asynchronous video upload
forensics, browser GPS reverse-geocoding, automated SMTP security alert dispatch,
live incident log API, and pure-Python PDF incident report generation.
"""

import os
import uuid
import time
import logging
import threading
from datetime import datetime
from io import BytesIO
from typing import Dict, Any, Optional

import cv2
import httpx
import numpy as np
from dotenv import load_dotenv
from fastapi import (
    FastAPI,
    Request,
    HTTPException,
    status,
    UploadFile,
    File,
    BackgroundTasks,
)
from fastapi.responses import (
    HTMLResponse,
    RedirectResponse,
    JSONResponse,
    StreamingResponse,
    Response,
)
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from pydantic import BaseModel
from fpdf import FPDF

from database import (
    init_db,
    upsert_google_user,
    insert_incident,
    get_recent_incidents,
    get_incident_by_id,
    clear_all_incidents,
    delete_incident_by_id,
)
from auth_firebase import verify_firebase_token
from detector import ViolenceDetector
from alerts import send_violence_alert

load_dotenv()

# Logger setup
logger = logging.getLogger("sentinel.web")

# App configuration
SECRET_KEY = os.getenv("SECRET_KEY", "sentinel-default-secret-key-32-chars-long")
FIREBASE_API_KEY = os.getenv("FIREBASE_API_KEY", "")
FIREBASE_AUTH_DOMAIN = os.getenv("FIREBASE_AUTH_DOMAIN", "")
FIREBASE_PROJECT_ID = os.getenv("FIREBASE_PROJECT_ID", "")

FIREBASE_CLIENT_CONFIG = {
    "apiKey": FIREBASE_API_KEY,
    "authDomain": FIREBASE_AUTH_DOMAIN,
    "projectId": FIREBASE_PROJECT_ID,
}

# FastAPI App setup
app = FastAPI(title="SentinelAI Threat Detection Platform", version="2.0")

# Session Middleware for cookie-based operator sessions
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY, max_age=86400 * 7)

# Ensure required runtime folders exist
os.makedirs("static", exist_ok=True)
os.makedirs("static/snapshots", exist_ok=True)
os.makedirs("uploads", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates engine
templates = Jinja2Templates(directory="templates")

# Initialize shared AI inference detector (YOLO spatial + MoViNet temporal)
detector = ViolenceDetector()

# In-memory dictionary tracking asynchronous video analysis tasks
upload_jobs: Dict[str, Dict[str, Any]] = {}

# GPS state and alert cooldown tracking
current_gps: Dict[str, Any] = {
    "lat": None,
    "lon": None,
    "address": "Awaiting browser GPS...",
}
last_alert_time: float = 0.0
ALERT_COOLDOWN_SECONDS: float = 30.0
alert_lock = threading.Lock()


@app.on_event("startup")
def startup_event():
    """Initializes SQLite database schema and tables on startup."""
    init_db()


class TokenLoginRequest(BaseModel):
    id_token: str


class GPSUpdateRequest(BaseModel):
    lat: float
    lon: float


# ---------------------------------------------------------
# GPS & Geocoding Helpers
# ---------------------------------------------------------

def reverse_geocode(lat: float, lon: float) -> str:
    """
    Reverse-geocodes latitude and longitude into a street address using OpenStreetMap Nominatim.
    Falls back gracefully to coordinates if network is unreachable.
    """
    url = f"https://nominatim.openstreetmap.org/reverse?format=json&lat={lat}&lon={lon}"
    headers = {"User-Agent": "SentinelAI-Surveillance/2.0 (security@sentinel.ai)"}

    try:
        with httpx.Client(timeout=4.0) as client:
            resp = client.get(url, headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                display_name = data.get("display_name")
                if display_name:
                    return display_name
    except Exception as e:
        logger.warning(f"[GPS] Reverse-geocoding lookup notice: {e}")

    return f"{lat:.5f}, {lon:.5f}"


def trigger_incident_alert(
    source: str,
    confidence: float,
    weapon: Optional[str],
    annotated_frame: np.ndarray,
) -> None:
    """
    Enforces the 30-second alert cooldown, saves the annotated evidence snapshot to disk,
    records the incident in the SQLite database, and dispatches an emergency SMTP email alert
    in a daemon background thread so video streaming never stutters.
    """
    global last_alert_time

    now = time.time()
    with alert_lock:
        if now - last_alert_time < ALERT_COOLDOWN_SECONDS:
            return
        last_alert_time = now

    timestamp_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    snapshot_filename = f"alert_{int(now)}.jpg"
    snapshot_path = os.path.join("static", "snapshots", snapshot_filename)

    try:
        cv2.imwrite(snapshot_path, annotated_frame)
    except Exception as e:
        logger.error(f"[Alerts] Failed to save snapshot to {snapshot_path}: {e}")

    lat = current_gps.get("lat")
    lon = current_gps.get("lon")
    address = current_gps.get("address")

    # Record incident in SQLite
    try:
        insert_incident(
            timestamp=timestamp_iso,
            source=source,
            confidence=float(confidence),
            weapon=weapon,
            latitude=lat,
            longitude=lon,
            address=address,
            snapshot_path=snapshot_path,
        )
        logger.info(f"[Database] Incident logged: {source} ({confidence:.1%})")
    except Exception as db_err:
        logger.error(f"[Database] Failed to insert incident: {db_err}")

    # Dispatch SMTP email alert asynchronously
    threading.Thread(
        target=send_violence_alert,
        kwargs={
            "timestamp": timestamp_iso,
            "source": source,
            "confidence": confidence,
            "weapon": weapon,
            "lat": lat,
            "lon": lon,
            "address": address,
            "snapshot_path": snapshot_path,
        },
        daemon=True,
    ).start()


# ---------------------------------------------------------
# Web & Auth Routes
# ---------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def get_intro(request: Request):
    """Modern cybersecurity intro landing page."""
    return templates.TemplateResponse(request=request, name="intro.html")


@app.get("/login", response_class=HTMLResponse)
async def get_login(request: Request):
    """
    Firebase Authentication UI.
    Redirects to dashboard if already authenticated in current session.
    """
    user = request.session.get("user")
    if user:
        return RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"firebase_config": FIREBASE_CLIENT_CONFIG},
    )


@app.post("/api/session-login")
async def session_login(payload: TokenLoginRequest, request: Request):
    """
    Accepts client Firebase ID token, verifies it via Firebase Admin SDK,
    registers or updates the user in SQLite database, and creates session.
    """
    try:
        user_info = verify_firebase_token(payload.id_token)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )

    email = user_info.get("email")
    name = user_info.get("name") or "Security Operator"
    provider = user_info.get("provider", "firebase")

    try:
        upsert_google_user(email=email, name=name)
    except Exception as db_err:
        logger.warning(f"Database user sync notice: {db_err}")

    request.session["user"] = {
        "uid": user_info.get("uid"),
        "email": email,
        "name": name,
        "provider": provider,
    }

    return JSONResponse(content={"status": "ok", "user": request.session["user"]})


@app.get("/dashboard", response_class=HTMLResponse)
async def get_dashboard(request: Request):
    """
    Protected security operator dashboard.
    Redirects to /login if operator is not authenticated.
    """
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"user": user, "current_gps": current_gps},
    )


@app.get("/logout")
async def logout(request: Request):
    """Clears user session and redirects to login."""
    request.session.clear()
    return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)


@app.post("/api/update-gps")
async def update_gps(payload: GPSUpdateRequest, request: Request):
    """
    Updates client browser GPS coordinates and reverse-geocodes street address.
    """
    user = request.session.get("user")
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session authentication required.",
        )

    current_gps["lat"] = payload.lat
    current_gps["lon"] = payload.lon
    current_gps["address"] = reverse_geocode(payload.lat, payload.lon)

    logger.info(f"[GPS] Updated: {payload.lat}, {payload.lon} -> {current_gps['address']}")
    return JSONResponse(content=current_gps)


# ---------------------------------------------------------
# Incidents & PDF Report Generation (Phase 6)
# ---------------------------------------------------------

@app.get("/api/incidents")
async def get_incidents_api(request: Request):
    """
    Returns the 15 most recent incidents as JSON for dashboard table polling.
    """
    user = request.session.get("user")
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session authentication required.",
        )

    rows = get_recent_incidents(limit=15)
    incidents = []
    for r in rows:
        incidents.append(
            {
                "id": r["id"],
                "timestamp": r["timestamp"],
                "source": r["source"],
                "confidence": r["confidence"],
                "weapon": r["weapon"],
                "latitude": r["latitude"],
                "longitude": r["longitude"],
                "address": r["address"],
                "snapshot_path": r["snapshot_path"],
            }
        )

    return JSONResponse(content={"incidents": incidents})


@app.delete("/api/incidents")
async def clear_incidents_api(request: Request):
    """
    Clears all incident audit logs and deletes associated snapshot files from disk.
    """
    user = request.session.get("user")
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session authentication required.",
        )

    # Delete snapshot files on disk
    snapshots_dir = os.path.join("static", "snapshots")
    if os.path.exists(snapshots_dir):
        for f in os.listdir(snapshots_dir):
            if f != ".gitkeep":
                try:
                    os.remove(os.path.join(snapshots_dir, f))
                except Exception as e:
                    logger.warning(f"Failed to delete snapshot file {f}: {e}")

    deleted_count = clear_all_incidents()
    logger.info(f"[Database] All {deleted_count} incidents and snapshots cleared by operator.")
    return JSONResponse(content={"status": "ok", "deleted_count": deleted_count})


@app.delete("/api/incidents/{incident_id}")
async def delete_single_incident_api(incident_id: int, request: Request):
    """
    Deletes a specific incident and its snapshot image.
    """
    user = request.session.get("user")
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session authentication required.",
        )

    incident = get_incident_by_id(incident_id)
    if incident and incident["snapshot_path"] and os.path.exists(incident["snapshot_path"]):
        try:
            os.remove(incident["snapshot_path"])
        except Exception as e:
            logger.warning(f"Failed to delete snapshot file {incident['snapshot_path']}: {e}")

    success = delete_incident_by_id(incident_id)
    return JSONResponse(content={"status": "ok", "deleted": success})


@app.delete("/api/uploads")
async def clear_uploaded_videos_api(request: Request):
    """
    Deletes all uploaded video files from uploads/ folder.
    """
    user = request.session.get("user")
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session authentication required.",
        )

    uploads_dir = "uploads"
    deleted_files = 0
    if os.path.exists(uploads_dir):
        for f in os.listdir(uploads_dir):
            if f != ".gitkeep":
                file_path = os.path.join(uploads_dir, f)
                try:
                    if os.path.isfile(file_path):
                        os.remove(file_path)
                        deleted_files += 1
                except Exception as e:
                    logger.warning(f"Failed to delete uploaded video {f}: {e}")

    # Clear in-memory jobs
    upload_jobs.clear()
    logger.info(f"[Uploads] Cleared {deleted_files} uploaded video files.")
    return JSONResponse(content={"status": "ok", "deleted_files": deleted_files})


@app.get("/api/incidents/{incident_id}/report.pdf")
async def get_incident_pdf_report(incident_id: int, request: Request):
    """
    Generates and streams a downloadable PDF security incident report
    using fpdf2 with embedded threat metadata, evidence snapshot, and Google Maps URL.
    """
    user = request.session.get("user")
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session authentication required.",
        )

    incident = get_incident_by_id(incident_id)
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident #{incident_id} not found.",
        )

    # Initialize PDF document
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header Banner
    pdf.set_fill_color(225, 29, 72)  # Rose-600
    pdf.rect(0, 0, 210, 26, "F")

    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_xy(12, 6)
    pdf.cell(0, 8, "SENTINELAI SECURITY INCIDENT REPORT", ln=True)

    pdf.set_font("Helvetica", "", 10)
    pdf.set_xy(12, 14)
    pdf.cell(0, 6, "Autonomous Threat & Violence Detection System", ln=True)

    # Incident Overview Table
    pdf.set_text_color(30, 41, 59)
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_xy(12, 34)
    pdf.cell(0, 8, f"Incident Details - Reference ID: #{incident['id']}", ln=True)

    pdf.set_font("Helvetica", "", 10)
    y_start = 45

    def add_meta_row(label: str, value: str, y_pos: int, is_bold: bool = False):
        pdf.set_xy(12, y_pos)
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(50, 6, label)

        pdf.set_xy(65, y_pos)
        pdf.set_font("Helvetica", "B" if is_bold else "", 10)
        pdf.set_text_color(15, 23, 42)
        pdf.multi_cell(130, 6, value)
        return pdf.get_y() + 2

    y = add_meta_row("Recorded Timestamp:", str(incident["timestamp"]), y_start)
    y = add_meta_row("Surveillance Source:", str(incident["source"]), y)
    y = add_meta_row(
        "Threat Confidence:",
        f"{float(incident['confidence']) * 100:.1f}%",
        y,
        is_bold=True,
    )
    weapon_val = str(incident["weapon"]).upper() if incident["weapon"] else "None Detected"
    y = add_meta_row("Weapon Identified:", weapon_val, y, is_bold=bool(incident["weapon"]))

    lat = incident["latitude"]
    lon = incident["longitude"]
    coords_text = f"{lat:.5f}, {lon:.5f}" if lat is not None and lon is not None else "Coordinates Unavailable"
    y = add_meta_row("GPS Coordinates:", coords_text, y)

    address_text = str(incident["address"] or "Address Unavailable")
    y = add_meta_row("Physical Location:", address_text, y)

    if lat is not None and lon is not None:
        maps_url = f"https://www.google.com/maps?q={lat},{lon}"
        y = add_meta_row("Google Maps Link:", maps_url, y)

    # Embedded Evidence Snapshot Section
    y += 4
    pdf.set_xy(12, y)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(30, 41, 59)
    pdf.cell(0, 8, "Forensic Evidence Snapshot:", ln=True)
    y += 10

    snapshot_path = incident["snapshot_path"]
    if snapshot_path and os.path.exists(snapshot_path):
        try:
            pdf.image(snapshot_path, x=12, y=y, w=150)
            y += 105
        except Exception as img_err:
            logger.warning(f"Failed to embed snapshot in PDF: {img_err}")
            pdf.set_xy(12, y)
            pdf.set_font("Helvetica", "I", 9)
            pdf.cell(0, 6, "Snapshot evidence file unreadable.", ln=True)
            y += 10
    else:
        pdf.set_xy(12, y)
        pdf.set_font("Helvetica", "I", 9)
        pdf.cell(0, 6, "No snapshot file attached for this incident.", ln=True)
        y += 10

    # Footer Notice
    pdf.set_xy(12, max(y + 10, 270))
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(148, 163, 184)
    pdf.cell(
        0,
        5,
        f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} by SentinelAI Threat Console.",
        align="C",
    )

    pdf_bytes = pdf.output()

    filename = f"SentinelAI_Incident_{incident_id}.pdf"
    return Response(
        content=bytes(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


# ---------------------------------------------------------
# Live Webcam MJPEG Stream & Video Upload Worker
# ---------------------------------------------------------

def generate_webcam():
    """
    Generator opening local webcam (index 0), processing every frame through
    ViolenceDetector (YOLO + MoViNet), and yielding MJPEG boundary chunks.
    Triggers automated emergency alert dispatch when violence is detected.
    """
    cap = cv2.VideoCapture(0)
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

            annotated_frame, is_violent, confidence_prob, detected_weapon = (
                detector.process_frame(frame)
            )

            # Trigger automated SMTP alert & DB recording during active threat
            if is_violent:
                trigger_incident_alert(
                    source="Live Webcam",
                    confidence=confidence_prob,
                    weapon=detected_weapon,
                    annotated_frame=annotated_frame,
                )

            ret, buffer = cv2.imencode(".jpg", annotated_frame)
            if not ret:
                continue

            frame_bytes = buffer.tobytes()
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
            )
    finally:
        cap.release()
        logger.info("[Webcam] Video capture released.")


@app.get("/video_feed")
async def video_feed(request: Request):
    """
    Protected MJPEG stream route providing real-time AI inference.
    Requires authenticated operator session.
    """
    user = request.session.get("user")
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session authentication required.",
        )

    return StreamingResponse(
        generate_webcam(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


def analyze_uploaded_video(file_path: str, job_id: str):
    """
    Background worker that opens the uploaded video, runs each frame through
    the shared ViolenceDetector, tracks peak threat metrics, and updates
    upload_jobs[job_id]. Dispatches alert if violence is detected in forensic clip.
    """
    logger.info(f"[Video Analysis] Starting forensic processing for job: {job_id}")
    cap = cv2.VideoCapture(file_path)

    if not cap.isOpened():
        upload_jobs[job_id]["status"] = "error"
        upload_jobs[job_id]["error"] = "Failed to open video file for decoding."
        return

    frames_count = 0
    violence_detected = False
    max_confidence = 0.0
    detected_weapon: Optional[str] = None
    peak_frame: Optional[np.ndarray] = None

    clip_detector = ViolenceDetector()

    try:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            frames_count += 1
            annotated_frame, is_violent, confidence_prob, weapon = clip_detector.process_frame(frame)

            if is_violent:
                violence_detected = True

            if confidence_prob > max_confidence:
                max_confidence = confidence_prob
                peak_frame = annotated_frame.copy()

            if weapon and not detected_weapon:
                detected_weapon = weapon

            if frames_count % 10 == 0:
                upload_jobs[job_id]["frames_processed"] = frames_count
                upload_jobs[job_id]["violence_detected"] = violence_detected
                upload_jobs[job_id]["max_confidence"] = round(float(max_confidence), 4)
                upload_jobs[job_id]["weapon"] = detected_weapon

        if violence_detected and peak_frame is not None:
            trigger_incident_alert(
                source=f"Uploaded Video ({upload_jobs[job_id].get('filename', 'video')})",
                confidence=max_confidence,
                weapon=detected_weapon,
                annotated_frame=peak_frame,
            )

        upload_jobs[job_id]["status"] = "completed"
        upload_jobs[job_id]["frames_processed"] = frames_count
        upload_jobs[job_id]["violence_detected"] = violence_detected
        upload_jobs[job_id]["max_confidence"] = round(float(max_confidence), 4)
        upload_jobs[job_id]["weapon"] = detected_weapon
        logger.info(
            f"[Video Analysis] Job {job_id} completed: {frames_count} frames, "
            f"violent={violence_detected}, max_conf={max_confidence:.2%}, weapon={detected_weapon}"
        )
    except Exception as e:
        logger.error(f"[Video Analysis] Error during analysis of job {job_id}: {e}")
        upload_jobs[job_id]["status"] = "error"
        upload_jobs[job_id]["error"] = str(e)
    finally:
        cap.release()


@app.post("/upload-video")
async def upload_video(
    background_tasks: BackgroundTasks,
    request: Request,
    video: UploadFile = File(...),
):
    """
    Receives an uploaded surveillance video (.mp4, .avi, .mkv, .mov), saves it
    to uploads/, and schedules an asynchronous background analysis worker.
    """
    user = request.session.get("user")
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session authentication required.",
        )

    ext = os.path.splitext(video.filename)[1].lower()
    if ext not in [".mp4", ".avi", ".mkv", ".mov"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported format. Please upload .mp4, .avi, .mkv, or .mov files.",
        )

    job_id = str(uuid.uuid4())
    save_path = os.path.join("uploads", f"{job_id}{ext}")

    content = await video.read()
    with open(save_path, "wb") as f:
        f.write(content)

    upload_jobs[job_id] = {
        "status": "processing",
        "filename": video.filename,
        "frames_processed": 0,
        "violence_detected": False,
        "max_confidence": 0.0,
        "weapon": None,
        "error": None,
    }

    background_tasks.add_task(analyze_uploaded_video, save_path, job_id)

    return JSONResponse(content={"job_id": job_id, "status": "processing"})


@app.get("/api/upload-status/{job_id}")
async def get_upload_status(job_id: str, request: Request):
    """
    Returns current analysis progress and verdict for a specific video upload job.
    """
    user = request.session.get("user")
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session authentication required.",
        )

    job = upload_jobs.get(job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job ID not found.",
        )

    return JSONResponse(content=job)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
