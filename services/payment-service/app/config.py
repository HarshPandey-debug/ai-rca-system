import os
from dotenv import load_dotenv

load_dotenv()

SERVICE_NAME = "payment-service"
SERVICE_PORT = int(os.getenv("SERVICE_PORT", 8002))
