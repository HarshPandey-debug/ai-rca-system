from prometheus_client import Counter, Histogram, Gauge

# Standardized metrics — consistent with gateway-service and payment-service
# Metric names MUST match what metrics_collector.py parses
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP Requests",
    ["service", "endpoint", "status"]
)

REQUEST_LATENCY = Histogram(
    "http_request_latency_seconds",
    "HTTP Request Latency",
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