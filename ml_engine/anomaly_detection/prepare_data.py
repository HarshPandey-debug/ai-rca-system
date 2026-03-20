import pandas as pd
import numpy as np

INPUT_FILE = "../../scripts/metrics_data.csv"
OUTPUT_FILE = "processed_metrics.csv"

def prepare_data():
    df = pd.read_csv(INPUT_FILE)

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp")

    df["requests_per_interval"] = df["request_count"].diff()
    df["errors_per_interval"] = df["error_count"].diff()

    df.fillna(0, inplace=True)

    # Safe error rate calculation
    df["error_rate"] = df.apply(
        lambda row: (
            row["errors_per_interval"] / row["requests_per_interval"]
            if row["requests_per_interval"] > 0 else 0
        ),
        axis=1
    )

    # Safety cleaning
    df.replace([np.inf, -np.inf], np.nan, inplace=True)
    df.fillna(0, inplace=True)

    processed_df = df[[
        "timestamp",
        "requests_per_interval",
        "errors_per_interval",
        "error_rate",
        "avg_latency"
    ]]

    processed_df.to_csv(OUTPUT_FILE, index=False)

    print("Processed data cleaned and saved.")

if __name__ == "__main__":
    prepare_data()
