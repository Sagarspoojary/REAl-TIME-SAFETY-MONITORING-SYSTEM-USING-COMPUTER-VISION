"""
SentinelAI - Database Package
Exports SQLite connection, initialization, and CRUD helpers.
"""

from .db import (
    DATABASE_DIR,
    DEFAULT_DB_PATH,
    DB_PATH,
    get_connection,
    init_db,
    hash_password,
    verify_password,
    get_user_by_email,
    create_local_user,
    upsert_oauth_user,
    upsert_google_user,
    insert_incident,
    get_recent_incidents,
    get_incident_by_id,
    delete_incident_by_id,
    clear_all_incidents,
)

__all__ = [
    "DATABASE_DIR",
    "DEFAULT_DB_PATH",
    "DB_PATH",
    "get_connection",
    "init_db",
    "hash_password",
    "verify_password",
    "get_user_by_email",
    "create_local_user",
    "upsert_oauth_user",
    "upsert_google_user",
    "insert_incident",
    "get_recent_incidents",
    "get_incident_by_id",
    "delete_incident_by_id",
    "clear_all_incidents",
]
