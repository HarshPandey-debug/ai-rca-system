import os
import pickle
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "anomaly_pipeline.pkl")

with open(MODEL_PATH, "rb") as f:
    model = pickle.load(f)

FEATURE_COLUMNS = [
    "requests_per_interval",
    "errors_per_interval",
    "error_rate",
    "avg_latency",
]


def detect_anomalies(metrics_dict):
    """
    metrics_dict format:
    {
        "gateway-service": {
            "requests_per_interval": float,
            "errors_per_interval": float,
            "error_rate": float,
            "avg_latency": float
        },
        ...
    }
    Returns:
    {
        "gateway-service": {"anomaly": bool, "score": float},
        ...
    }
    """
    results = {}

    for service, metrics in metrics_dict.items():
        feature_df = pd.DataFrame([{
            "requests_per_interval": metrics.get("requests_per_interval", 0.0),
            "errors_per_interval": metrics.get("errors_per_interval", 0.0),
            "error_rate": metrics.get("error_rate", 0.0),
            "avg_latency": metrics.get("avg_latency", 0.0),
        }])

        score = model.decision_function(feature_df)[0]
        anomaly_flag = model.predict(feature_df)[0] == -1

        results[service] = {
            "anomaly": bool(anomaly_flag),
            "score": abs(float(score))
        }

    return results
