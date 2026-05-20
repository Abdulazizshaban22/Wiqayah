from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional, Set, Tuple

import requests
from jose import JWTError, jwt
from fastapi import HTTPException, Request
from sqlmodel import Session

from .settings import settings


@dataclass(frozen=True)
class Principal:
    """Authenticated identity resolved from an OIDC access token."""

    sub: str
    username: str
    roles: Set[str]
    email: Optional[str] = None
    issuer: Optional[str] = None
    raw: Optional[Dict[str, Any]] = None


# Role ordering used across the API
ROLE_ORDER: Dict[str, int] = {
    "contractor": 0,
    "viewer": 0,
    "field": 0,
    "architect": 1,
    "planner": 1,
    "heritage": 1,
    "reviewer": 2,
    "ops": 2,
    "admin": 3,
}


_CONFIG_CACHE: Dict[str, Any] = {"ts": 0.0, "value": None}
_JWKS_CACHE: Dict[str, Any] = {"ts": 0.0, "value": None}


def _get_openid_config() -> Dict[str, Any]:
    ttl = settings.OIDC_JWKS_CACHE_SECONDS
    now = time.time()
    if _CONFIG_CACHE["value"] and (now - float(_CONFIG_CACHE["ts"])) < ttl:
        return _CONFIG_CACHE["value"]

    base = (settings.OIDC_DISCOVERY_URL or settings.OIDC_ISSUER_URL).rstrip("/")
    url = base + "/.well-known/openid-configuration"
    try:
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        cfg = resp.json()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"OIDC discovery failed: {e}")

    _CONFIG_CACHE["ts"] = now
    _CONFIG_CACHE["value"] = cfg
    return cfg


def _get_jwks() -> Dict[str, Any]:
    ttl = settings.OIDC_JWKS_CACHE_SECONDS
    now = time.time()
    if _JWKS_CACHE["value"] and (now - float(_JWKS_CACHE["ts"])) < ttl:
        return _JWKS_CACHE["value"]

    # Allow explicit JWKS override (recommended for Docker local-dev)
    if settings.OIDC_JWKS_URL:
        jwks_uri = settings.OIDC_JWKS_URL
    else:
        cfg = _get_openid_config()
        jwks_uri = cfg.get("jwks_uri")
    if not jwks_uri:
        raise HTTPException(status_code=503, detail="OIDC discovery missing jwks_uri")

    try:
        resp = requests.get(jwks_uri, timeout=5)
        resp.raise_for_status()
        jwks = resp.json()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"JWKS fetch failed: {e}")

    _JWKS_CACHE["ts"] = now
    _JWKS_CACHE["value"] = jwks
    return jwks


def _select_jwk(jwks: Dict[str, Any], kid: str) -> Dict[str, Any]:
    for k in jwks.get("keys", []) or []:
        if k.get("kid") == kid:
            return k
    raise HTTPException(status_code=401, detail="Unknown token key id (kid)")


def _extract_roles(claims: Dict[str, Any]) -> Set[str]:
    roles: Set[str] = set()

    ra = claims.get("realm_access") or {}
    if isinstance(ra, dict):
        rr = ra.get("roles")
        if isinstance(rr, list):
            roles.update(str(r) for r in rr)

    res = claims.get("resource_access") or {}
    if isinstance(res, dict):
        for _client, v in res.items():
            if isinstance(v, dict) and isinstance(v.get("roles"), list):
                roles.update(str(r) for r in v.get("roles") or [])

    # Normalize: lowercase
    roles = {r.lower() for r in roles if r}
    return roles


def _decode_oidc_token(token: str) -> Tuple[Dict[str, Any], Set[str]]:
    try:
        header = jwt.get_unverified_header(token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token header")

    kid = header.get("kid")
    if not kid:
        raise HTTPException(status_code=401, detail="Token missing kid")

    jwks = _get_jwks()
    jwk = _select_jwk(jwks, kid)

    options = {
        "verify_aud": settings.OIDC_AUDIENCE is not None,
    }

    try:
        claims = jwt.decode(
            token,
            jwk,
            algorithms=[header.get("alg", "RS256")],
            issuer=settings.OIDC_ISSUER_URL,
            audience=settings.OIDC_AUDIENCE,
            options=options,
        )
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    roles = _extract_roles(claims)
    return claims, roles


def _best_username(claims: Dict[str, Any]) -> str:
    for k in ("preferred_username", "email", "name", "sub"):
        v = claims.get(k)
        if v:
            return str(v)
    return "unknown"


def require_principal(request: Request) -> Principal:
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")

    token = auth.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Missing token")

    claims, roles = _decode_oidc_token(token)

    return Principal(
        sub=str(claims.get("sub") or ""),
        username=_best_username(claims),
        roles=roles,
        email=(str(claims.get("email")) if claims.get("email") else None),
        issuer=str(claims.get("iss")) if claims.get("iss") else None,
        raw=claims,
    )


def require_role(min_role: str) -> Callable[[Request, Session], Principal]:
    """Guard that enforces a minimum role (based on ROLE_ORDER).

    NOTE: keeps signature (request, session) for compatibility with existing routers.
    """

    min_role = (min_role or "viewer").lower()
    min_rank = ROLE_ORDER.get(min_role, 0)

    def guard(request: Request, session: Session) -> Principal:  # noqa: ARG001
        p = require_principal(request)
        rank = max((ROLE_ORDER.get(r, -1) for r in p.roles), default=-1)
        if rank < min_rank:
            raise HTTPException(status_code=403, detail=f"Forbidden: {min_role}+ required")
        return p

    return guard


def require_internal(request: Request) -> None:
    """Shared-secret auth for internal endpoints (worker -> API).

    Accepted:
      - Header: X-Internal-Token: <secret>
      - Authorization: Bearer <secret>  (Prometheus-friendly)
    """

    got = request.headers.get("X-Internal-Token", "")
    if not got:
        auth = request.headers.get("Authorization", "")
        if auth.lower().startswith("bearer "):
            got = auth.split(" ", 1)[1].strip()
    if not got or got != settings.INTERNAL_SHARED_SECRET:
        raise HTTPException(status_code=401, detail="Invalid internal token")
