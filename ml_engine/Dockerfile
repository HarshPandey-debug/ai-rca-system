FROM python:3.11-slim

WORKDIR /app

COPY ml_engine/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the full ml_engine module
COPY ml_engine/ ./ml_engine/
COPY .env .env

# Copy the SQLite DB dir creation script
RUN mkdir -p /data

ENV PYTHONPATH=/app
ENV DB_PATH=/data/incidents.db

EXPOSE 9000 9100

CMD ["python", "-m", "ml_engine.root_cause.root_cause_engine"]
