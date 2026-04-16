"""
FastAPI application entry point.

Architecture:
  Request → Auth Middleware → Router → Domain Service → Validation Layer → DB
"""
from __future__ import annotations

import logging
import os
import time
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import settings
from database import check_connection

# ── Logging setup ─────────────────────────────────────────────────────────────
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.DEBUG if not settings.is_production else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("logs/app.log"),
    ],
)
logger = logging.getLogger(__name__)


# ── Lifespan ──────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Gym ERP AI Assistant — env=%s", settings.app_env)
    if check_connection():
        logger.info("Database connection OK")
    else:
        logger.warning("Database connection FAILED — check .env credentials")
    yield
    logger.info("Shutting down Gym ERP AI Assistant")


# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Gym ERP AI Assistant",
    description=(
        "Production-grade AI-powered backend for Gym ERP management. "
        "Provides JWT-authenticated REST endpoints across Membership, Class, "
        "Revenue, Inventory, Employee, and Health domains, plus an AI chatbot."
    ),
    version="1.0.0",
    docs_url="/docs" if not settings.is_production else None,
    redoc_url="/redoc" if not settings.is_production else None,
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request timing middleware ─────────────────────────────────────────────────
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration = time.perf_counter() - start
    response.headers["X-Process-Time"] = f"{duration:.4f}s"
    return response


# ── Global exception handlers ─────────────────────────────────────────────────
@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception on %s %s", request.method, request.url)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected error occurred. Please try again later."},
    )


# ── Health check ──────────────────────────────────────────────────────────────
@app.get("/health", tags=["System"])
def health_check():
    db_ok = check_connection()
    return {
        "status": "healthy" if db_ok else "degraded",
        "database": "connected" if db_ok else "disconnected",
        "version": "1.0.0",
        "env": settings.app_env,
    }


# ── Router registration ───────────────────────────────────────────────────────
def register_routers():
    from auth.routes import router as auth_router
    from domains.membership.routes import router as membership_router
    from domains.class_.routes import router as class_router
    from domains.revenue.routes import router as revenue_router
    from domains.inventory.routes import router as inventory_router
    from domains.employee.routes import router as employee_router
    from domains.health.routes import router as health_router
    from ai.routes import router as ai_router

    app.include_router(auth_router,       prefix="/auth",       tags=["Authentication"])
    app.include_router(membership_router, prefix="/membership",  tags=["Membership"])
    app.include_router(class_router,      prefix="/classes",     tags=["Classes"])
    app.include_router(revenue_router,    prefix="/revenue",     tags=["Revenue"])
    app.include_router(inventory_router,  prefix="/inventory",   tags=["Inventory"])
    app.include_router(employee_router,   prefix="/employees",   tags=["Employees"])
    app.include_router(health_router,     prefix="/health-domain", tags=["Health"])
    app.include_router(ai_router,         prefix="/ai",          tags=["AI Assistant"])


register_routers()


# ── Dev entry point ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=not settings.is_production,
        log_level="info",
    )
