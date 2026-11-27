import os
import sqlite3
from dotenv import load_dotenv

load_dotenv()
DB_PATH = os.getenv("DB_PATH", "parc_laptops.db")


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS laptops (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_tag TEXT UNIQUE NOT NULL,
                brand TEXT NOT NULL,
                model TEXT NOT NULL,
                serial_number TEXT UNIQUE NOT NULL,
                assigned_to TEXT,
                status TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def add_laptop(asset_tag, brand, model, serial_number, assigned_to, status):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO laptops (asset_tag, brand, model, serial_number, assigned_to, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (asset_tag, brand, model, serial_number, assigned_to, status),
        )


def get_all_laptops():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute(
            "SELECT * FROM laptops ORDER BY updated_at DESC"
        ).fetchall()


def get_laptop_by_tag(asset_tag):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute(
            "SELECT * FROM laptops WHERE asset_tag = ?", (asset_tag,)
        ).fetchone()


def update_laptop_status(asset_tag, new_status, assigned_to):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            UPDATE laptops
            SET status = ?, assigned_to = ?, updated_at = CURRENT_TIMESTAMP
            WHERE asset_tag = ?
            """,
            (new_status, assigned_to, asset_tag),
        )
