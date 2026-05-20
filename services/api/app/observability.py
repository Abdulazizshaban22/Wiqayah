from __future__ import annotations

import os
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from prometheus_fastapi_instrumentator import Instrumentator

from .security import require_internal

def setup_prometheus(app: FastAPI) -> None:
    """Expose /metrics for Prometheus scraping.

    Uses prometheus-fastapi-instrumentator which instruments FastAPI and exposes
    a /metrics endpoint. \n
    Docs: https://pypi.org/project/prometheus-fastapi-instrumentator/
    """
    if os.getenv("METRICS_ENABLED", "true").lower() not in ("1","true","yes","on"):
        return

    protect = os.getenv("METRICS_PROTECT", "false").lower() in ("1","true","yes","on")

    instrumentator = Instrumentator()
    instrumentator.instrument(app)

    if protect:
        # Wrap the exposed endpoint with internal auth
        @app.get("/metrics")
        def metrics(request: Request):  # pragma: no cover
            require_internal(request)
            # instrumentator.expose() uses prometheus_client under the hood; call it here:
            from prometheus_client import generate_latest, CONTENT_TYPE_LATEST  # local import
            from fastapi.responses import Response
            return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
    else:
        instrumentator.expose(app, endpoint="/metrics", include_in_schema=False, should_gzip=True)

def setup_tracing(app: FastAPI) -> None:
    """Enable OpenTelemetry tracing if OTEL_EXPORTER_OTLP_ENDPOINT is set.

    This config is intentionally env-driven to work with an OTEL collector.
    The FastAPI instrumentation docs describe both auto and manual approaches.
    """
    endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT","").strip()
    if not endpoint:
        return

    service_name = os.getenv("OTEL_SERVICE_NAME", "wiqayah-api").strip() or "wiqayah-api"

    try:
        from opentelemetry import trace
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        from opentelemetry.instrumentation.requests import RequestsInstrumentor
    except Exception as e:  # pragma: no cover
        raise RuntimeError(f"OpenTelemetry deps missing: {e}")

    resource = Resource.create({"service.name": service_name})
    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=endpoint, insecure=os.getenv("OTEL_INSECURE","true").lower() in ("1","true","yes","on"))
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)

    # instrument incoming/outgoing http
    FastAPIInstrumentor.instrument_app(app)
    RequestsInstrumentor().instrument()
