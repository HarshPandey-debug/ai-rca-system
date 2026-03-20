from fastapi import APIRouter, HTTPException
import requests
import time
import uuid
from app.logger import get_logger
from app.metrics import HTTP_REQUESTS, HTTP_REQUEST_LATENCY, SERVICE_LATENCY, SERVICE_ERROR_RATE
from app.config import USER_SERVICE_URL, PAYMENT_SERVICE_URL

router = APIRouter()
logger = get_logger("gateway-service")

@router.get("/checkout/{user_id}")
def checkout(user_id: int):

    trace_id = str(uuid.uuid4())
    endpoint = "/checkout"

    start_time = time.time()

    try:
        # Call user-service
        user_response = requests.get(
            f"{USER_SERVICE_URL}/user/{user_id}",
            headers={"X-Trace-ID": trace_id}
        )

        if user_response.status_code != 200:
            raise Exception("User service failure")

        # Call payment-service
        payment_response = requests.get(
            f"{PAYMENT_SERVICE_URL}/process-payment/{user_id}",
            headers={"X-Trace-ID": trace_id}
        )

        if payment_response.status_code != 200:
            raise Exception("Payment service failure")

        latency = time.time() - start_time

        HTTP_REQUESTS.labels("gateway-service", endpoint, "200").inc()
        HTTP_REQUEST_LATENCY.labels("gateway-service", endpoint).observe(latency)
        
        # Update Real-time Gauges
        SERVICE_LATENCY.labels(service="gateway-service").set(latency)
        SERVICE_ERROR_RATE.labels(service="gateway-service").set(0.0)

        logger.info(f"CHECKOUT_SUCCESS trace_id={trace_id} user_id={user_id} latency={latency}")

        return {
            "status": "checkout_success",
            "trace_id": trace_id
        }

    except Exception as e:

        latency = time.time() - start_time

        HTTP_REQUESTS.labels("gateway-service", endpoint, "500").inc()
        HTTP_REQUEST_LATENCY.labels("gateway-service", endpoint).observe(latency)
        
        # Update Real-time Gauges
        SERVICE_LATENCY.labels(service="gateway-service").set(latency)
        SERVICE_ERROR_RATE.labels(service="gateway-service").set(1.0)

        logger.error(f"CHECKOUT_FAILURE trace_id={trace_id} user_id={user_id} reason={str(e)} latency={latency}")

        raise HTTPException(status_code=500, detail="Checkout failed")


@router.get("/health")
def health_check():
    return {"status": "healthy"}
