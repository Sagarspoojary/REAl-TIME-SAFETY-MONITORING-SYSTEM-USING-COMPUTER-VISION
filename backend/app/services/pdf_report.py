"""
SentinelAI - PDF Incident Report Generator (fpdf2)
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from fpdf import FPDF

from ..config import BACKEND_DIR

logger = logging.getLogger("sentinel.pdf")


def _resolve_snapshot_file(snapshot_path: Optional[str]) -> Optional[Path]:
    if not snapshot_path:
        return None
    p = Path(snapshot_path)
    if p.is_absolute() and p.exists():
        return p
    if (BACKEND_DIR / p).exists():
        return BACKEND_DIR / p
    return None


def build_incident_pdf(incident: Dict[str, Any]) -> bytes:
    """Generate a downloadable PDF forensic report for an incident record."""
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header banner
    pdf.set_fill_color(225, 29, 72)
    pdf.rect(0, 0, 210, 26, "F")

    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_xy(12, 6)
    pdf.cell(0, 8, "SENTINELAI SECURITY INCIDENT REPORT", ln=True)

    pdf.set_font("Helvetica", "", 10)
    pdf.set_xy(12, 14)
    pdf.cell(0, 6, "Autonomous Threat & Violence Detection System", ln=True)

    # Details heading
    pdf.set_text_color(30, 41, 59)
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_xy(12, 34)
    pdf.cell(0, 8, f"Incident Details - Reference ID: #{incident['id']}", ln=True)

    def add_meta_row(label: str, value: str, y_pos: float, is_bold: bool = False) -> float:
        pdf.set_xy(12, y_pos)
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(50, 6, label)

        pdf.set_xy(65, y_pos)
        pdf.set_font("Helvetica", "B" if is_bold else "", 10)
        pdf.set_text_color(15, 23, 42)
        safe_value = str(value).encode("latin-1", "replace").decode("latin-1")
        pdf.multi_cell(130, 6, safe_value)
        return pdf.get_y() + 2

    y = 45.0
    y = add_meta_row("Recorded Timestamp:", str(incident["timestamp"]), y)
    y = add_meta_row("Surveillance Source:", str(incident["source"]), y)
    y = add_meta_row(
        "Threat Confidence:",
        f"{float(incident['confidence']) * 100:.1f}%",
        y,
        is_bold=True,
    )
    weapon_val = str(incident["weapon"]).upper() if incident["weapon"] else "None Detected"
    y = add_meta_row("Weapon Identified:", weapon_val, y, is_bold=bool(incident["weapon"]))

    lat = incident.get("latitude")
    lon = incident.get("longitude")
    coords_text = (
        f"{lat:.5f}, {lon:.5f}" if lat is not None and lon is not None else "Coordinates Unavailable"
    )
    y = add_meta_row("GPS Coordinates:", coords_text, y)
    y = add_meta_row("Physical Location:", str(incident.get("address") or "Address Unavailable"), y)

    if lat is not None and lon is not None:
        y = add_meta_row("Google Maps Link:", f"https://www.google.com/maps?q={lat},{lon}", y)

    # Embedded snapshot
    y += 4
    pdf.set_xy(12, y)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(30, 41, 59)
    pdf.cell(0, 8, "Forensic Evidence Snapshot:", ln=True)
    y += 10

    snapshot_file = _resolve_snapshot_file(incident.get("snapshot_path"))
    if snapshot_file:
        try:
            pdf.image(str(snapshot_file), x=12, y=y, w=150)
            y += 105
        except Exception as exc:
            logger.warning("Failed to embed snapshot in PDF: %s", exc)
            pdf.set_xy(12, y)
            pdf.set_font("Helvetica", "I", 9)
            pdf.cell(0, 6, "Snapshot evidence file unreadable.", ln=True)
            y += 10
    else:
        pdf.set_xy(12, y)
        pdf.set_font("Helvetica", "I", 9)
        pdf.cell(0, 6, "No snapshot file attached for this incident.", ln=True)
        y += 10

    # Footer
    pdf.set_xy(12, max(y + 10, 270))
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(148, 163, 184)
    pdf.cell(
        0,
        5,
        f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} by SentinelAI Threat Console.",
        align="C",
    )

    return bytes(pdf.output())
