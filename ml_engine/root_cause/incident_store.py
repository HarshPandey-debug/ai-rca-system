import sqlite3
from datetime import datetime
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "incidents.db")


def init_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS incidents (
        id TEXT PRIMARY KEY,
        root_cause TEXT,
        severity TEXT,
        confidence REAL,
        blast_radius INTEGER,
        start_time TEXT,
        end_time TEXT
    )
    """)

    conn.commit()
    conn.close()


def save_incident_start(incident_id, root_cause, severity, confidence, blast_radius):
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO incidents (id, root_cause, severity, confidence, blast_radius, start_time)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (
        incident_id,
        root_cause,
        severity,
        confidence,
        blast_radius,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()
    print(f"   💾 Incident START saved to DB: {incident_id}")


def save_incident_end(incident_id):
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE incidents
    SET end_time = ?
    WHERE id = ?
    """, (
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        incident_id
    ))

    conn.commit()
    conn.close()
    print(f"   💾 Incident END saved to DB: {incident_id}")
