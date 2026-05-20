from __future__ import annotations

import os
from slowapi import Limiter
from slowapi.util import get_remote_address

# Use Redis if provided; otherwise fall back to in-memory storage.
# NOTE: in-memory limits are per-instance (fine for dev/single ECS task).
_RATE_LIMIT_STORAGE = os.getenv("RATE_LIMIT_REDIS_URL", "memory://")

limiter = Limiter(key_func=get_remote_address, default_limits=[], storage_uri=_RATE_LIMIT_STORAGE)

# Internal ingest endpoint rate limit (worker -> API)
INTERNAL_INGEST_RATE_LIMIT = os.getenv("INTERNAL_INGEST_RATE_LIMIT", "120/second")
