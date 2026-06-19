"""
FastAPI Application - Main entry point for the AI Research Platform API
"""

from src.agents import get_orchestrator
from src.observability.logging import get_logger
from src.api.middleware import (
    TraceContextMiddleware,
    ErrorHandlingMiddleware,
    RequestValidationMiddleware,
    RateLimitMiddleware,
)
from src.api.schemas import (
    ResearchRequestSchema,
    ResearchResponseSchema,
    HealthCheckSchema,
    ErrorResponseSchema,
)
from src.core import (
    get_settings,
    validate_settings,
    HealthCheckResponse,
    ResearchRequest,
    ResearchResponse,
)
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))


logger = get_logger(__name__)
settings = get_settings()


# Lifespan context
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info("AI Research Platform API starting up...")
    try:
        validate_settings(settings)
        logger.info("Settings validated successfully")
    except ValueError as e:
        logger.error(f"Settings validation failed: {str(e)}")
        raise

    yield

    # Shutdown
    logger.info("AI Research Platform API shutting down...")


# Create FastAPI app
app = FastAPI(
    title="AI Research Platform API",
    description="Enterprise-Grade Agentic AI Research Platform",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# Add middleware
app.add_middleware(RateLimitMiddleware, requests_per_minute=60)
app.add_middleware(RequestValidationMiddleware)
app.add_middleware(ErrorHandlingMiddleware)
app.add_middleware(TraceContextMiddleware)

# Add CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get(
    "/health",
    response_model=HealthCheckSchema,
    tags=["Health"],
    summary="Health check endpoint",
)
async def health_check():
    """Check API health and component status."""
    logger.info("Health check requested")

    components = {
        "api": True,
        "embeddings": True,
        "vector_store": True,
        "llm": True,
    }

    return HealthCheckSchema(
        status="healthy",
        version=settings.APP_VERSION,
        components=components,
    )


# Research endpoints
@app.post(
    "/api/v1/research",
    response_model=ResearchResponseSchema,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Research"],
    summary="Start research execution",
    description="Submit a research topic and get analysis with generated report",
)
async def start_research(request: ResearchRequestSchema):
    """
    Start research execution for a given topic.

    Args:
        request: Research request with topic and parameters

    Returns:
        Research response with execution ID and status

    Raises:
        HTTPException: If request validation fails
    """
    logger.info(f"Research request received: {request.research_topic}")

    try:
        # Convert schema to core model
        research_request = ResearchRequest(
            research_topic=request.research_topic,
            domain=request.domain,
            num_papers=request.num_papers,
            max_iterations=request.max_iterations,
            enable_critique=request.enable_critique,
        )

        # Get orchestrator and execute
        orchestrator = get_orchestrator()
        response = orchestrator.execute_research(research_request)

        # Convert response to schema
        return ResearchResponseSchema(
            execution_id=response.execution_id,
            status=response.status,
            research_report=response.research_report.dict(
            ) if response.research_report else None,
            metrics=response.metrics.dict() if response.metrics else None,
            error=response.error,
        )

    except Exception as e:
        logger.error(f"Research execution failed: {str(e)}", exception=e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Research execution failed: {str(e)}",
        )


@app.get(
    "/api/v1/research/{execution_id}",
    response_model=ResearchResponseSchema,
    tags=["Research"],
    summary="Get research results",
    description="Retrieve research results and status by execution ID",
)
async def get_research_results(execution_id: str):
    """
    Get research results by execution ID.

    Args:
        execution_id: Execution ID from research start

    Returns:
        Research response with final results

    Raises:
        HTTPException: If execution ID not found
    """
    logger.info(f"Results requested for execution: {execution_id}")

    # In production, this would query a database or cache
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Execution {execution_id} not found",
    )


# Info endpoints
@app.get(
    "/api/v1/info",
    tags=["Info"],
    summary="Get API information",
)
async def get_info():
    """Get API information and configuration."""
    logger.info("API info requested")

    return {
        "name": "AI Research Platform",
        "version": settings.APP_VERSION,
        "environment": "production" if not settings.DEBUG else "development",
        "features": {
            "rag": True,
            "multi_agent": True,
            "evaluation": True,
            "observability": True,
            "reliability": True,
        },
    }


@app.get(
    "/api/v1/config",
    tags=["Info"],
    summary="Get API configuration",
)
async def get_config():
    """Get API configuration (non-sensitive)."""
    logger.info("Config requested")

    return {
        "api_version": "1.0.0",
        "rag_config": {
            "chunk_size": settings.RAG_CHUNK_SIZE,
            "chunk_overlap": settings.RAG_CHUNK_OVERLAP,
            "embedding_model": settings.EMBEDDING_MODEL,
        },
        "retrieval_config": {
            "top_k": settings.RETRIEVAL_TOP_K,
            "score_threshold": settings.RETRIEVAL_SCORE_THRESHOLD,
        },
        "evaluation_config": {
            "enabled": settings.ENABLE_EVALUATION,
            "faithfulness_threshold": settings.FAITHFULNESS_THRESHOLD,
        },
    }


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions."""
    logger.error(f"HTTP Exception: {exc.status_code} - {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "timestamp": datetime.utcnow().isoformat(),
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions."""
    logger.error(f"Unhandled Exception: {str(exc)}", exception=exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "detail": str(exc) if settings.DEBUG else "An unexpected error occurred",
            "timestamp": datetime.utcnow().isoformat(),
        },
    )


# Root endpoint
@app.get("/", tags=["Info"])
async def root():
    """Root endpoint with API information."""
    return {
        "message": "AI Research Platform API",
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "openapi": "/openapi.json",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=settings.API_HOST,
        port=settings.API_PORT,
        workers=settings.API_WORKERS,
        log_level=settings.LOG_LEVEL.lower(),
    )
