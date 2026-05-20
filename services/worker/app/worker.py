from __future__ import annotations

import json
import os
import ssl
import time
from typing import Any, Dict, Optional

import requests
import paho.mqtt.client as mqtt
from prometheus_client import Counter, Histogram, Gauge, start_http_server

MQTT_HOST = os.getenv("MQTT_BROKER") or os.getenv("MQTT_HOST") or "mosquitto"
MQTT_PORT = int(os.getenv("MQTT_PORT") or "1883")
TOPIC_PREFIX = os.getenv("MQTT_TOPIC_PREFIX", "wiqayah/obs")
MQTT_QOS = int(os.getenv("MQTT_QOS", "1"))

MQTT_USERNAME = os.getenv("MQTT_USERNAME","").strip() or None
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD","").strip() or None
MQTT_TLS = os.getenv("MQTT_TLS","false").lower() in ("1","true","yes","on")
MQTT_CA_CERT = os.getenv("MQTT_CA_CERT","").strip() or None
MQTT_TLS_INSECURE = os.getenv("MQTT_TLS_INSECURE","false").lower() in ("1","true","yes","on")

API_INTERNAL = os.getenv("API_INTERNAL_BASE", "http://api:8000").rstrip("/")
INTERNAL_TOKEN = os.getenv("INTERNAL_SHARED_SECRET", "").strip()

METRICS_ENABLED = os.getenv("METRICS_ENABLED", "true").lower() in ("1","true","yes","on")
WORKER_METRICS_PORT = int(os.getenv("WORKER_METRICS_PORT", "9100"))

# ---- Prometheus metrics ----
INGEST_OK = Counter("wiqayah_worker_ingest_ok_total", "Successful ingest posts", ["status_code"])
INGEST_FAIL = Counter("wiqayah_worker_ingest_fail_total", "Failed ingest posts", ["reason"])
INGEST_LATENCY = Histogram("wiqayah_worker_ingest_latency_seconds", "Latency posting to API")
LAST_INGEST_TS = Gauge("wiqayah_worker_last_ingest_unix", "Last successful ingest unix timestamp")


def _post_with_retries(session: requests.Session, url: str, payload: Dict[str, Any], headers: Dict[str, str]) -> Optional[int]:
    """Best-effort post with small exponential backoff."""
    for attempt in range(1, 4):
        t0 = time.time()
        try:
            r = session.post(url, json=payload, headers=headers, timeout=5)
            INGEST_LATENCY.observe(max(time.time() - t0, 0.0))
            return r.status_code
        except Exception as e:
            INGEST_FAIL.labels(reason=type(e).__name__).inc()
            time.sleep(min(0.2 * (2 ** (attempt - 1)), 2.0))
    return None


def on_connect(client, userdata, flags, rc, properties=None):  # noqa: ARG001
    print("MQTT connected:", rc)
    client.subscribe(f"{TOPIC_PREFIX}/#", qos=MQTT_QOS)


def on_message(client, userdata, msg):  # noqa: ARG001
    session: requests.Session = userdata["session"]
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
        if not isinstance(payload, dict):
            return
    except Exception:
        INGEST_FAIL.labels(reason="bad_json").inc()
        return

    # fallback asset_id from topic tail
    if "asset_id" not in payload:
        parts = msg.topic.split("/")
        if len(parts) >= 3:
            payload["asset_id"] = parts[-1]

    headers: Dict[str, str] = {}
    if INTERNAL_TOKEN:
        headers["X-Internal-Token"] = INTERNAL_TOKEN

    status = _post_with_retries(session, f"{API_INTERNAL}/api/internal/observations", payload, headers)
    if status is None:
        print("ingest failed (network)", msg.topic)
        return

    INGEST_OK.labels(status_code=str(status)).inc()
    if 200 <= status < 300:
        LAST_INGEST_TS.set(time.time())
    else:
        INGEST_FAIL.labels(reason=f"http_{status}").inc()

    print("ingest", msg.topic, status)


def _configure_mqtt(client: mqtt.Client) -> None:
    if MQTT_USERNAME:
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

    if MQTT_TLS:
        # Configure TLS for brokers supporting it (e.g., mosquitto with TLS listener).
        if MQTT_CA_CERT:
            client.tls_set(ca_certs=MQTT_CA_CERT, certfile=None, keyfile=None, cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)
        else:
            client.tls_set(cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)
        client.tls_insecure_set(MQTT_TLS_INSECURE)


def main():
    if METRICS_ENABLED:
        start_http_server(WORKER_METRICS_PORT)
        print(f"metrics on :{WORKER_METRICS_PORT}/metrics")

    session = requests.Session()

    client = mqtt.Client()
    _configure_mqtt(client)
    client.on_connect = on_connect
    client.on_message = on_message
    client.user_data_set({"session": session})

    # Auto-reconnect with backoff handled by paho loop_forever
    client.connect(MQTT_HOST, MQTT_PORT, 60)
    client.loop_forever()


if __name__ == "__main__":
    main()
