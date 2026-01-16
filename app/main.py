"""FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import get_settings
from app.db import close_pool, setup_database

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.

    Handles startup and shutdown events:
    - Startup: Initialize database connection pool and tables
    - Shutdown: Close database connections
    """
    # Startup
    logger.info("Starting SEO Article Generator...")
    settings = get_settings()

    try:
        # Setup storage (in-memory by default, PostgreSQL if configured)
        await setup_database()
        logger.info("Storage initialized (in-memory mode)")

    except Exception as e:
        logger.error(f"Startup error: {e}")
        if not settings.is_development:
            raise

    yield

    # Shutdown
    logger.info("Shutting down SEO Article Generator...")
    await close_pool()
    logger.info("Database pool closed")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title="SEO Article Generator",
        description="""
        An intelligent agent-based system that generates SEO-optimized articles.
        
        ## Features
        
        - **SERP Analysis**: Analyzes top 10 search results to understand what's ranking
        - **Intelligent Outlines**: Creates structured outlines based on competitor analysis
        - **Quality Content**: Generates human-readable articles following SEO best practices
        - **SEO Validation**: Scores and validates content against SEO criteria
        - **Job Management**: Track, resume, and manage generation jobs
        
        ## Workflow
        
        1. Submit a topic via POST /api/v1/articles
        2. Poll GET /api/v1/articles/{job_id} for status
        3. Retrieve the complete article when status is "completed"
        """,
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.is_development else [],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include API routes
    app.include_router(router)

    return app


# Create the app instance
app = create_app()


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.is_development,
    )
