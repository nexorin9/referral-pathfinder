"""FastAPI main application for referral-pathfinder."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import (
    API_CORS_ORIGINS,
    API_DESCRIPTION,
    API_LOG_LEVEL,
    API_TITLE,
    API_VERSION,
    ENABLE_RATE_LIMIT,
)
from .middleware import RateLimitMiddleware
from .routes import router


def setup_logging() -> None:
    """Configure logging for the API server."""
    logging.basicConfig(
        level=getattr(logging, API_LOG_LEVEL, logging.INFO),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup/shutdown events."""
    setup_logging()
    logger = logging.getLogger("api.main")
    logger.info("患者转诊路径自动规划引擎 API 启动")
    yield
    logger.info("患者转诊路径自动规划引擎 API 关闭")


app = FastAPI(
    title=API_TITLE,
    version=API_VERSION,
    description=API_DESCRIPTION,
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=API_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add rate limiting middleware
if ENABLE_RATE_LIMIT:
    app.add_middleware(RateLimitMiddleware)

# Include routes
app.include_router(router)


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": API_TITLE,
        "version": API_VERSION,
    }


@app.get("/")
def root():
    """Root endpoint with API information."""
    return {
        "service": API_TITLE,
        "version": API_VERSION,
        "docs": "/docs",
        "openapi": "/openapi.json",
    }
