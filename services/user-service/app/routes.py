from fastapi import APIRouter, HTTPException
import random
import time
from app.logger import get_logger
from app.metrics import REQUEST_COUNT, REQUEST_LATENCY, SERVICE_LATENCY, SERVICE_ERROR_RATE

router = APIRouter()
logger = get_logger("user-service")

@router.get("/user/{user_id}")
def get_user(user_id: int):
    start_time = time.time()
    
    # --- 1. DEFINE BASE LATENCY ---
    latency = random.uniform(0.05, 0.2)
    status_code = "200" # Default success

    # --- 2. SIMULATE LATENCY SPIKE (10%) ---
    if random.random() < 0.10:
        latency = random.uniform(1.0, 2.0)
        logger.warning(f"LATENCY_SPIKE user_id={user_id} latency={latency:.4f}")
    
    time.sleep(latency)

    # --- 3. SIMULATE CRASH (15%) ---
    if random.random() < 0.15:
        status_code = "500"
        # Update Metrics for Failure
        total_latency = time.time() - start_time
        REQUEST_COUNT.labels(service="user-service", endpoint="/user", status=status_code).inc()
        REQUEST_LATENCY.labels(service="user-service", endpoint="/user").observe(total_latency)
        
        # Update Real-time Gauges
        SERVICE_LATENCY.labels(service="user-service").set(total_latency)
        SERVICE_ERROR_RATE.labels(service="user-service").set(1.0)
        
        logger.error(f"SERVICE_ERROR user_id={user_id} reason=database_timeout")
        raise HTTPException(status_code=500, detail="Database timeout")

    # --- 4. SUCCESS ---
    # Update Metrics for Success
    total_latency = time.time() - start_time
    REQUEST_COUNT.labels(service="user-service", endpoint="/user", status=status_code).inc()
    REQUEST_LATENCY.labels(service="user-service", endpoint="/user").observe(total_latency)

    # Update Real-time Gauges
    SERVICE_LATENCY.labels(service="user-service").set(total_latency)
    SERVICE_ERROR_RATE.labels(service="user-service").set(0.0)

    logger.info(f"REQUEST_SUCCESS user_id={user_id} latency={latency:.4f}")

    return {
        "user_id": user_id,
        "name": "Test User",
        "email": f"user{user_id}@example.com",
        "latency": latency
    }

@router.get("/health")
def health_check():
    return {"status": "healthy"}