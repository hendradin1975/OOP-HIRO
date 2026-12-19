import os
import sqlite3
from contextlib import contextmanager
from datetime import date

from models import CATEGORIES, Dairy, Fridge


def _storage_dir() -> str:
    return os.getenv("FLET_APP_STORAGE_DATA") or "."


def _db_path() -> str:
    return os.path.join(_storage_dir(), "eatwise.db")


@contextmanager
def _connect():
    """Open a connection, commit on success, roll back on error, always close."""
    os.makedirs(_storage_dir(), exist_ok=True)
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _ensure_settings_columns(conn: sqlite3.Connection) -> None:
    cols = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(settings)").fetchall()
    }
    migrations = {
        "notif_enabled_1": "INTEGER NOT NULL DEFAULT 1",
        "notif_hour_1": "INTEGER NOT NULL DEFAULT 8",
        "notif_minute_1": "INTEGER NOT NULL DEFAULT 0",
        "notif_enabled_2": "INTEGER NOT NULL DEFAULT 1",
        "notif_hour_2": "INTEGER NOT NULL DEFAULT 18",
        "notif_minute_2": "INTEGER NOT NULL DEFAULT 0",
        "device_enabled": "INTEGER NOT NULL DEFAULT 0",
        "device_host": "TEXT NOT NULL DEFAULT ''",
    }
    for col_name, col_def in migrations.items():
        if col_name not in cols:
            conn.execute(f"ALTER TABLE settings ADD COLUMN {col_name} {col_def}")

    if "notif_enabled" in cols:
        conn.execute(
            """
            UPDATE settings
            SET notif_enabled_1 = COALESCE(notif_enabled, 1)
            WHERE id = 1
            """
        )
    if "notif_hour" in cols:
        conn.execute(
            """
            UPDATE settings
            SET notif_hour_1 = COALESCE(notif_hour, 8)
            WHERE id = 1
            """
        )
    if "notif_minute" in cols:
        conn.execute(
            """
            UPDATE settings
            SET notif_minute_1 = COALESCE(notif_minute, 0)
            WHERE id = 1
            """
        )


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS food_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                name TEXT NOT NULL,
                added_on TEXT NOT NULL,
                shelf_days INTEGER NOT NULL,
                printed_expiry TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                notif_enabled_1 INTEGER NOT NULL DEFAULT 1,
                notif_hour_1 INTEGER NOT NULL DEFAULT 8,
                notif_minute_1 INTEGER NOT NULL DEFAULT 0,
                notif_enabled_2 INTEGER NOT NULL DEFAULT 1,
                notif_hour_2 INTEGER NOT NULL DEFAULT 18,
                notif_minute_2 INTEGER NOT NULL DEFAULT 0,
                device_enabled INTEGER NOT NULL DEFAULT 0,
                device_host TEXT NOT NULL DEFAULT ''
            )
            """
        )
        _ensure_settings_columns(conn)
        conn.execute(
            """
            INSERT OR IGNORE INTO settings (
                id,
                notif_enabled_1, notif_hour_1, notif_minute_1,
                notif_enabled_2, notif_hour_2, notif_minute_2
            )
            VALUES (1, 1, 8, 0, 1, 18, 0)
            """
        )
        conn.commit()


def _row_to_item(row: sqlite3.Row):
    cls = CATEGORIES[row["category"]]
    added_on = date.fromisoformat(row["added_on"])
    if cls is Dairy and row["printed_expiry"]:
        return Dairy(
            row["name"],
            printed_expiry=date.fromisoformat(row["printed_expiry"]),
            added_on=added_on,
        )
    return cls(row["name"], added_on=added_on, shelf_days=int(row["shelf_days"]))


def save(fridge: Fridge) -> None:
    init_db()
    rows = []
    for item in fridge.all_items():
        data = item.to_dict()
        rows.append(
            (
                data["category"],
                data["name"],
                data["added_on"],
                int(data["shelf_days"]),
                data.get("printed_expiry"),
            )
        )

    with _connect() as conn:
        conn.execute("DELETE FROM food_items")
        if rows:
            conn.executemany(
                """
                INSERT INTO food_items (category, name, added_on, shelf_days, printed_expiry)
                VALUES (?, ?, ?, ?, ?)
                """,
                rows,
            )
        conn.commit()


def load() -> Fridge:
    init_db()
    try:
        with _connect() as conn:
            cursor = conn.execute(
                """
                SELECT category, name, added_on, shelf_days, printed_expiry
                FROM food_items
                ORDER BY id ASC
                """
            )
            fetched = cursor.fetchall()

        items = []
        for row in fetched:
            try:
                items.append(_row_to_item(row))
            except (KeyError, ValueError, TypeError):
                continue
        return Fridge(items)
    except sqlite3.Error as ex:
        print("Failed to load fridge items from SQLite:", ex)
        return Fridge()


def save_settings(settings: dict) -> None:
    init_db()
    e1 = 1 if settings.get("notif_enabled_1", settings.get("notif_enabled", True)) else 0
    h1 = int(settings.get("notif_hour_1", settings.get("notif_hour", 8)))
    m1 = int(settings.get("notif_minute_1", settings.get("notif_minute", 0)))

    e2 = 1 if settings.get("notif_enabled_2", True) else 0
    h2 = int(settings.get("notif_hour_2", 18))
    m2 = int(settings.get("notif_minute_2", 0))

    dev_on = 1 if settings.get("device_enabled", False) else 0
    dev_host = str(settings.get("device_host", "") or "").strip()

    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO settings (
                id,
                notif_enabled_1, notif_hour_1, notif_minute_1,
                notif_enabled_2, notif_hour_2, notif_minute_2,
                device_enabled, device_host
            )
            VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                notif_enabled_1 = excluded.notif_enabled_1,
                notif_hour_1 = excluded.notif_hour_1,
                notif_minute_1 = excluded.notif_minute_1,
                notif_enabled_2 = excluded.notif_enabled_2,
                notif_hour_2 = excluded.notif_hour_2,
                notif_minute_2 = excluded.notif_minute_2,
                device_enabled = excluded.device_enabled,
                device_host = excluded.device_host
            """,
            (e1, h1, m1, e2, h2, m2, dev_on, dev_host),
        )
        conn.commit()


def load_settings() -> dict:
    defaults = {
        "notif_enabled_1": True,
        "notif_hour_1": 8,
        "notif_minute_1": 0,
        "notif_enabled_2": True,
        "notif_hour_2": 18,
        "notif_minute_2": 0,
        "device_enabled": False,
        "device_host": "",
    }
    init_db()
    try:
        with _connect() as conn:
            row = conn.execute(
                """
                SELECT
                    notif_enabled_1, notif_hour_1, notif_minute_1,
                    notif_enabled_2, notif_hour_2, notif_minute_2,
                    device_enabled, device_host
                FROM settings
                WHERE id = 1
                """
            ).fetchone()

        if not row:
            return defaults
        return {
            "notif_enabled_1": bool(row["notif_enabled_1"]),
            "notif_hour_1": int(row["notif_hour_1"]),
            "notif_minute_1": int(row["notif_minute_1"]),
            "notif_enabled_2": bool(row["notif_enabled_2"]),
            "notif_hour_2": int(row["notif_hour_2"]),
            "notif_minute_2": int(row["notif_minute_2"]),
            "device_enabled": bool(row["device_enabled"]),
            "device_host": row["device_host"] or "",
        }
    except (sqlite3.Error, ValueError, TypeError) as ex:
        print("Failed to load settings from SQLite:", ex)
        return defaults