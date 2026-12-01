"""Student Project Platform API: auth, profile, safe status view, health and metrics."""
import hmac
import json
import logging
import re
import time
import urllib.parse
import urllib.request
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse, PlainTextResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field, field_validator

from . import security
from .db import Database
from .settings import Settings

log = logging.getLogger("platform.api")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
STARTED = time.time()

HTTP_REQUESTS = Counter("platform_http_requests_total", "HTTP requests", ["method", "route", "status"])
HTTP_LATENCY = Histogram("platform_http_request_seconds", "HTTP request latency", ["route"])
LOGINS = Counter("platform_login_attempts_total", "Login attempts", ["result"])
REGISTRATIONS = Counter("platform_registrations_total", "Completed registrations")


def create_app(cfg: Settings | None = None) -> FastAPI:
    cfg = cfg or Settings()
    throttle = security.Throttle()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db = Database(cfg)
        db.open()
        app.state.db = db
        yield
        db.close()

    app = FastAPI(title="SCC26 Student Platform", version=cfg.version, lifespan=lifespan,
                  docs_url=None, redoc_url=None, openapi_url=None)

    # --- middleware: origin check (CSRF defence in depth), headers, metrics ---------
    @app.middleware("http")
    async def guard(request: Request, call_next):
        started = time.perf_counter()
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            origin = request.headers.get("origin")
            if origin is not None:
                allowed = (origin in cfg.allowed_origins) if cfg.allowed_origins else (
                    urllib.parse.urlparse(origin).netloc == request.headers.get("host"))
                if not allowed:
                    return JSONResponse({"detail": "origin not allowed"}, status_code=403)
        response = await call_next(request)
        route = getattr(request.scope.get("route"), "path", "unmatched")
        HTTP_REQUESTS.labels(request.method, route, str(response.status_code)).inc()
        HTTP_LATENCY.labels(route).observe(time.perf_counter() - started)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    # --- models ------------------------------------------------------------------
    def _clean_name(v: str) -> str:
        v = v.strip()
        if not v or any(ord(ch) < 32 for ch in v):
            raise ValueError("invalid display name")
        return v

    class RegisterIn(BaseModel):
        email: str = Field(min_length=3, max_length=254)
        display_name: str = Field(min_length=1, max_length=80)
        password: str = Field(min_length=12, max_length=128)
        invite_code: str = Field(default="", max_length=128)

        @field_validator("email")
        @classmethod
        def _email(cls, v: str) -> str:
            v = v.strip().lower()
            if not EMAIL_RE.match(v):
                raise ValueError("invalid email")
            return v

        _name = field_validator("display_name")(classmethod(lambda cls, v: _clean_name(v)))

    class LoginIn(BaseModel):
        email: str = Field(min_length=3, max_length=254)
        password: str = Field(min_length=1, max_length=128)

    class ProfileIn(BaseModel):
        display_name: str = Field(min_length=1, max_length=80)
        _name = field_validator("display_name")(classmethod(lambda cls, v: _clean_name(v)))

    # --- helpers -----------------------------------------------------------------
    def start_session(response: Response, user_id) -> None:
        token, digest = security.new_session_token()
        app.state.db.create_session(user_id, digest, cfg.session_hours)
        response.set_cookie(cfg.cookie_name, token, max_age=cfg.session_hours * 3600, httponly=True,
                            secure=cfg.cookie_secure, samesite="lax", path="/")

    def current_user(request: Request) -> dict:
        token = request.cookies.get(cfg.cookie_name)
        user = app.state.db.user_for_session(security.token_digest(token)) if token else None
        if not user:
            raise HTTPException(status_code=401, detail="not authenticated")
        return user

    def public_user(u: dict) -> dict:
        return {"id": str(u["id"]), "email": u["email"], "display_name": u["display_name"],
                "created_at": u["created_at"].isoformat(),
                "team": {"name": u["team_name"], "slug": u["team_slug"]}}

    # --- health and metrics (no auth, no secrets) --------------------------------------
    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/ready")
    def ready():
        if not app.state.db.ping():
            raise HTTPException(status_code=503, detail="database unavailable")
        return {"status": "ready"}

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    # --- auth ----------------------------------------------------------------------
    @app.post("/api/register", status_code=201)
    def register(body: RegisterIn, response: Response):
        if not cfg.registration_enabled:
            raise HTTPException(status_code=403, detail="registration is disabled")
        if cfg.registration_code and not hmac.compare_digest(body.invite_code, cfg.registration_code):
            raise HTTPException(status_code=403, detail="invalid invite code")
        row = app.state.db.create_user(body.email, body.display_name, security.hash_password(body.password))
        if not row:
            raise HTTPException(status_code=409, detail="could not register with those details")
        REGISTRATIONS.inc()
        start_session(response, row["id"])
        return {"ok": True}

    @app.post("/api/login")
    def login(body: LoginIn, request: Request, response: Response):
        email = body.email.strip().lower()
        keys = (f"email:{email}", f"ip:{request.client.host if request.client else 'unknown'}")
        if any(throttle.blocked(k) for k in keys):
            LOGINS.labels("throttled").inc()
            raise HTTPException(status_code=429, detail="too many attempts, try again later")
        row = app.state.db.user_by_email(email)
        ok = security.verify_password(body.password, row["password_hash"] if row else security.DUMMY_HASH)
        if not (row and ok):
            for k in keys:
                throttle.fail(k)
            LOGINS.labels("failure").inc()
            raise HTTPException(status_code=401, detail="invalid email or password")
        throttle.clear(keys[0])
        LOGINS.labels("success").inc()
        start_session(response, row["id"])
        return {"ok": True}

    @app.post("/api/logout", status_code=204)
    def logout(request: Request, response: Response):
        token = request.cookies.get(cfg.cookie_name)
        if token:
            app.state.db.delete_session(security.token_digest(token))
        response.delete_cookie(cfg.cookie_name, path="/", secure=cfg.cookie_secure, httponly=True, samesite="lax")
        response.status_code = 204
        return response

    # --- profile and status ------------------------------------------------------------
    @app.get("/api/me")
    def me(user: dict = Depends(current_user)):
        return public_user(user)

    @app.patch("/api/me")
    def update_me(body: ProfileIn, user: dict = Depends(current_user)):
        app.state.db.update_display_name(user["id"], body.display_name)
        return {"ok": True}

    def prometheus_targets() -> dict | None:
        """Targets up/total from the in-cluster Prometheus; None if unset or unreachable."""
        if not cfg.prometheus_url:
            return None
        try:
            url = cfg.prometheus_url.rstrip("/") + "/api/v1/query?" + urllib.parse.urlencode({"query": "up"})
            with urllib.request.urlopen(url, timeout=2) as resp:  # noqa: S310 - fixed in-cluster URL
                results = json.load(resp)["data"]["result"]
            return {"up": sum(1 for r in results if r["value"][1] == "1"), "total": len(results)}
        except Exception:  # noqa: BLE001 - status view degrades instead of failing
            return None

    @app.get("/api/status")
    def status(user: dict = Depends(current_user)):
        db_ok = app.state.db.ping()
        return {
            "api": {"version": cfg.version, "build": cfg.build_sha, "uptime_seconds": int(time.time() - STARTED)},
            "database": {"ok": db_ok, **(app.state.db.counts() if db_ok else {})},
            "prometheus": prometheus_targets(),
            "team": {"name": user["team_name"], "slug": user["team_slug"]},
        }

    return app


def get_app() -> FastAPI:  # uvicorn --factory app.main:get_app
    return create_app()
