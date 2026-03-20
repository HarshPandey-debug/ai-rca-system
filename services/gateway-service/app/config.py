import os
from dotenv import load_dotenv

load_dotenv()

SERVICE_NAME = "gateway-service"
USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://user-service:8001")
PAYMENT_SERVICE_URL = os.getenv("PAYMENT_SERVICE_URL", "http://payment-service:8002")
SERVICE_PORT = int(os.getenv("SERVICE_PORT", 8000))
