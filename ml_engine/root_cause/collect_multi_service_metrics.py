import requests
import time
import pandas as pd
import numpy as np

SERVICES = {
    "gateway-service": "http://localhost:8000/metrics",
    "user-service": "http://localhost:8001/metrics",
    "payment-service": "http://localhost:8002/metrics"
}

previous_data = {}

def parse_metrics(text, service_name):
    lines = text.split("\n")

    request_count = 0
    error_count = 0
    latency_sum = 0
    latency_count = 0

    for line in lines:
        if "http_requests_total" in line and f'service="{service_name}"' in line:
            if 'status="200"' in line:
                request_count += float(line.split()[-1])
            if 'status="500"' in line:
                error_count += float(line.split()[-1])

        if "http_request_latency_seconds_sum" in line and f'service="{service_name}"' in line:
            latency_sum = float(line.split()[-1])

        if "http_request_latency_seconds_count" in line and f'service="{service_name}"' in line:
            latency_count = float(line.split()[-1])

    avg_latency = latency_sum / latency_count if latency_count > 0 else 0

    return request_count, error_count, avg_latency


def collect_once():
    service_metrics = {}

    for service, url in SERVICES.items():
        try:
            response = requests.get(url)
            data = response.text

            request_count, error_count, avg_latency = parse_metrics(data, service)

            if service in previous_data:
                requests_interval = max(request_count - previous_data[service]["requests"], 0)
                errors_interval = max(error_count - previous_data[service]["errors"], 0)

                error_rate = errors_interval / requests_interval if requests_interval > 0 else 0

                service_metrics[service] = {
                    "requests_per_interval": requests_interval,
                    "errors_per_interval": errors_interval,
                    "error_rate": error_rate,
                    "avg_latency": avg_latency
                }

            previous_data[service] = {
                "requests": request_count,
                "errors": error_count
            }

        except Exception as e:
            print(f"Error collecting from {service}: {e}")

    return service_metrics
