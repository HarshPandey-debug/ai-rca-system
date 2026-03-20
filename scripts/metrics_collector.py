import requests
import time
import pandas as pd
from datetime import datetime

BASE_URL = "http://localhost:8001/metrics"
OUTPUT_FILE = "metrics_data.csv"

def parse_metrics(text):
    lines = text.split("\n")

    request_count = 0
    error_count = 0
    latency_sum = 0
    latency_count = 0

    for line in lines:
        if "http_request_total" in line and 'http_status="200"' in line:
            request_count += float(line.split()[-1])

        if "http_request_total" in line and 'http_status="500"' in line:
            error_count += float(line.split()[-1])

        if "http_request_duration_seconds_sum" in line:
            latency_sum = float(line.split()[-1])

        if "http_request_duration_seconds_count" in line:
            latency_count = float(line.split()[-1])

    avg_latency = latency_sum / latency_count if latency_count > 0 else 0

    return request_count, error_count, avg_latency

def collect_metrics():
    try:
        response = requests.get(BASE_URL)
        data = response.text

        request_count, error_count, avg_latency = parse_metrics(data)

        return {
            "timestamp": datetime.now(),
            "request_count": request_count,
            "error_count": error_count,
            "avg_latency": avg_latency
        }

    except Exception as e:
        print("Error collecting metrics:", e)
        return None

def run_collector():
    print("Starting metrics collector...")

    while True:
        record = collect_metrics()

        if record:
            df = pd.DataFrame([record])
            df.to_csv(OUTPUT_FILE, mode='a', header=not pd.io.common.file_exists(OUTPUT_FILE), index=False)
            print(record)

        time.sleep(5)  # collect every 5 seconds

if __name__ == "__main__":
    run_collector()
