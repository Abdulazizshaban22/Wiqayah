import os
ALLOW_ORIGINS = [o.strip() for o in os.getenv('CORS_ALLOW_ORIGINS','').split(',') if o.strip()]
from app.routers.ich_v9 import router as ich_v9_router
from app.routers.governance_v10 import router as governance_v10_router
from app.routers.twin_tiling_v9 import router as twin_tiling_v9_router
from fastapi import FastAPI
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.rate_limit import limiter
from app.observability import setup_prometheus, setup_tracing
from fastapi.middleware.cors import CORSMiddleware
from .db import init_db
from .routers.api import router as api_router
from .routers.sensorthings import router as st_router
from .routers.national import router as nat_router
from .routers.ops import router as ops_router
from .routers.gis_packs import router as gis_router
from .routers.governance import router as gov_router
from .routers.decision import router as decision_router
from .routers.evidence import router as evidence_router
from .routers.agents import router as agents_router
from .routers.ai_v1 import router as ai_v1_router

app = FastAPI(title="Wiqayah API", version="13.0.0")

# ---- rate limiting (SlowAPI) ----
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ---- observability ----
setup_tracing(app)
setup_prometheus(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOW_ORIGINS or ["http://localhost:3000","http://127.0.0.1:3000"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def _startup():
    init_db()

app.include_router(api_router, prefix="/api")
app.include_router(st_router, prefix="/sensorthings/v1.1")
app.include_router(nat_router, prefix="/api")
app.include_router(ops_router, prefix="/api")
app.include_router(gis_router, prefix="/api")
app.include_router(gov_router, prefix="/api")

app.include_router(decision_router, prefix="/api")
app.include_router(evidence_router, prefix="/api")
app.include_router(agents_router, prefix="/api")
app.include_router(ai_v1_router, prefix="/api")

@app.get("/health")
def health():
    return {"ok": True}

app.include_router(ich_v9_router)
app.include_router(twin_tiling_v9_router)

app.include_router(governance_v10_router)