from fastapi import APIRouter, HTTPException, Request
import random
import time
import uuid
from app.logger import get_logger
from app.metrics import HTTP_REQUESTS, HTTP_REQUEST_LATENCY, SERVICE_LATENCY, SERVICE_ERROR_RATE

router = APIRouter()
logger = get_logger("payment-service")

@router.get("/process-payment/{user_id}")
def process_payment(user_id: int, request: Request):

    trace_id = request.headers.get("X-Trace-ID", str(uuid.uuid4()))
    endpoint = "/process-payment"

    start_time = time.time()
    latency = random.uniform(0.1, 0.3)

    # Simulate latency spike
    if random.random() < 0.15:
        latency = random.uniform(1.5, 2.5)
        logger.warning(f"LATENCY_SPIKE trace_id={trace_id} user_id={user_id} latency={latency}")

    time.sleep(latency)
    total_latency = time.time() - start_time

    # Simulate failure
    if random.random() < 0.20:
        HTTP_REQUESTS.labels("payment-service", endpoint, "500").inc()
        HTTP_REQUEST_LATENCY.labels("payment-service", endpoint).observe(total_latency)
        
        # Update Real-time Gauges for Failure
        SERVICE_LATENCY.labels(service="payment-service").set(total_latency)
        SERVICE_ERROR_RATE.labels(service="payment-service").set(1.0)

        logger.error(f"PAYMENT_FAILURE trace_id={trace_id} user_id={user_id} latency={total_latency}")
        raise HTTPException(status_code=500, detail="Payment failed")

    # Success
    HTTP_REQUESTS.labels("payment-service", endpoint, "200").inc()
    HTTP_REQUEST_LATENCY.labels("payment-service", endpoint).observe(total_latency)
    
    # Update Real-time Gauges for Success
    SERVICE_LATENCY.labels(service="payment-service").set(total_latency)
    SERVICE_ERROR_RATE.labels(service="payment-service").set(0.0)

    logger.info(f"PAYMENT_SUCCESS trace_id={trace_id} user_id={user_id} latency={total_latency}")

    return {
        "status": "success",
        "user_id": user_id,
        "trace_id": trace_id,
        "latency": total_latency
    }

@router.get("/health")
def health_check():
    return {"status": "healthy"}
