# Architecture Specification - AI RCA System

This document describes the high-level architecture and internal logic of the AI Root Cause Analysis (RCA) system.

## System Overview

The AI RCA system is designed to detect, analyze, and root-cause incidents in a microservices environment using machine learning and topology-aware analysis.

```mermaid
graph TD
    TG[Traffic Generator] --> GS[Gateway Service]
    GS --> US[User Service]
    GS --> PS[Payment Service]
    
    GS -.-> RE[RCA Engine]
    US -.-> RE
    PS -.-> RE
    
    RE --> DB[(SQLite Incidents)]
    RE --> PR[Prometheus]
    PR --> GR[Grafana]
    RE --> SL[Slack Alerts]
```

## Core Components

### 1. Root Cause Engine (FastAPI)
- **Metrics Collection**: Periodically scrapes `/metrics` from all registered microservices.
- **Anomaly Detection**: Uses statistical and ML-based methods to identify performance deviations (latency spikes, error rate increases).
- **Topology-Aware RCA**: Uses a `DependencyGraph` to correlate anomalies based on service relationships.
- **Stability & Cooldown**: Implements a stability window to prevent flapping and a cooldown period to avoid alert fatigue.
- **Unified API**: Exposes real-time dependency, impact, and historical incident data.

### 2. Microservices
- **Gateway Service**: Routing and orchestration.
- **User Service**: Identity management.
- **Payment Service**: Transaction processing.
- All services expose Prometheus-compatible metrics.

### 3. Monitoring Stack
- **Prometheus**: Aggregates metrics from the RCA engine and microservices.
- **Grafana**: Visualizes system health, incident status, and RCA intelligence via an auto-provisioned dashboard.
- **Alertmanager**: Handles alerting logic based on Prometheus rules.

## RCA Logic Flow

1. **Detection**: The engine identifies one or more anomalous services based on metrics.
2. **Candidate Selection**: The `resolve_root_cause` function evaluates anomalous services based on:
   - **Impact Count**: How many other anomalous services depend on this service?
   - **Health Score**: Which service has the most severe performance degradation?
3. **Stability Window**: The candidate must remain the primary suspect for `N` (configurable) consecutive cycles before an incident is created.
4. **Impact Mapping**: Once a root cause is confirmed, the engine transitively maps the impact across the dependency graph.
5. **Incident Lifecycle**:
   - **Start**: Incident record created (SQLite), Slack notification sent, Prometheus metrics updated.
   - **Update**: Severity escalates over time (Medium -> High -> Critical); confidence scores updated.
   - **Resolution**: Incident resolved after `M` clean readings; entering cooldown.

## Data Schema

The system uses a lightweight SQLite database for incident history:
- `incidents`: `id`, `start_time`, `end_time`, `root_cause`, `severity`, `confidence`, `anomalies_count`.
- `metrics_history`: (Future) High-fidelity metric snapshots for post-mortem analysis.
