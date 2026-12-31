"""
Padho Aur Shikho India — Backend Entrypoint

MIDDLEWARE ORDER (outermost to innermost):
  BodySizeLimitMiddleware  →  SecurityHeadersMiddleware  →  CORSMiddleware  →  Routes

In FastAPI/Starlette, middleware added LAST is outermost (runs first on request,
last on response). So we add CORSMiddleware LAST so it is outermost and handles
OPTIONS preflight before any other middleware can reject it.

SECURITY MEASURES:
- CORS restricted to whitelisted origins (from CORS_ORIGINS env)
- Security headers on all responses (CSP, HSTS, X-Frame-Options, etc.)
- Global exception handler — never leaks stack traces or internal paths
- Request body size limit
- Version number removed from public API metadata
"""

import os
import sys

# Ensure backend directory is in sys.path when executed in serverless environments (e.g. Vercel)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv

# Before the imports below, because they read these settings. A value in .env wins over a
# Windows variable of the same name, so the key you put in .env is the key that gets used.
load_dotenv(override=True)

# A public site must never run with the development settings, even if ENVIRONMENT was forgotten
if os.getenv("VERCEL_ENV") in ("production", "preview"):
    os.environ.setdefault("ENVIRONMENT", "production")

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from auth import router as auth_router
from gemini_proxy import router as chat_router
from reports import router as reports_router

ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

# ── App Setup ────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Padho Aur Shikho India API",
    docs_url="/docs" if ENVIRONMENT == "development" else None,
    redoc_url="/redoc" if ENVIRONMENT == "development" else None,
    openapi_url="/openapi.json" if ENVIRONMENT == "development" else None,
)

# ── Routers ──────────────────────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(reports_router)


@app.get("/")
def read_root():
    return {"status": "ok"}


# ── Global Exception Handler ────────────────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    SECURITY: Never expose stack traces, file paths, SQL errors, or
    framework internals to the client. Log server-side only.
    """
    if ENVIRONMENT == "development":
        import traceback
        traceback.print_exc()

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected error occurred."}
    )


# ── Request Body Size Limit ──────────────────────────────────────────────────
# Added first → will be INNERMOST (runs last before routes)

class BodySizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject request bodies larger than 1MB."""

    MAX_BODY_SIZE = 1_048_576  # 1MB

    async def dispatch(self, request: Request, call_next):
        # Skip body check on OPTIONS preflight — they have no body
        if request.method == "OPTIONS":
            return await call_next(request)
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > self.MAX_BODY_SIZE:
            return JSONResponse(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                content={"detail": "Request body too large."}
            )
        return await call_next(request)


app.add_middleware(BodySizeLimitMiddleware)


# ── Security Headers Middleware ──────────────────────────────────────────────
# Added second → will be MIDDLE layer

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to every response (skips OPTIONS preflight)."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # Don't interfere with CORS preflight responses
        if request.method == "OPTIONS":
            return response

        # Prevent clickjacking
        response.headers["X-Frame-Options"] = "DENY"

        # Prevent MIME-type sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Referrer policy
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Permissions policy
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), "
            "payment=(), usb=(), magnetometer=(), gyroscope=()"
        )

        # Content Security Policy. This server only sends JSON, so nothing may load or run.
        # The policy for the website itself is in vercel.json. /docs (development only) needs scripts.
        if request.url.path not in ("/docs", "/redoc"):
            response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"

        # HSTS — only in production behind HTTPS
        if ENVIRONMENT == "production":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )

        # No caching for auth/api routes, except where a route itself allows it
        if "cache-control" not in response.headers and request.url.path.startswith(("/auth/", "/api/")):
            # no-transform: compressing an answer would hold it back until it is complete
            response.headers["Cache-Control"] = "no-store, no-cache, no-transform, must-revalidate"
            response.headers["Pragma"] = "no-cache"

        return response


app.add_middleware(SecurityHeadersMiddleware)


# ── CORS ─────────────────────────────────────────────────────────────────────
# Added LAST → will be OUTERMOST (runs first on every request).
# This ensures OPTIONS preflight is handled before any other middleware.
# SECURITY: Never use allow_origins=["*"] — whitelist trusted origins only, so a "*" is ignored.
# The website needs no entry here on Vercel: page and API share one address.

cors_origins_raw = os.getenv("CORS_ORIGINS", "http://localhost:8100,http://localhost:4200")
ALLOWED_ORIGINS = [
    origin.strip().rstrip("/") for origin in cors_origins_raw.split(",") if origin.strip() not in ("", "*")
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
    expose_headers=[],
    max_age=600,
)


# ── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 5000))
    uvicorn.run(
        "main:app",
        host="0.0.0.0" if ENVIRONMENT == "production" else "127.0.0.1",
        port=port,
        reload=(ENVIRONMENT == "development"),
    )
