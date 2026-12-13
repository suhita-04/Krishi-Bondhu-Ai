"""
Krishi Bondhu AI – FastAPI application.

Run locally (from the project root):
    uvicorn backend.main:app --reload
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .api import advisor, auth, meta
from .core.config import FRONTEND_DIR, settings
from .core.database import init_db
from .engine.pipeline import get_pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("krishi")

CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self' https://unpkg.com",
    "style-src 'self' 'unsafe-inline' https://unpkg.com https://fonts.googleapis.com",
    "font-src 'self' https://fonts.gstatic.com data:",
    "img-src 'self' data: blob: https://*.tile.openstreetmap.org https://gibs.earthdata.nasa.gov https://unpkg.com",
    "connect-src 'self'",
    "frame-ancestors 'none'",
    "base-uri 'self'",
    "form-action 'self'",
])


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    get_pipeline()  # load all models once at start-up, not on the first farmer's request
    log.info("Krishi Bondhu AI ready (env=%s)", settings.app_env)
    yield


app = FastAPI(
    title="Krishi Bondhu AI",
    description="Climate-smart crop rotation advice for Rangpur Division using NASA Earth observations.",
    version="3.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)

app.add_middleware(GZipMiddleware, minimum_size=1024)
if settings.cors_origins:  # only needed when the frontend is hosted on another domain
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type"],
    )


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    # CSRF defence-in-depth: state-changing API calls must come from our own origin.
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and request.url.path.startswith("/api/"):
        origin = request.headers.get("origin")
        if origin:
            o = urlparse(origin)
            same_host = o.netloc == request.headers.get("host")
            if not same_host and origin.rstrip("/") not in settings.cors_origins:
                return JSONResponse(status_code=403, content={"detail": {
                    "code": "bad_origin", "message_bn": "অনুরোধটি অনুমোদিত নয়।",
                    "message_en": "Request origin not allowed."}})
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Permissions-Policy", "geolocation=(self), microphone=(), camera=()")
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    else:
        response.headers.setdefault("Content-Security-Policy", CSP)
        if request.url.path.endswith((".js", ".css", ".svg", ".png", ".webmanifest")):
            response.headers.setdefault("Cache-Control", "public, max-age=3600")
    if settings.cookie_secure:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    fields = []
    for err in exc.errors():
        loc = [str(p) for p in err.get("loc", []) if p not in ("body", "query")]
        fields.append({"field": ".".join(loc), "message": err.get("msg", "invalid")})
    return JSONResponse(status_code=422, content={"detail": {
        "code": "validation_error",
        "message_bn": "কিছু তথ্য সঠিক নয় – অনুগ্রহ করে আবার দেখুন।",
        "message_en": "Some information is not valid – please check and try again.",
        "fields": fields,
    }})


@app.exception_handler(Exception)
async def unhandled_handler(request: Request, exc: Exception):
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": {
        "code": "server_error",
        "message_bn": "সার্ভারে সমস্যা হয়েছে। একটু পরে আবার চেষ্টা করুন।",
        "message_en": "Something went wrong on the server. Please try again shortly.",
    }})


app.include_router(auth.router)
app.include_router(advisor.router)
app.include_router(meta.router)

if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
else:  # pragma: no cover
    log.warning("Frontend folder not found at %s", FRONTEND_DIR)


if __name__ == "__main__":  # python -m backend.main
    import uvicorn

import utils.transport
import utils.session
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
