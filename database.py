import streamlit as st
from sqlalchemy import text


def _get_conn():
    return st.connection("postgresql", type="sql")


def init_db():
    conn = _get_conn()
    with conn.session as s:
        s.execute(
            text("""
                CREATE TABLE IF NOT EXISTS laptops (
                    id SERIAL PRIMARY KEY,
                    asset_tag TEXT UNIQUE NOT NULL,
                    brand TEXT NOT NULL,
                    model TEXT NOT NULL,
                    serial_number TEXT UNIQUE NOT NULL,
                    assigned_to TEXT,
                    status TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
        )
        s.commit()


def add_laptop(asset_tag, brand, model, serial_number, assigned_to, status):
    conn = _get_conn()
    with conn.session as s:
        s.execute(
            text("""
                INSERT INTO laptops (asset_tag, brand, model, serial_number, assigned_to, status)
                VALUES (:asset_tag, :brand, :model, :serial_number, :assigned_to, :status)
            """),
            {
                "asset_tag": asset_tag,
                "brand": brand,
                "model": model,
                "serial_number": serial_number,
                "assigned_to": assigned_to,
                "status": status,
            },
        )
        s.commit()


def get_all_laptops():
    conn = _get_conn()
    df = conn.query(
        "SELECT * FROM laptops ORDER BY updated_at DESC",
        ttl=0,
    )
    return df.to_dict(orient="records")


def get_laptop_by_tag(asset_tag):
    conn = _get_conn()
    df = conn.query(
        "SELECT * FROM laptops WHERE asset_tag = :asset_tag",
        params={"asset_tag": asset_tag},
        ttl=0,
    )
    records = df.to_dict(orient="records")
    return records[0] if records else None


def update_laptop_status(asset_tag, new_status, assigned_to):
    conn = _get_conn()
    with conn.session as s:
        s.execute(
            text("""
                UPDATE laptops
                SET status = :status, assigned_to = :assigned_to, updated_at = CURRENT_TIMESTAMP
                WHERE asset_tag = :asset_tag
            """),
            {
                "status": new_status,
                "assigned_to": assigned_to,
                "asset_tag": asset_tag,
            },
        )
        s.commit()
