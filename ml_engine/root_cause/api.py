from fastapi import FastAPI
import sqlite3
import os

app = FastAPI(title="AI-RCA Incidents API")

# Use the same DB location as incident_store.py
DB_PATH = "incidents.db"

# Columns as defined in incident_store.py init_db()
# Schema: id, root_cause, severity, confidence, blast_radius, start_time, end_time
COLUMNS = ["id", "root_cause", "severity", "confidence", "blast_radius", "start_time", "end_time"]


def _row_to_dict(row):
    """Convert a DB row to dict and compute duration from start/end times."""
    d = dict(zip(COLUMNS, row))
    # Compute duration inline since it is not stored as a column
    if d.get("start_time") and d.get("end_time"):
        from datetime import datetime
        try:
            start = datetime.strptime(d["start_time"], "%Y-%m-%d %H:%M:%S")
            end = datetime.strptime(d["end_time"], "%Y-%m-%d %H:%M:%S")
            d["duration"] = int((end - start).total_seconds())
        except Exception:
            d["duration"] = None
    else:
        d["duration"] = None
    return d


@app.get("/incidents")
def get_incidents():
    """Return all stored incidents as structured JSON."""
    if not os.path.exists(DB_PATH):
        return {"incidents": [], "message": "No incidents DB found yet."}

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM incidents ORDER BY start_time DESC")
    rows = cursor.fetchall()
    conn.close()

    return {
        "total": len(rows),
        "incidents": [_row_to_dict(row) for row in rows]
    }


@app.get("/incidents/{incident_id}")
def get_incident(incident_id: str):
    """Return a single incident by ID."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")

    return _row_to_dict(row)
