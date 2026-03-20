<div align="center">
  <h1>🤖 AI-Powered Root Cause Analysis (RCA) System</h1>
  <p><i>A cutting-edge, autonomous platform for detecting and resolving microservice failures using machine learning and topology-aware analysis.</i></p>

  [![Architecture](https://img.shields.io/badge/Architecture-Topology--Aware-blue)](#-architecture-overview)
  [![Status](https://img.shields.io/badge/Status-Production--Ready-green)](#)
  [![License](https://img.shields.io/badge/License-MIT-purple)](#)
  [![Stack](https://img.shields.io/badge/Stack-Python%20%7C%20FastAPI%20%7C%20Prometheus%20%7C%20Grafana-orange)](#)
</div>

<br />

The **AI-RCA System** acts as a fully automated Site Reliability Engineer (SRE), constantly monitoring a microservices ecosystem. It detects anomalies in real-time and traces cascading failures through the dependency graph to pinpoint the objective root cause of complex outages—eliminating alert fatigue and minimizing downtime.

---

## 📖 Table of Contents

- [Core Capabilities](#-core-capabilities)
- [Architecture Overview](#-architecture-overview)
  - [1. Root Cause Engine](#1-root-cause-engine-ml-engine)
  - [2. Microservices Application](#2-microservices-ecosystem)
  - [3. Observability & Monitoring](#3-observability--alerting-stack)
- [System Logic & Lifecycle](#-incident-lifecycle--ai-logic)
- [Deployment & Setup](#-deployment--setup)
- [System Configuration](#-system-configuration)
- [API Reference](#-api-reference)
- [Observability Intelligence](#-dashboard-intelligence)
- [Project Structure](#-project-structure)

---

## ✨ Core Capabilities

- **Real-Time Anomaly Detection**: Statistical ML pipelines autonomously identify performance deviations (like latency spikes and error rate jumps).
- **Topology-Aware RCA**: Uses a built-in `DependencyGraph` to correlate cross-service anomalies. Instead of seeing 10 alarms for 1 broken service, it points to the single failing dependency.
- **Flap Prevention & Cooldown Logic**:
  - **Stability Window**: anomalies must endure `N` consecutive cycles before causing a pager alert.
  - **Cooldown Period**: suppresses noisy, repetitive events immediately after an incident resolves.
- **Dynamic Blast Radius Analysis**: Tracks exactly which services are impacted down the chain by the root cause and maps "Health Scores" (0-100) dynamically.
- **Intelligent Alerting**: Real-time integration with Alertmanager and Slack, complete with dynamic severity escalation over time.
- **Historical Analysis**: SQLite-backed persistent datastore tracks start times, end times, impact vectors, and confidence metrics over the life of every incident.

---

## 🏗 Architecture Overview

The platform uses a hardened docker networking space (`rca-net`) and acts on three primary tiers:

### 1. Root Cause Engine (ML Engine)
The brain of the system, running on **FastAPI** (`root_cause_engine.py`). It:
- Iterates continuously over `/metrics` endpoints in the microservices cluster.
- Executes real-time anomaly detection against multi-variate metrics.
- Uses strict Candidate Selection logic combining **Health Score** (a penalty formula calculated via `error_rate` and `avg_latency`) and **Impact Counts** mapped from the dependency graph.
- Exposes real-time API routes (port `9000`) and custom RCA metrics on port `9100`.

### 2. Microservices Ecosystem
A simulated sandbox of dependent services built with Python:
- **Gateway Service** (`:8000`): Ingress routing and request orchestration.
- **User Service** (`:8001` - internalized): Identity management.
- **Payment Service** (`:8002` - internalized): Transaction processing.
- *(A continuous Traffic Generator pushes synthetic load against the Gateway to simulate live environments).*

### 3. Observability & Alerting Stack
- **Prometheus** (`:9090`): The central metrics aggregator scraping the ecosystem at 5-second intervals.
- **Grafana** (`:3000`): Pre-provisioned dashboards highlighting system health, incident severity, topological blast radius, and RCA ML confidence limits.
- **Alertmanager** (`:9093`): Evaluates prometheus rules (`alert_rules.yml`), firing off Critical/High severity incidents to Slack webhooks based on internal RCA variables.

---

## 🧠 Incident Lifecycle & AI Logic

The Root Cause Engine handles the full lifecycle of an anomaly without human intervention:

1. **Detection**: Metrics are scanned; services violating historical latency/error bounds are flagged as anomalies.
2. **Candidate Selection**: The `resolve_root_cause()` algorithm evaluates:
   * **Impact Count**: How many dependent services are simultaneously anomalous?
   * **Health Score**: Which service shows the starkest metric degradation?
3. **Stability Window**: The top candidate is placed in a stability counter. The candidate must hold its position as the root cause for `X` cycles before an incident is legally opened.
4. **Active Incident**: An incident ID (e.g., `INC-2026...`) is generated and written to SQLite. Alerting metrics (`rca_incident_active`, `rca_incident_blast_radius`) are populated.
5. **Escalation**: As time passes without resolution, the engine artificially raises incident severity (`MEDIUM` -> `HIGH` -> `CRITICAL`), generating downstream alarms. Confidence scores fluctuate based on the anomaly score and impact factor.
6. **Resolution & Cooldown**: Once anomalies abate for `Y` cycles, the incident is closed, and the whole engine enters a mandatory cooldown period to prevent alerting flap.

---

## 🚀 Deployment & Setup

### Prerequisites
- Docker & Docker Compose v2+
- Python 3.10+ (for local, non-container development)

### One-Command Start
1. **Prepare Environment**:
   ```bash
   cp .env.example .env
   # Update the file to include valid Webhook URLs if alerting is desired
   ```
2. **Spin Up**:
   ```bash
   docker-compose up -d --build
   ```
3. **Access Control Hub**:
   - **Grafana**: [http://localhost:3000](http://localhost:3000) (User/Pass: `admin` / `admin123`)
   - **RCA Engine API**: [http://localhost:9000/docs](http://localhost:9000/docs)
   - **Prometheus UI**: [http://localhost:9090](http://localhost:9090)
   - **Alertmanager**: [http://localhost:9093](http://localhost:9093)
   - **Gateway Service (API)**: [http://localhost:8000](http://localhost:8000)

---

## ⚙️ System Configuration

The RCA engine supports precise behavioral tuning via Environment Variables (`.env`):

| Variable | Description | Default |
|----------|-------------|---------|
| `RCA_STABILITY_WINDOW` | Cycles `N` an anomaly must persist to log an incident. | `2` |
| `RCA_RESOLUTION_THRESHOLD`| Clean cycles required to mark an incident "Resolved". | `3` |
| `RCA_ESCALATION_TIME` | Seconds before a Medium incident escalates to High severity. | `60` |
| `RCA_CRITICAL_TIME` | Seconds before a High incident escalates to Critical severity. | `180` |
| `RCA_COOLDOWN_TIME` | Seconds of silence mandated instantly following resolution. | `10` |

---

## 📡 API Reference

The Root Cause Engine provides a rich set of REST endpoints directly tracking the active machine-state. (Docs accessible live via `/docs`).

- `GET /health` – Returns RCA Engine liveness state.
- `GET /dependency-graph` – Full map of configured service topologies.
- `POST /reload-graph` – Hot-swaps the dependency model if architectures change.
- `GET /incident-impact` – Real-time breakdown of current incidents, listing exact Root Cause, Transitive Service Impacts, severity bounds, and ML-Confidence levels.
- `GET /incidents` – Reads from the SQLite log retrieving massive historical data dumps.
- `GET /incidents/{incident_id}` – Specific metadata querying for postmortems.

---

## 📊 Dashboard Intelligence

The pre-provisioned Grafana configuration isn't just a generic time-series graph. It offers profound situational awareness:

- **Incident Status Head-up Display**: Instant binary indicator (Active/Clear).
- **Target Reticle**: The exact single point of failure (Root Cause Service).
- **Topological Impact Mapping**: Clear visualization distinguishing the *Root Cause* from mere *Victims*.
- **Live Health Metrics**: "Health Score" gauges (0-100) dynamically factoring in both native anomaly issues and the transitive penalty of sitting beneath a failing dependency.
- **Diagnostic Confidence**: ML percentage evaluating the likely accuracy of the diagnosis.

---

## 📂 Project Structure

```text
ai-rca-system/
│
├── ml_engine/                # The RCA AI Brain
│   ├── anomaly_detection/    # ML models and anomaly pipelines
│   ├── metrics/              # Scraping logic handling prometheus client
│   └── root_cause/           # Core execution loop, state machine, sqlite store, and Topology graph
│
├── services/                 # Simulated Microservices Ecosytem
│   ├── gateway-service/      # Ingress logic
│   ├── payment-service/      # Upstream microservice
│   └── user-service/         # Upstream microservice
│
├── monitoring/               # The Observability stack rules
│   ├── alertmanager.yml      # Slack webhook and route configuration
│   ├── alert_rules.yml       # Severity escalation PromQL definitions
│   └── prometheus.yml        # Scraping targets configuration
│
├── grafana-provisioning/     # IaC Grafana dashboards mapping AI metrics
├── scripts/                  # Bootstrapping utilities
├── docker-compose.yml        # Main orchestrator topology
├── traffic_generator.py      # Background noise load-agent
└── README.md                 # Project Documentation
```

---
<p align="center"><i>Engineered with precision for absolute microservice resilience.</i></p>
