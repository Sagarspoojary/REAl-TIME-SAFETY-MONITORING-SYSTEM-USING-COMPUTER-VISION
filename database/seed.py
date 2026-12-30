"""
SentinelAI - Database Initialization & Seeding CLI
Run from the project root:
    python3 -m database.seed
"""

from .db import DB_PATH, get_connection, init_db, seed_default_admin, get_user_by_email


def main() -> None:
    print(f"Initializing SentinelAI database at: {DB_PATH}")
    init_db()
    created = seed_default_admin()

    conn = get_connection()
    try:
        tables = [
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence'"
            ).fetchall()
        ]
        print(f"Tables ready: {tables}")
        user_count = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        inc_count = conn.execute("SELECT COUNT(*) AS c FROM incidents").fetchone()["c"]
        print(f"Rows: users={user_count}, incidents={inc_count}")
    finally:
        conn.close()

    admin = get_user_by_email("admin@sentinel.ai")
    status = "seeded" if created else "already exists"
    if admin:
        print(f"Default admin {status}: {admin['email']} (ID {admin['id']})")


if __name__ == "__main__":
    main()
