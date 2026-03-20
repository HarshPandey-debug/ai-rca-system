# Architecture Diagram

```mermaid
flowchart LR

  subgraph traffic["🌐 Traffic"]
    LG["Load Generator\n/traffic_generator.py"]
  end

  subgraph services["📦 Microservices — Docker rca-net"]
    direction TB
    GW["gateway-service\n:8000"]
    US["user-service\n:8001"]
    PS["payment-service\n:8002"]
    GW --> US
    GW --> PS
  end

  subgraph observability["📊 Observability Stack"]
    direction TB
    PROM["Prometheus\n:9090"]
    AM["Alertmanager\n:9093"]
    GF["Grafana\n:3000\nauto-provisioned"]
    PROM -->|"fires alerts"| AM
    PROM -->|"dashboards"| GF
  end

  subgraph rca["🧠 RCA Engine — :9000/:9100"]
    direction TB
    RCAAPI["FastAPI\n/incident-impact\n/dependency-graph"]
    RCACORE["Analysis Loop\nIsolation Forest\nDependency Graph BFS\nHealth Scoring"]
    DB[("SQLite\nincidents.db")]
    RCAAPI --- RCACORE
    RCACORE --> DB
  end

  SLACK["💬 Slack\nWebhook"]

  LG --> GW
  GW --> PROM
  US --> PROM
  PS --> PROM

  RCACORE -->|"scrapes /metrics"| PROM
  RCACORE -->|"exposes :9100"| PROM

  AM -->|"POST webhook"| SLACK

  style traffic fill:#1a1f2e,color:#fff,stroke:#3d5a80
  style services fill:#0d2137,color:#fff,stroke:#1e6091
  style observability fill:#1a2e1a,color:#fff,stroke:#2d6a2d
  style rca fill:#2e1a1a,color:#fff,stroke:#8b2020
```

## Data Flow Summary

| Step | Action |
|------|--------|
| 1 | Traffic hits `gateway-service` which fans out to `user-service` and `payment-service` |
| 2 | All services expose Prometheus `/metrics` endpoints |
| 3 | RCA Engine scrapes all `/metrics` every 5 seconds |
| 4 | `Isolation Forest` scores each service for anomaly likelihood |
| 5 | If anomalies detected → BFS on dependency graph identifies root cause |
| 6 | Health scores calculated; Prometheus metrics exported on `:9100` |
| 7 | Prometheus scrapes RCA Engine metrics and evaluates alert rules |
| 8 | Alertmanager fires Slack notification |
| 9 | Grafana visualizes real-time incident state, blast radius, and health scores |

## Ports Reference

| Service | Port | Description |
|---------|------|-------------|
| gateway-service | 8000 | Entry microservice + /metrics |
| user-service | 8001 | Downstream + /metrics |
| payment-service | 8002 | Downstream + /metrics |
| rca-engine | 9000 | FastAPI (REST API) |
| rca-engine | 9100 | Prometheus metrics export |
| prometheus | 9090 | Time-series DB + query |
| alertmanager | 9093 | Alert routing |
| grafana | 3000 | Dashboard UI |
