import pandas as pd
import pickle
import numpy as np

MODEL_PATH = "../anomaly_detection/anomaly_pipeline.pkl"

# Load trained pipeline (Scaler + IsolationForest)
with open(MODEL_PATH, "rb") as f:
    pipeline = pickle.load(f)


def detect_anomalies(service_metrics: dict):
    """
    service_metrics format:
    {
        "gateway-service": {features...},
        "user-service": {features...},
        "payment-service": {features...}
    }
    """

    anomaly_results = {}

    for service, metrics in service_metrics.items():

        # Skip detection if no traffic
        if metrics["requests_per_interval"] == 0:
            anomaly_results[service] = {
                "anomaly": False,
                "metrics": metrics
            }
            continue


        # Convert to DataFrame
        features = pd.DataFrame([metrics])

        # Safety cleaning
        features.replace([np.inf, -np.inf], np.nan, inplace=True)
        features.fillna(0, inplace=True)

        try:
            prediction = pipeline.predict(features)[0]
            anomaly = True if prediction == -1 else False

            anomaly_results[service] = {
                "anomaly": anomaly,
                "metrics": metrics
            }

        except Exception as e:
            print(f"Error detecting anomaly for {service}: {e}")

    return anomaly_results
