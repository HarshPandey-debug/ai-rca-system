import sys
import io

# Ensure emoji / Unicode prints survive Windows cp1252 encoding when piped
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

import time
from collections import deque
from datetime import datetime
from typing import Optional, Deque
from ml_engine.anomaly_detection.realtime_detector import detect_anomalies
from ml_engine.metrics.metrics_collector import collect_all_metrics
import threading
import sqlite3
from fastapi import FastAPI, HTTPException
from ml_engine.root_cause.incident_store import init_db, save_incident_start, save_incident_end, DB_PATH
from ml_engine.root_cause.dependency_graph import DependencyGraph
from prometheus_client import start_http_server, Gauge, Counter

import os

# ─── Configuration ────────────────────────────────────────────────────────────
STABILITY_WINDOW = int(os.getenv("RCA_STABILITY_WINDOW", 2))
RESOLUTION_THRESHOLD = int(os.getenv("RCA_RESOLUTION_THRESHOLD", 3))
ESCALATION_TIME = int(os.getenv("RCA_ESCALATION_TIME", 60))
CRITICAL_TIME = int(os.getenv("RCA_CRITICAL_TIME", 180))
COOLDOWN_TIME = int(os.getenv("RCA_COOLDOWN_TIME", 10))

# ─── Prometheus Metrics ────────────────────────────────────────────────────────
rca_incident_active = Gauge(
    "rca_incident_active",
    "Active incident flag (1=yes, 0=no)",
    ["root_cause"]
)
rca_incident_severity = Gauge(
    "rca_incident_severity_level",
    "Severity level numeric (1=LOW, 2=MEDIUM, 3=HIGH, 4=CRITICAL)"
)
rca_incident_confidence = Gauge(
    "rca_incident_confidence",
    "Current root cause confidence score (0.0 - 1.0)"
)
rca_incident_blast_radius = Gauge(
    "rca_incident_blast_radius",
    "Number of services affected by the current incident"
)
rca_total_incidents = Counter(
    "rca_total_incidents",
    "Total number of incidents detected since engine start"
)
rca_root_cause_total = Counter(
    "rca_root_cause_total",
    "Total times a service was root cause",
    ["service"]
)
rca_service_anomaly_state = Gauge(
    "rca_service_anomaly_state",
    "1 if service is anomalous, 0 otherwise",
    ["service"]
)
rca_service_impact_state = Gauge(
    "rca_service_impact_state",
    "Transitive impact state (1 if impacted by root cause, 0 otherwise)",
    ["service"]
)
rca_service_health_score = Gauge(
    "rca_service_health_score",
    "Service health score (0-100)",
    ["service"]
)


def severity_to_number(sev):
    return {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}.get(sev, 0)

def calculate_health_score(service_name, metrics_dict, is_root, level):
    """
    Simplified Production Health Model:
    health = 1.0 - error_rate - latency_penalty
    
    Weights:
    - error_rate: raw (0.0 to 1.0)
    - latency_penalty: normalized (avg_latency / 2.0, max 1.0)
    - impact_penalty: if impacted by root, apply additional deduction
    """
    svc_metrics = metrics_dict.get(service_name, {})
    error_rate = svc_metrics.get("error_rate", 0.0)
    latency = svc_metrics.get("avg_latency", 0.0)
    
    # Normalize latency: 2.0s is considered 'saturated'
    latency_penalty = min(1.0, latency / 2.0)
    
    # Base health from metrics (0 to 1 scale)
    base_health = 1.0 - (error_rate * 0.7) - (latency_penalty * 0.3)
    
    # Structural penalties (Maturity Phase requirement)
    impact_penalty = 0.0
    if is_root:
        impact_penalty = 0.2
    elif level == 1:
        impact_penalty = 0.1
    elif level >= 2:
        impact_penalty = 0.05
        
    final_health = max(0.0, base_health - impact_penalty)
    # Return as 0-100 for dashboard visibility
    return float(final_health * 100.0)

# ─── Initial State & Dependency Graph ──────────────────────────────────────────
dg = DependencyGraph()


def resolve_root_cause(anomalous_services, anomalies, metrics_dict):
    """
    Intelligent RCA selection:
    1. Lowest health score
    2. Dependency-aware (impact count)
    3. Impact-weighted
    """
    if not anomalous_services:
        return None

    scores = {}
    impact_counts = {}
    
    for service in anomalous_services:
        # 1. Health Score (Metric-based)
        # We don't know root/level yet so we pass False/0 to get metric-only health
        h = calculate_health_score(service, metrics_dict, False, 0)
        
        # 2. Dependency Impact (Topology-aware)
        impacted_levels = dg.get_impact_levels(service)
        other_anomalous_impacted = [
            s for s in impacted_levels.keys()
            if s in anomalous_services and s != service
        ]
        
        scores[service] = h
        impact_counts[service] = len(other_anomalous_impacted)
    
    # Sort by:
    # - Impact count (desc) -> primary: explains most failures
    # - Health score (asc)  -> secondary: most broken service
    sorted_candidates = sorted(
        anomalous_services,
        key=lambda s: (impact_counts[s], -scores[s]),
        reverse=True
    )
    
    return sorted_candidates[0]

# ─── State ────────────────────────────────────────────────────────────────────
incident_active: bool = False
incident_id: Optional[str] = None
incident_start_time: float = 0.0
current_root_cause: Optional[str] = None
# Stability window — counter-gated (prevents oscillation)
last_candidate: Optional[str] = None
candidate_stability_counter: int = 0
# Resolution state
no_anomaly_counter: int = 0
# Cooldown — prevents flapping after resolution
cooldown_until: float = 0.0
severity: str = "MEDIUM"
confidence: float = 0.0
impacted_services_list: list = []
# Last collected metrics snapshot — shared with /incident-impact for real health scores
_last_metrics: dict = {}

# ─── FastAPI Application ──────────────────────────────────────────────────────
app = FastAPI(title="AI-RCA Unified Engine & API")

def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

@app.get("/health")
def health():
    return {"status": "ok", "engine_active": True}

@app.get("/dependency-graph")
def get_graph():
    return dg.get_dependencies()

@app.post("/reload-graph")
def reload_graph():
    dg.reload()
    return {"status": "success", "graph": dg.get_dependencies()}

@app.get("/incident-impact")
def get_impact():
    impact_levels = dg.get_impact_levels(current_root_cause) if current_root_cause else {}
    
    # Calculate real health for all services using the last collected metrics snapshot
    service_health = {}
    for s in dg.get_dependencies().keys():
        is_root = (s == current_root_cause)
        lvl = impact_levels.get(s, -1)
        service_health[s] = round(calculate_health_score(s, _last_metrics, is_root, lvl), 1)
    
    return {
        "incident_active": incident_active,
        "incident_id": incident_id,
        "root_cause": current_root_cause,
        "impacted_services": impacted_services_list,
        "impact_levels": impact_levels,
        "severity": severity,
        "confidence": confidence,
        "service_health": service_health
    }

@app.get("/incidents")
def get_incidents():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM incidents ORDER BY start_time DESC")
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows

@app.get("/incidents/{inc_id}")
def get_incident(inc_id: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM incidents WHERE id = ?", (inc_id,))
    row = cursor.fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Incident '{inc_id}' not found")
    return dict(row)

# ─── Analysis Loop ────────────────────────────────────────────────────────────
def run_analysis_loop():
    global incident_active, incident_id, incident_start_time, current_root_cause
    global no_anomaly_counter, severity, confidence, impacted_services_list
    global last_candidate, candidate_stability_counter, cooldown_until
    global _last_metrics
    
    print("🚀 Unified RCA Engine Background Analysis Started...")
    init_db()
    
    while True:
        try:
            metrics = collect_all_metrics()
            anomalies = detect_anomalies(metrics)
            _last_metrics = metrics  # keep snapshot for /incident-impact

            # Collect all services currently showing anomalies
            anomalous_services = [
                s for s, v in anomalies.items() if v["anomaly"]
            ]
            
            # Update anomaly state and health per service for dashboard
            impact_levels = {}
            if incident_active and current_root_cause:
                impact_levels = dg.get_impact_levels(current_root_cause)

            for service_name in dg.get_dependencies().keys():
                is_anomalous = service_name in anomalous_services
                rca_service_anomaly_state.labels(service=service_name).set(
                    1.0 if is_anomalous else 0.0
                )
                
                # Calculate health score
                is_root = (service_name == current_root_cause)
                level = impact_levels.get(service_name, -1)
                
                health = calculate_health_score(service_name, metrics, is_root, level)
                rca_service_health_score.labels(service=service_name).set(health)

            if anomalous_services:
                no_anomaly_counter = 0

                # ── Topology-aware root cause candidate ───────────────────────────────
                root_candidate: Optional[str] = resolve_root_cause(anomalous_services, anomalies, metrics)

                # ── Stability Window (counter-gated) ─────────────────────────────────
                # Only lock a root cause once the same candidate is seen N times in a row.
                # This prevents oscillation during noisy anomaly bursts.
                if root_candidate == last_candidate:
                    candidate_stability_counter += 1
                else:
                    candidate_stability_counter = 1
                    last_candidate = root_candidate

                confirmed_root: Optional[str] = None
                if candidate_stability_counter >= STABILITY_WINDOW:
                    if root_candidate != current_root_cause:
                        print(f"✅ Root candidate '{root_candidate}' stabilized after {STABILITY_WINDOW} cycles")
                    confirmed_root = root_candidate
                else:
                    if root_candidate:
                        print(f"⏳ Waiting for stability: '{root_candidate}' ({candidate_stability_counter}/{STABILITY_WINDOW})")
                    confirmed_root = current_root_cause  # hold previous until stable

                # ── New Incident ── (also gated by cooldown) ──────────────────────────
                in_cooldown = time.time() < cooldown_until
                if not incident_active and confirmed_root and in_cooldown:
                    print(f"❄️ Anomaly detected but engine is in COOLDOWN until {datetime.fromtimestamp(cooldown_until).strftime('%H:%M:%S')}")

                if not incident_active and confirmed_root and not in_cooldown:
                    incident_active = True
                    incident_id = f"INC-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
                    incident_start_time = time.time()
                    current_root_cause = confirmed_root

                    # ── Prometheus: incident started ──
                    if current_root_cause:
                        rca_incident_active.labels(root_cause=current_root_cause).set(1.0)
                        # Use transitive impact levels from DependencyGraph
                        impact_levels = dg.get_impact_levels(current_root_cause)
                        impacted_services_list = list(impact_levels.keys())
                        rca_incident_blast_radius.set(float(len(impacted_services_list)))
                        
                        # Update per-service impact state (Level + 1)
                        # 0.0 = No impact, 1.0 = Root Cause, 2.0 = Direct, 3.0 = Indirect
                        for s in dg.get_dependencies().keys():
                            state = 0.0
                            if s in impact_levels:
                                state = float(impact_levels[s] + 1)
                            rca_service_impact_state.labels(service=s).set(state)
                        
                    rca_total_incidents.inc()
                    if current_root_cause:
                        rca_root_cause_total.labels(service=current_root_cause).inc()

                    # Persist Start to SQLite
                    save_incident_start(incident_id, current_root_cause, severity, confidence, len(anomalous_services))

                    print(f"\n🚨 INCIDENT STARTED [{incident_id}]")
                    print(f"   Root Cause : {current_root_cause}")
                    print(f"   Anomalies  : {', '.join(anomalous_services)}")

                # ── Ongoing Incident ──────────────────────────────────────────────────
                elif incident_active and confirmed_root:
                    current_time: float = time.time()
                    duration: int = int(current_time - incident_start_time)

                    if confirmed_root != current_root_cause:
                        print(f"\n⚠  ROOT CAUSE SHIFT → {confirmed_root}")
                        current_root_cause = confirmed_root

                    # Severity based on elapsed time
                    if duration > CRITICAL_TIME:
                        severity = "CRITICAL"
                    elif duration > ESCALATION_TIME:
                        severity = "HIGH"
                    else:
                        severity = "MEDIUM"

                    base_score = anomalies[current_root_cause]["score"]
                    impacted = len(anomalous_services)

                    # Dynamic confidence
                    impact_factor: float = float(impacted) / 3.0
                    if impact_factor > 1.0:
                        impact_factor = 1.0
                        
                    raw_conf: float = (float(base_score) * 0.6) + (impact_factor * 0.4)
                    if raw_conf > 1.0:
                        raw_conf = 1.0
                        
                    confidence = round(raw_conf, 2)

                    # ── Prometheus: update live metrics ──
                    rca_incident_active.clear()
                    if current_root_cause:
                        rca_incident_active.labels(root_cause=current_root_cause).set(1.0)
                        
                        # Update transitive metrics
                        impact_levels = dg.get_impact_levels(current_root_cause)
                        impacted_services_list = list(impact_levels.keys())
                        rca_incident_blast_radius.set(float(len(impacted_services_list)))
                        
                        for s in dg.get_dependencies().keys():
                            state = 0.0
                            if s in impact_levels:
                                state = float(impact_levels[s] + 1)
                            rca_service_impact_state.labels(service=s).set(state)
                    
                    rca_incident_severity.set(severity_to_number(severity))
                    rca_incident_confidence.set(confidence)

                    print(f"\n⏳ INCIDENT ACTIVE [{incident_id}] ({duration}s)")
                    print(f"   Root Cause : {current_root_cause}")
                    print(f"   Severity   : {severity}")
                    print(f"   Confidence : {confidence}")
                    print(f"   Anomalies  : {', '.join(anomalous_services)}")

            # ── No Anomalies ──────────────────────────────────────────────────────────
            else:
                if incident_active:
                    no_anomaly_counter = no_anomaly_counter + 1

                    if no_anomaly_counter >= RESOLUTION_THRESHOLD:
                        end_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        current_time: float = time.time()
                        duration: int = int(current_time - incident_start_time)

                        save_incident_end(incident_id)

                        print(f"\n✅ INCIDENT RESOLVED [{incident_id}]")
                        print(f"   Final Root Cause : {current_root_cause}")
                        print(f"   Total Duration   : {duration}s\n")

                        # ── Prometheus: incident resolved ──
                        rca_incident_active.clear()
                        rca_incident_blast_radius.set(0.0)
                        rca_incident_severity.set(0.0)
                        rca_incident_confidence.set(0.0)
                        rca_service_impact_state.clear()

                        # ── Cooldown: prevent flapping ────────────────────────────────
                        cooldown_until = time.time() + COOLDOWN_TIME
                        print(f"   Cooldown until: {datetime.fromtimestamp(cooldown_until).strftime('%H:%M:%S')}")

                        # Reset all state
                        incident_active = False
                        incident_id = None
                        incident_start_time = 0.0
                        current_root_cause = None
                        last_candidate = None
                        candidate_stability_counter = 0
                        no_anomaly_counter = 0
                        impacted_services_list = []
                        severity = "MEDIUM"
                        confidence = 0.0
                else:
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    impacted_services_list = []
                    print(f"[{timestamp}] ✅ All systems normal")

        except Exception as e:
            print(f"❌ Analysis Error: {e}")

        time.sleep(5)

if __name__ == "__main__":
    import uvicorn
    
    # Start Prometheus on 9100
    start_http_server(9100)
    print("📊 Prometheus metrics exposed on http://localhost:9100")

    # Start Analysis Engine in Background
    engine_thread = threading.Thread(target=run_analysis_loop, daemon=True)
    engine_thread.start()
    
    # Start API on 9000
    print("🌐 Unified API starting on http://localhost:9000")
    uvicorn.run(app, host="0.0.0.0", port=9000)
