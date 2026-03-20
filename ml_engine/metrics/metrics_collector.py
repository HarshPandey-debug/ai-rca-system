import requests
import os

SERVICES = {
    "gateway-service":  os.getenv("GATEWAY_METRICS_URL",  "http://gateway-service:8000/metrics"),
    "user-service":     os.getenv("USER_METRICS_URL",     "http://user-service:8001/metrics"),
    "payment-service":  os.getenv("PAYMENT_METRICS_URL",  "http://payment-service:8002/metrics"),
}

# Track previous totals for delta calculation
_previous = {}


def _parse_prometheus_text(text):
    """Parse raw Prometheus text into numeric counters."""
    request_count = 0.0
    error_count = 0.0
    latency_sum = 0.0
    latency_count = 0.0

    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("#") or not line:
            continue
        try:
            if "http_requests_total" in line and 'status="200"' in line:
                request_count += float(line.split()[-1])
            elif "http_requests_total" in line and 'status="500"' in line:
                error_count += float(line.split()[-1])
            elif "http_request_latency_seconds_sum" in line:
                latency_sum = float(line.split()[-1])
            elif "http_request_latency_seconds_count" in line:
                latency_count = float(line.split()[-1])
        except (ValueError, IndexError):
            continue

    avg_latency = latency_sum / latency_count if latency_count > 0 else 0.0
    return request_count, error_count, avg_latency


def collect_all_metrics():
    """
    Returns parsed metrics per service:
    {
        "service-name": {
            "requests_per_interval": float,
            "errors_per_interval": float,
            "error_rate": float,
            "avg_latency": float
        },
        ...
    }
    """
    global _previous
    metrics_data = {}

    for service_name, url in SERVICES.items():
        try:
            response = requests.get(url, timeout=2)
            raw_text = response.text if response.status_code == 200 else ""
        except Exception as e:
            print(f"❌ Connection error fetching metrics from {service_name}: {e}")
            raw_text = ""

        req_total, err_total, avg_latency = _parse_prometheus_text(raw_text)

        if service_name not in _previous:
            # First reading — no interval delta yet, store zeros
            _previous[service_name] = (req_total, err_total)
            metrics_data[service_name] = {
                "requests_per_interval": 0.0,
                "errors_per_interval": 0.0,
                "error_rate": 0.0,
                "avg_latency": avg_latency
            }
            continue

        prev_req, prev_err = _previous[service_name]
        req_interval = max(req_total - prev_req, 0.0)
        err_interval = max(err_total - prev_err, 0.0)
        error_rate = err_interval / req_interval if req_interval > 0 else 0.0

        _previous[service_name] = (req_total, err_total)

        metrics_data[service_name] = {
            "requests_per_interval": req_interval,
            "errors_per_interval": err_interval,
            "error_rate": error_rate,
            "avg_latency": avg_latency
        }

    return metrics_data
