from __future__ import annotations

import uuid
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Runtime configuration for Wiqayah API.

    Authentication is OIDC/JWKS only (Keycloak recommended).
    INTERNAL_SHARED_SECRET secures internal endpoints used by the worker.
    """

    # Database
    POSTGRES_DB: str = "wiqayah"
    POSTGRES_USER: str = "wiqayah"
    POSTGRES_PASSWORD: str = "wiqayah"
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432

    # OIDC / Keycloak
    # OIDC_ISSUER_URL must match the token 'iss' claim.
    OIDC_ISSUER_URL: str = "http://localhost:8080/auth/realms/wiqayah"

    # Optional: override where the API fetches discovery/JWKS (useful in Docker,
    # where tokens may use localhost but the API must reach Keycloak via service DNS).
    OIDC_DISCOVERY_URL: str | None = None
    OIDC_JWKS_URL: str | None = None

    OIDC_AUDIENCE: str | None = None
    OIDC_JWKS_CACHE_SECONDS: int = 300

    # Internal (worker -> api)
    INTERNAL_SHARED_SECRET: str = "change-me-internal"

    # Multi-tenant default (MVP)
    DEFAULT_TENANT_ID: str = "00000000-0000-0000-0000-000000000001"

    # App
    RISK_ALERT_THRESHOLD: float = 0.72
    STORAGE_DIR: str = "/data/uploads"

    # Database schema bootstrap (dev vs prod)
    # create: SQLModel.metadata.create_all on startup (dev only)
    # migrate: rely on Alembic migrations (recommended for prod)
    DB_SCHEMA_MODE: str = "migrate"

    @property
    def db_url(self) -> str:
        return (
            f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def default_tenant_uuid(self) -> uuid.UUID:
        return uuid.UUID(self.DEFAULT_TENANT_ID)


settings = Settings()
