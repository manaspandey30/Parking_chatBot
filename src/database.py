"""
SQLite database for dynamic data: availability, hours, pricing, and pending reservations.
"""

import sqlite3
import os
from src.config import SQLITE_DB_PATH


def get_connection() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(SQLITE_DB_PATH), exist_ok=True)
    conn = sqlite3.connect(SQLITE_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def init_db():
    conn = get_connection()
    schema_path = os.path.join(_PROJECT_ROOT, "data", "dynamic", "schema.sql")
    with open(schema_path, "r") as f:
        conn.executescript(f.read())

    # Ensure admin columns exist (handles DBs created before Stage 2)
    existing_cols = [c[1] for c in conn.execute("PRAGMA table_info(reservations)").fetchall()]
    if "admin_notes" not in existing_cols:
        conn.execute("ALTER TABLE reservations ADD COLUMN admin_notes TEXT DEFAULT NULL")
        conn.execute("ALTER TABLE reservations ADD COLUMN reviewed_by TEXT DEFAULT NULL")
        conn.execute("ALTER TABLE reservations ADD COLUMN reviewed_at TIMESTAMP DEFAULT NULL")

    # Seed with initial data if tables are empty
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM parking_availability")
    if cur.fetchone()[0] == 0:
        _seed_data(conn)

    conn.commit()
    conn.close()


def _seed_data(conn: sqlite3.Connection):
    conn.executemany(
        "INSERT INTO parking_availability (lot_id, space_type, total_spaces, available_spaces) VALUES (?,?,?,?)",
        [
            ("lot_a", "standard", 50, 23),
            ("lot_a", "handicapped", 6, 4),
            ("lot_a", "EV charging", 4, 2),
            ("lot_b", "standard", 35, 18),
            ("lot_b", "motorcycle", 5, 3),
        ]
    )
    conn.executemany(
        "INSERT INTO working_hours (lot_id, day_type, open_time, close_time) VALUES (?,?,?,?)",
        [
            ("lot_a", "weekday", "06:00", "22:00"),
            ("lot_a", "weekend", "08:00", "20:00"),
            ("lot_b", "weekday", "07:00", "21:00"),
        ]
    )
    conn.executemany(
        "INSERT INTO pricing (lot_id, space_type, hourly_rate, daily_max, monthly_rate) VALUES (?,?,?,?,?)",
        [
            ("lot_a", "standard", 2.50, 15.00, 120.00),
            ("lot_a", "EV charging", 3.50, 20.00, 150.00),
            ("lot_b", "standard", 2.00, 12.00, 100.00),
        ]
    )


def get_availability() -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT lot_id, space_type, total_spaces, available_spaces, updated_at FROM parking_availability"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_pricing() -> list[dict]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM pricing").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_working_hours() -> list[dict]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM working_hours").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_recent_reservations(limit: int = 8) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        """SELECT id, name, surname, car_number, lot_id, space_type,
                  start_datetime, end_datetime, status, created_at
           FROM reservations ORDER BY id DESC LIMIT ?""",
        (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_pending_reservations() -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        """SELECT id, name, surname, car_number, lot_id, space_type,
                  start_datetime, end_datetime, status, created_at
           FROM reservations WHERE status = 'pending' ORDER BY id ASC"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_reservation_by_id(reservation_id: int) -> dict | None:
    conn = get_connection()
    row = conn.execute(
        """SELECT id, name, surname, car_number, lot_id, space_type,
                  start_datetime, end_datetime, status, admin_notes,
                  reviewed_by, reviewed_at, created_at
           FROM reservations WHERE id = ?""",
        (reservation_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def update_reservation_status(
    reservation_id: int, status: str,
    admin_notes: str = "", reviewed_by: str = "admin"
) -> bool:
    conn = get_connection()
    cur = conn.execute(
        """UPDATE reservations
           SET status = ?, admin_notes = ?, reviewed_by = ?,
               reviewed_at = CURRENT_TIMESTAMP
           WHERE id = ?""",
        (status, admin_notes, reviewed_by, reservation_id)
    )
    conn.commit()
    affected = cur.rowcount
    conn.close()
    return affected > 0


def save_reservation(name: str, surname: str, car_number: str,
                     lot_id: str, start_dt: str, end_dt: str,
                     space_type: str = "standard") -> int:
    conn = get_connection()
    cur = conn.execute(
        """INSERT INTO reservations (name, surname, car_number, lot_id, space_type, start_datetime, end_datetime)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (name, surname, car_number, lot_id, space_type, start_dt, end_dt)
    )
    reservation_id = cur.lastrowid
    conn.commit()
    conn.close()
    return reservation_id
