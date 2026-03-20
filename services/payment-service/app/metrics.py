from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from fastapi import Response

# Standardized metrics with labels
HTTP_REQUESTS = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["service", "endpoint", "status"]
)

HTTP_REQUEST_LATENCY = Histogram(
    "http_request_latency_seconds",
    "HTTP request latency",
    ["service", "endpoint"]
)

SERVICE_LATENCY = Gauge(
    "service_latency_seconds",
    "Current average latency",
    ["service"]
)

SERVICE_ERROR_RATE = Gauge(
    "service_error_rate",
    "Current error rate",
    ["service"]
)

def metrics_endpoint():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
