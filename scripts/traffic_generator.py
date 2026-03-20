import requests
import random
import time
import os

BASE_URL = os.getenv("USER_SERVICE_URL", "http://user-service:8001")

def send_request():
    user_id = random.randint(1, 100)

    try:
        response = requests.get(f"{BASE_URL}/user/{user_id}")
        print(f"[{response.status_code}] User {user_id}")
    except Exception as e:
        print(f"Request failed: {e}")

def normal_traffic():
    for _ in range(random.randint(5, 15)):
        send_request()
        time.sleep(random.uniform(0.1, 0.5))

def traffic_burst():
    print("🔥 TRAFFIC BURST STARTED")
    for _ in range(random.randint(20, 40)):
        send_request()
        time.sleep(random.uniform(0.01, 0.05))
    print("🔥 TRAFFIC BURST ENDED")

def run_traffic():
    while True:
        normal_traffic()

        if random.random() < 0.3:
            traffic_burst()

        time.sleep(random.uniform(1, 3))

if __name__ == "__main__":
    print("Starting traffic generator...")
    run_traffic()
