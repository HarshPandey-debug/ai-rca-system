import os
from dotenv import load_dotenv

load_dotenv()

SERVICE_NAME = "user-service"
SERVICE_PORT = int(os.getenv("SERVICE_PORT", 8001))