FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app

# Production+ hardening: run as non-root
RUN useradd -m -u 10001 -s /usr/sbin/nologin app && \
    chown -R app:app /app

USER 10001:10001

CMD ["python","-m","app.worker"]
