from contextlib import asynccontextmanager
from fastapi import FastAPI, Response
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from app.routes import router
from app.logger import get_logger
from app.config import SERVICE_NAME

logger = get_logger(SERVICE_NAME)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"{SERVICE_NAME} Started")
    yield
    logger.info(f"{SERVICE_NAME} Stopped")

app = FastAPI(title="User Service", lifespan=lifespan)

app.include_router(router)

# --- METRICS ENDPOINT ---
# This is where Prometheus will look for data
@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8001)