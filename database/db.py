"""
SentinelAI - Database Layer (SQLite)
Handles connection management, schema initialization, password hashing,
and CRUD operations for users and security incidents.
"""

import hashlib
import hmac
import os
import secrets
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

DATABASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = DATABASE_DIR.parent
SCHEMA_PATH = DATABASE_DIR / "schema.sql"
DEFAULT_DB_PATH = DATABASE_DIR / "sentinel.db"

load_dotenv(PROJECT_ROOT / ".env")


def _resolve_db_path(env_value: Optional[str]) -> str:
    """Resolve DATABASE_URL relative to the database/ folder when it's a bare filename."""
    if not env_value:
        return str(DEFAULT_DB_PATH)
    candidate = Path(env_value)
    if candidate.is_absolute():
        return str(candidate)
    # If caller specified "database/sentinel.db", resolve from project root
    if len(candidate.parts) > 1:
        return str(PROJECT_ROOT / candidate)
    # Bare filename like "sentinel.db" lives inside database/
    return str(DATABASE_DIR / candidate)


DB_PATH = _resolve_db_path(os.getenv("DATABASE_URL"))

# Optional passlib/bcrypt compatibility; falls back to stdlib scrypt if unavailable
try:
    from passlib.context import CryptContext

    _pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
except Exception:
    _pwd_context = None


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt (if installed) or stdlib scrypt."""
    if _pwd_context is not None:
        return _pwd_context.hash(password)
    salt = secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt.encode("utf-8"), n=2**14, r=8, p=1)
    return f"scrypt${salt}${digest.hex()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt or scrypt hash."""
    if not hashed_password:
        return False
    if hashed_password.startswith("scrypt$"):
        _, salt, expected = hashed_password.split("$", 2)
        digest = hashlib.scrypt(
            plain_password.encode("utf-8"), salt=salt.encode("utf-8"), n=2**14, r=8, p=1
        )
        return hmac.compare_digest(digest.hex(), expected)
    if _pwd_context is not None:
        return _pwd_context.verify(plain_password, hashed_password)
    return False


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Returns a SQLite connection configured with sqlite3.Row row_factory."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = DB_PATH) -> None:
    """Initialize SQLite tables from database/schema.sql."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = get_connection(db_path)
    try:
        conn.executescript(schema_sql)
        conn.commit()
    finally:
        conn.close()


def seed_default_admin(db_path: str = DB_PATH) -> bool:
    """Seed the default local admin account if it does not already exist."""
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        existing = conn.execute(
            "SELECT id FROM users WHERE email = ?", ("admin@sentinel.ai",)
        ).fetchone()
        if existing:
            return False
        conn.execute(
            """
            INSERT INTO users (email, name, password_hash, auth_provider)
            VALUES (?, ?, ?, 'local')
            """,
            ("admin@sentinel.ai", "Security Admin", hash_password("admin123")),
        )
        conn.commit()
        return True
    finally:
        conn.close()


# ------------------------------------------------------------------
# User Repository
# ------------------------------------------------------------------

def get_user_by_email(email: str, db_path: str = DB_PATH) -> Optional[Dict[str, Any]]:
    """Retrieve a user record by email address as a dict."""
    conn = get_connection(db_path)
    try:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def create_local_user(
    email: str, name: str, password: str, db_path: str = DB_PATH
) -> int:
    """Create a new local user and return its ID."""
    conn = get_connection(db_path)
    try:
        cursor = conn.execute(
            """
            INSERT INTO users (email, name, password_hash, auth_provider)
            VALUES (?, ?, ?, 'local')
            """,
            (email, name, hash_password(password)),
        )
        conn.commit()
        return int(cursor.lastrowid)
    finally:
        conn.close()


def upsert_oauth_user(
    email: str, name: str, provider: str = "google", db_path: str = DB_PATH
) -> Dict[str, Any]:
    """Insert or update a user authenticated via Firebase (Google / Email)."""
    conn = get_connection(db_path)
    try:
        existing = conn.execute(
            "SELECT id FROM users WHERE email = ?", (email,)
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE users SET name = ?, auth_provider = ? WHERE email = ?",
                (name, provider, email),
            )
        else:
            conn.execute(
                """
                INSERT INTO users (email, name, password_hash, auth_provider)
                VALUES (?, ?, NULL, ?)
                """,
                (email, name, provider),
            )
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def upsert_google_user(email: str, name: str, db_path: str = DB_PATH) -> Dict[str, Any]:
    """Backward-compatible alias for upsert_oauth_user(..., provider='google')."""
    return upsert_oauth_user(email=email, name=name, provider="google", db_path=db_path)


# ------------------------------------------------------------------
# Incident Repository
# ------------------------------------------------------------------

def insert_incident(
    timestamp: str,
    source: str,
    confidence: float,
    weapon: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    address: Optional[str] = None,
    snapshot_path: Optional[str] = None,
    db_path: str = DB_PATH,
) -> int:
    """Insert a detected violence incident and return its ID."""
    conn = get_connection(db_path)
    try:
        cursor = conn.execute(
            """
            INSERT INTO incidents (
                timestamp, source, confidence, weapon,
                latitude, longitude, address, snapshot_path
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                timestamp,
                source,
                float(confidence),
                weapon,
                latitude,
                longitude,
                address,
                snapshot_path,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)
    finally:
        conn.close()


def get_recent_incidents(
    limit: int = 15, db_path: str = DB_PATH
) -> List[Dict[str, Any]]:
    """Retrieve the most recent incidents ordered newest-first."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM incidents ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_incident_by_id(
    incident_id: int, db_path: str = DB_PATH
) -> Optional[Dict[str, Any]]:
    """Retrieve a single incident by ID."""
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM incidents WHERE id = ?", (incident_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def delete_incident_by_id(incident_id: int, db_path: str = DB_PATH) -> bool:
    """Delete a single incident record by ID."""
    conn = get_connection(db_path)
    try:
        cursor = conn.execute("DELETE FROM incidents WHERE id = ?", (incident_id,))
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def clear_all_incidents(db_path: str = DB_PATH) -> int:
    """Delete all incident records and return count removed."""
    conn = get_connection(db_path)
    try:
        cursor = conn.execute("DELETE FROM incidents")
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()
