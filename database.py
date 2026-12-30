"""
SentinelAI - Database Layer (Phase 6)
SQLite database helper functions and schema setup.
"""

import os
import sqlite3
from typing import Optional, List, Dict, Any
from passlib.context import CryptContext
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

DB_PATH = os.getenv("DATABASE_URL", "sentinel.db")

# Password hashing context using bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def get_password_hash(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """
    Returns an active SQLite connection configured with sqlite3.Row row_factory.
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = DB_PATH) -> None:
    """
    Initializes the database schema and seeds the default admin user.
    Creates:
      1. users table
      2. incidents table
    Seeds:
      - Default admin user (admin@sentinel.ai) if it does not already exist.
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()

        # Create users table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                name TEXT,
                password_hash TEXT,
                auth_provider TEXT DEFAULT 'local',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Create incidents table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                source TEXT NOT NULL,
                confidence REAL NOT NULL,
                weapon TEXT,
                latitude REAL,
                longitude REAL,
                address TEXT,
                snapshot_path TEXT
            )
            """
        )

        conn.commit()

        # Seed default admin user if not exists
        cursor.execute("SELECT id FROM users WHERE email = ?", ("admin@sentinel.ai",))
        existing_admin = cursor.fetchone()

        if not existing_admin:
            admin_hash = get_password_hash("admin123")
            cursor.execute(
                """
                INSERT INTO users (email, name, password_hash, auth_provider)
                VALUES (?, ?, ?, ?)
                """,
                ("admin@sentinel.ai", "Security Admin", admin_hash, "local"),
            )
            conn.commit()
    finally:
        conn.close()


def get_user_by_email(email: str, db_path: str = DB_PATH) -> Optional[sqlite3.Row]:
    """Retrieve a user record by email address."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        return cursor.fetchone()
    finally:
        conn.close()


def create_local_user(
    email: str, name: str, password: str, db_path: str = DB_PATH
) -> int:
    """
    Create a new local user with bcrypt password hash.
    Returns the newly inserted user ID.
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        hashed = get_password_hash(password)
        cursor.execute(
            """
            INSERT INTO users (email, name, password_hash, auth_provider)
            VALUES (?, ?, ?, 'local')
            """,
            (email, name, hashed),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def upsert_google_user(email: str, name: str, db_path: str = DB_PATH) -> sqlite3.Row:
    """
    Upsert a user logging in via Google OAuth / Firebase.
    If the user exists, updates the name and auth_provider.
    If not, creates the new user with auth_provider='google'.
    Returns the user row.
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        existing = cursor.fetchone()

        if existing:
            cursor.execute(
                """
                UPDATE users
                SET name = ?, auth_provider = 'google'
                WHERE email = ?
                """,
                (name, email),
            )
        else:
            cursor.execute(
                """
                INSERT INTO users (email, name, password_hash, auth_provider)
                VALUES (?, ?, NULL, 'google')
                """,
                (email, name),
            )
        conn.commit()

        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        return cursor.fetchone()
    finally:
        conn.close()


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
    """
    Insert a detected incident into the database.
    Returns the newly created incident ID.
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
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
                confidence,
                weapon,
                latitude,
                longitude,
                address,
                snapshot_path,
            ),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_recent_incidents(
    limit: int = 15, db_path: str = DB_PATH
) -> List[sqlite3.Row]:
    """Retrieve recent incidents ordered by descending ID / timestamp."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM incidents
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        )
        return cursor.fetchall()
    finally:
        conn.close()


def get_incident_by_id(
    incident_id: int, db_path: str = DB_PATH
) -> Optional[sqlite3.Row]:
    """Retrieve a single incident by its primary key ID (Phase 6)."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,))
        return cursor.fetchone()
    finally:
        conn.close()


def clear_all_incidents(db_path: str = DB_PATH) -> int:
    """Clear all records from the incidents table. Returns count of deleted rows."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM incidents")
        deleted_count = cursor.rowcount
        conn.commit()
        return deleted_count
    finally:
        conn.close()


def delete_incident_by_id(incident_id: int, db_path: str = DB_PATH) -> bool:
    """Delete a single incident record by ID."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM incidents WHERE id = ?", (incident_id,))
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


if __name__ == "__main__":
    print(f"Initializing SentinelAI database at: {DB_PATH}")
    init_db()

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row["name"] for row in cursor.fetchall() if row["name"] != "sqlite_sequence"]
        print(f"Tables successfully created: {tables}")

        admin = get_user_by_email("admin@sentinel.ai")
        if admin:
            print(f"Admin verified: {admin['email']} (ID {admin['id']})")
    finally:
        conn.close()
