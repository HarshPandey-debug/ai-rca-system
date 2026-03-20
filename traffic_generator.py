import requests
import time
import random
import os

GATEWAY_URL = os.getenv("GATEWAY_URL", "http://gateway-service:8000/checkout/{}")

def generate_traffic():
    print("Traffic Generator Started...")
    while True:
        user_id = random.randint(1, 50)

        try:
            response = requests.get(GATEWAY_URL.format(user_id), timeout=5)
            print(f"User {user_id} - Status {response.status_code}")
        except Exception as e:
            print("Request failed:", e)

        # control traffic rate here
        time.sleep(0.5)

if __name__ == "__main__":
    generate_traffic()
