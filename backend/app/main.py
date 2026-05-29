"""
=============================================================================
PERCISION CREDIT REPAIR — FastAPI Application Entry Point
=============================================================================
VERSION: 5.0.0 (Production Pipeline)
=============================================================================
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s - [PercisionOS] - %(levelname)s - %(name)s - %(message)s",
)
logger = logging.getLogger("PercisionCore")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup/shutdown lifecycle."""
    logger.info("🚀 Percision Credit Repair — Starting up...")
    logger.info(f"   Version: {settings.APP_VERSION}")
    logger.info(f"   Debug: {settings.DEBUG}")

    # Import all models so they register with SQLModel
    import app.models  # noqa: F401

    # Create database tables
    init_db()
    logger.info("✅ Database tables initialized.")

    yield

    logger.info("👋 Percision Credit Repair — Shutting down.")


# --- Create FastAPI Application ---
application = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "End-to-end credit repair pipeline: "
        "Onboard → Audit → Formulate → Dispatch → Verify"
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# --- CORS Middleware ---
application.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Register Routers ---
from app.routers.auth import router as auth_router
from app.routers.onboard import router as onboard_router
from app.routers.audit import router as audit_router
from app.routers.array import router as array_router
from app.routers.experian import router as experian_router
from app.routers.formulate import router as formulate_router
from app.routers.dispatch import router as dispatch_router

application.include_router(auth_router)
application.include_router(onboard_router)
application.include_router(audit_router)
application.include_router(array_router)
application.include_router(experian_router)
application.include_router(formulate_router)
application.include_router(dispatch_router)

# Future routers (Phase 3-5):
# from app.routers.formulate import router as formulate_router
# from app.routers.dispatch import router as dispatch_router
# from app.routers.verify import router as verify_router
# from app.routers.admin import router as admin_router


@application.get("/", tags=["Health"])
async def health_check():
    """Root health check endpoint."""
    return {
        "status": "operational",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }


@application.get("/api/health", tags=["Health"])
async def api_health():
    """API health check with system info."""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "database": "connected",
        "pipeline_steps": [
            "1. Onboard (Active)",
            "2. Audit (Active)",
            "3. Credit Monitoring — Array (Active)",
            "4. Formulate (Coming Soon)",
            "5. Dispatch (Coming Soon)",
            "6. Verify (Coming Soon)",
        ],
    }
