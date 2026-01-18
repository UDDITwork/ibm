"""USPTO Patent Drafting API - Production deployment entry point."""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .database import init_db, health_check as db_health_check
from .routers import (
    tenants_router,
    projects_router,
    documents_router,
    sections_router,
    chat_router,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting USPTO Patent Drafting API...")

    # Validate configuration
    missing = settings.validate_required_settings()
    if missing:
        logger.error("Missing required configuration:")
        for key, msg in missing.items():
            logger.error(f"  - {key}: {msg}")
        raise RuntimeError("Application not fully configured. Check environment variables.")

    # Initialize database tables
    init_db()
    logger.info("Database tables initialized")

    # Log configuration
    logger.info(f"Database: Turso ({settings.turso_database_url.split('//')[1].split('?')[0] if '//' in settings.turso_database_url else 'configured'})")
    logger.info(f"Storage: Cloudinary ({settings.cloudinary_cloud_name})")
    logger.info(f"Vector DB: Pinecone ({settings.pinecone_index_name})")
    logger.info(f"Parser: {settings.parser_backend} (VLM: {settings.vlm_provider})")
    logger.info("USPTO Patent Drafting API started successfully!")

    yield

    # Shutdown
    logger.info("Shutting down USPTO Patent Drafting API...")


# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    description="Multi-tenant, agentic patent drafting system for USPTO applications",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(tenants_router, prefix="/api/v1")
app.include_router(projects_router, prefix="/api/v1")
app.include_router(documents_router, prefix="/api/v1")
app.include_router(sections_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": settings.app_name,
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
async def health_check():
    """
    Comprehensive health check endpoint.

    Checks:
    - Database connectivity (Turso)
    - Configuration status
    - Service availability
    """
    # Check database
    db_status = db_health_check()

    # Check Cloudinary config
    cloudinary_configured = bool(
        settings.cloudinary_cloud_name and
        settings.cloudinary_api_key and
        settings.cloudinary_api_secret
    )

    # Check Pinecone config
    pinecone_configured = bool(settings.pinecone_api_key)

    # Check Anthropic config
    anthropic_configured = bool(settings.anthropic_api_key)

    # Overall health
    is_healthy = (
        db_status.get("status") == "healthy" and
        cloudinary_configured and
        pinecone_configured and
        anthropic_configured
    )

    health_response = {
        "status": "healthy" if is_healthy else "degraded",
        "services": {
            "database": db_status,
            "storage": {
                "provider": "cloudinary",
                "status": "configured" if cloudinary_configured else "not_configured",
                "cloud_name": settings.cloudinary_cloud_name if cloudinary_configured else None,
            },
            "vector_db": {
                "provider": "pinecone",
                "status": "configured" if pinecone_configured else "not_configured",
                "index": settings.pinecone_index_name if pinecone_configured else None,
            },
            "ai": {
                "provider": "anthropic",
                "status": "configured" if anthropic_configured else "not_configured",
            },
            "parser": {
                "backend": settings.parser_backend,
                "vlm_provider": settings.vlm_provider,
                "advanced_enabled": settings.use_advanced_parser,
            },
        },
    }

    # Return 503 if critical services are down
    if db_status.get("status") != "healthy":
        raise HTTPException(
            status_code=503,
            detail=health_response
        )

    return health_response


@app.get("/health/live")
async def liveness_check():
    """
    Kubernetes liveness probe endpoint.
    Returns 200 if the application is running.
    """
    return {"status": "alive"}


@app.get("/health/ready")
async def readiness_check():
    """
    Kubernetes readiness probe endpoint.
    Returns 200 if the application is ready to receive traffic.
    """
    db_status = db_health_check()

    if db_status.get("status") != "healthy":
        raise HTTPException(
            status_code=503,
            detail={"status": "not_ready", "reason": "database_unavailable"}
        )

    return {"status": "ready"}


@app.get("/api/v1/section-types")
async def get_section_types():
    """Get available section types."""
    from .models.section import SECTION_TYPES
    return {
        "section_types": SECTION_TYPES,
        "total": len(SECTION_TYPES),
    }


@app.get("/api/v1/config")
async def get_public_config():
    """
    Get public configuration info (safe to expose).
    Does NOT include API keys or secrets.
    """
    return {
        "parser_backend": settings.parser_backend,
        "vlm_provider": settings.vlm_provider,
        "advanced_parser_enabled": settings.use_advanced_parser,
        "llamaparse_tier": settings.llamaparse_tier,
    }
