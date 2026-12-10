"""MathGenius AI — FastAPI Application Entry Point."""

from __future__ import annotations

import logging
import time
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.routes import auth, chat, graph, image, practice, reasoning, solve, verify
from app.schemas.responses import HealthResponse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("mathgenius")

settings = get_settings()

app = FastAPI(
    title="MathGenius AI API",
    description="Backend API for MathGenius AI — Mathematics, Logic & Reasoning Assistant.",
    version=settings.app_version,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_origin_regex=r"^https://aichatbot-frontend.*\.vercel\.app$",
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

# Simple in-memory sliding-window rate limiter per client IP
_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if request.url.path == "/api/health":
        return await call_next(request)

    limit = get_settings().rate_limit_rpm
    if limit > 0:
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        bucket = _RATE_BUCKETS[client_ip]
        while bucket and now - bucket[0] > 60.0:
            bucket.popleft()
        if len(bucket) >= limit:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please wait a moment and try again."},
            )
        bucket.append(now)

    return await call_next(request)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled backend error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal error occurred. Please try again."},
    )


@app.get("/api/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    cfg = get_settings()
    return HealthResponse(
        status="ok",
        app_name=cfg.app_name,
        version=cfg.app_version,
        ai_configured=cfg.is_ai_configured,
        ai_provider=cfg.ai_provider,
        ai_model=cfg.gemini_model,
        math_engine="SymPy",
    )


app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(solve.router)
app.include_router(graph.router)
app.include_router(image.router)
app.include_router(practice.router)
app.include_router(verify.router)
app.include_router(reasoning.router)
