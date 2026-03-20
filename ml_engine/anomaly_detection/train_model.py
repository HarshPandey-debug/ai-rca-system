import pandas as pd
import pickle
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

DATA_FILE = "processed_metrics.csv"

def train_model():
    df = pd.read_csv(DATA_FILE)

    features = df[[
        "requests_per_interval",
        "errors_per_interval",
        "error_rate",
        "avg_latency"
    ]]

    # 🔥 CRITICAL FIX
    features.replace([np.inf, -np.inf], np.nan, inplace=True)
    features.fillna(0, inplace=True)

    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("model", IsolationForest(contamination=0.05, random_state=42))
    ])

    pipeline.fit(features)

    df["anomaly"] = pipeline.predict(features)

    df.to_csv("anomaly_results.csv", index=False)

    with open("anomaly_pipeline.pkl", "wb") as f:
        pickle.dump(pipeline, f)

    print("Model + Scaler pipeline saved successfully.")

if __name__ == "__main__":
    train_model()
