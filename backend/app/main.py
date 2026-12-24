from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import get_settings
from .crypto import encrypt_plaintext_rows
from .db import SessionLocal, init_db
from .models import AuditLog, utcnow
from .routers import account, admin, assistant, auth, catalog, diagnostics, feedback, knowledge
from .seed import seed_catalog
from .services.ai import active_model_name

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("smartfix")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    init_db()
    db = SessionLocal()
    try:
        seed_catalog(db)
        try:
            encrypt_plaintext_rows(db)
        except Exception:
            db.rollback()
            logger.exception("Could not encrypt existing database values.")
    finally:
        db.close()
    if not settings.jwt_secret:
        logger.warning("JWT_SECRET is not set. Using an ephemeral secret; sessions reset when the server restarts.")
    if not settings.ai_configured:
        logger.warning("GEMINI_API_KEY is not set. AI diagnosis and assistant endpoints return a setup message until configured.")
    logger.info("SMART FIX 3D API ready (env=%s, db=%s)", settings.env, settings.database_url.split("://")[0])
    yield


app = FastAPI(
    title="SMART FIX 3D API",
    version="1.0.0",
    description="AI-assisted technical diagnostics and interactive 3D component metadata.",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

settings = get_settings()
origins = list(dict.fromkeys([
    settings.frontend_url.rstrip("/"),
    "http://127.0.0.1:5173", "http://localhost:5173",
    "http://127.0.0.1:4173", "http://localhost:4173",
]))
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["Content-Disposition"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:16]
    started = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.url.path.startswith(settings.api_prefix):
        response.headers.setdefault("Cache-Control", "no-store")
        # The API only returns JSON files. Block scripts and framing if a browser opens a URL directly.
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
    elif request.url.path.startswith("/static/"):
        # Model files and previews change when assets are regenerated; always revalidate.
        response.headers["Cache-Control"] = "no-cache"
    response.headers["Server-Timing"] = f"app;dur={int((time.perf_counter() - started) * 1000)}"
    return response


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    loc = ".".join(str(x) for x in first.get("loc", []) if x != "body")
    message = f"{loc}: {first.get('msg', 'Invalid input')}" if loc else first.get("msg", "Invalid input")
    return JSONResponse(status_code=422, content={"detail": {"code": "VALIDATION_ERROR", "message": message}})


@app.exception_handler(Exception)
async def unhandled_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    try:
        db = SessionLocal()
        db.add(AuditLog(
            action="error.unhandled", entity="request", entity_id=request.url.path[:80],
            detail={"method": request.method, "error": f"{type(exc).__name__}: {str(exc)[:300]}"},
            ip_address=request.client.host if request.client else "",
        ))
        db.commit()
        db.close()
    except Exception:
        pass
    return JSONResponse(status_code=500, content={"detail": {"code": "INTERNAL_ERROR", "message": "An unexpected server error occurred. Try again."}})


app.mount("/static", StaticFiles(directory=str(settings.static_dir)), name="static")

prefix = settings.api_prefix
app.include_router(auth.router, prefix=prefix)
app.include_router(account.router, prefix=prefix)
app.include_router(catalog.router, prefix=prefix)
app.include_router(knowledge.router, prefix=prefix)
app.include_router(diagnostics.router, prefix=prefix)
app.include_router(diagnostics.shared_router, prefix=prefix)
app.include_router(assistant.router, prefix=prefix)
app.include_router(feedback.router, prefix=prefix)
app.include_router(admin.router, prefix=prefix)


@app.get(f"{prefix}/health")
def health():
    s = get_settings()
    return {
        "status": "ok", "service": "SMART FIX 3D API", "version": "1.0.0", "time": utcnow().isoformat() + "Z",
        "ai_configured": s.ai_configured, "ai_provider": "gemini", "ai_model": (active_model_name() or s.gemini_model) if s.ai_configured else None,
        "database": s.database_url.split("://")[0],
    }


@app.get("/")
def root():
    return {"service": "SMART FIX 3D API", "health": f"{prefix}/health"}
