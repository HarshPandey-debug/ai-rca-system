from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.routes import router
from app.metrics import metrics_endpoint
from app.logger import get_logger
from app.config import SERVICE_NAME

logger = get_logger(SERVICE_NAME)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Payment Service Started")
    yield
    logger.info("Payment Service Stopped")

app = FastAPI(title="Payment Service", lifespan=lifespan)

app.include_router(router)
app.add_api_route("/metrics", metrics_endpoint)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8002)
