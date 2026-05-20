FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# App code
COPY app ./app

# Alembic migrations
COPY alembic ./alembic
COPY alembic.ini ./alembic.ini
COPY start.sh ./start.sh
RUN chmod +x /app/start.sh

# Production+ hardening: run as non-root
RUN useradd -m -u 10001 -s /usr/sbin/nologin app && \
    chown -R app:app /app

USER 10001:10001

EXPOSE 8000

# Runs migrations (when DB_SCHEMA_MODE=migrate) then starts Uvicorn
CMD ["/app/start.sh"]
