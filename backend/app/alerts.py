"""
SentinelAI - SMTP Alert Dispatch Module
Formats and sends emergency email notifications with evidence snapshot attachments
and clickable Google Maps location links.
"""

import logging
import smtplib
from email.message import EmailMessage
from pathlib import Path
from typing import Optional

from .config import (
    ALERT_RECIPIENT,
    BACKEND_DIR,
    SMTP_HOST,
    SMTP_PASS,
    SMTP_PORT,
    SMTP_USER,
)

logger = logging.getLogger("sentinel.alerts")


def _resolve_snapshot(snapshot_path: Optional[str]) -> Optional[Path]:
    if not snapshot_path:
        return None
    p = Path(snapshot_path)
    if p.is_absolute() and p.exists():
        return p
    if (BACKEND_DIR / p).exists():
        return BACKEND_DIR / p
    if p.exists():
        return p
    return None


def send_violence_alert(
    timestamp: str,
    source: str,
    confidence: float,
    weapon: Optional[str] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    address: Optional[str] = None,
    snapshot_path: Optional[str] = None,
) -> bool:
    """Send a violence alert email via SMTP with STARTTLS. Returns True on success."""
    if not SMTP_USER or not SMTP_PASS or not ALERT_RECIPIENT:
        logger.warning(
            "[Alerts] SMTP credentials or ALERT_RECIPIENT not configured in .env; skipping send."
        )
        return False

    msg = EmailMessage()
    conf_pct = f"{confidence * 100:.1f}%"
    subject = f"[CRITICAL SECURITY ALERT] Violence Detected - {source} ({conf_pct})"
    if weapon:
        subject += f" | Weapon: {weapon.upper()}"

    msg["Subject"] = subject
    msg["From"] = f"SentinelAI Surveillance <{SMTP_USER}>"
    msg["To"] = ALERT_RECIPIENT

    location_str = address or "Location Unavailable"
    if lat is not None and lon is not None:
        maps_link = f"https://www.google.com/maps?q={lat},{lon}"
        coords_str = f"{lat:.5f}, {lon:.5f}"
    else:
        maps_link = None
        coords_str = "Unavailable"

    text_content = (
        "=== CRITICAL SECURITY ALERT: VIOLENCE DETECTED ===\n"
        f"Timestamp: {timestamp}\n"
        f"Surveillance Feed: {source}\n"
        f"Confidence Score: {conf_pct}\n"
        f"Detected Weapon: {weapon.upper() if weapon else 'None'}\n"
        f"GPS Coordinates: {coords_str}\n"
        f"Physical Address: {location_str}\n"
    )
    if maps_link:
        text_content += f"Google Maps Dispatch: {maps_link}\n"
    text_content += "\nSnapshot evidence has been attached to this dispatch.\n"

    maps_button_html = (
        f'<a href="{maps_link}" style="display:inline-block;padding:10px 18px;'
        "background-color:#e11d48;color:#ffffff;text-decoration:none;border-radius:6px;"
        'font-weight:600;font-size:13px;margin-top:12px;">Open Incident in Google Maps &rarr;</a>'
        if maps_link
        else ""
    )

    weapon_badge_html = (
        f'<span style="background-color:#ffe4e6;color:#e11d48;padding:3px 8px;'
        f'border-radius:4px;font-weight:bold;">{weapon.upper()}</span>'
        if weapon
        else '<span style="color:#64748b;">None</span>'
    )

    html_content = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>SentinelAI Alert</title></head>
<body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background-color:#0f172a;color:#f8fafc;padding:24px;margin:0;">
  <div style="max-width:600px;margin:0 auto;background-color:#1e293b;border-radius:12px;overflow:hidden;border:1px solid #334155;">
    <div style="background-color:#e11d48;padding:20px 24px;color:#ffffff;">
      <h1 style="margin:0;font-size:20px;font-weight:800;">CRITICAL SECURITY ALERT</h1>
      <p style="margin:4px 0 0 0;font-size:13px;opacity:0.9;">Real-Time Threat &amp; Physical Aggression Detected</p>
    </div>
    <div style="padding:24px;">
      <table style="width:100%;border-collapse:collapse;font-size:14px;margin-bottom:16px;">
        <tr><td style="padding:8px 0;color:#94a3b8;width:140px;">Timestamp:</td><td style="padding:8px 0;font-weight:600;color:#fff;">{timestamp}</td></tr>
        <tr><td style="padding:8px 0;color:#94a3b8;">Surveillance Feed:</td><td style="padding:8px 0;font-weight:600;color:#fff;">{source}</td></tr>
        <tr><td style="padding:8px 0;color:#94a3b8;">Threat Confidence:</td><td style="padding:8px 0;font-weight:bold;color:#f43f5e;">{conf_pct}</td></tr>
        <tr><td style="padding:8px 0;color:#94a3b8;">Detected Weapon:</td><td style="padding:8px 0;">{weapon_badge_html}</td></tr>
        <tr><td style="padding:8px 0;color:#94a3b8;">GPS Coordinates:</td><td style="padding:8px 0;font-family:monospace;color:#cbd5e1;">{coords_str}</td></tr>
        <tr><td style="padding:8px 0;color:#94a3b8;">Physical Address:</td><td style="padding:8px 0;color:#fff;">{location_str}</td></tr>
      </table>
      {maps_button_html}
    </div>
    <div style="background-color:#0f172a;padding:16px 24px;font-size:11px;color:#64748b;border-top:1px solid #334155;text-align:center;">
      Dispatched automatically by SentinelAI Autonomous Threat Detection Engine.
    </div>
  </div>
</body>
</html>"""

    msg.set_content(text_content)
    msg.add_alternative(html_content, subtype="html")

    resolved_snapshot = _resolve_snapshot(snapshot_path)
    if resolved_snapshot:
        try:
            msg.add_attachment(
                resolved_snapshot.read_bytes(),
                maintype="image",
                subtype="jpeg",
                filename=resolved_snapshot.name,
            )
        except Exception as exc:
            logger.warning("[Alerts] Failed to attach snapshot '%s': %s", resolved_snapshot, exc)

    try:
        logger.info("[Alerts] Connecting to %s:%s...", SMTP_HOST, SMTP_PORT)
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
        logger.info("[Alerts] Alert dispatched successfully to %s", ALERT_RECIPIENT)
        return True
    except Exception as exc:
        logger.error("[Alerts] SMTP dispatch failed: %s", exc)
        return False
