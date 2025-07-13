# app/main.py

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

# Import configurations
from app.core.config import api_settings
from app.core.dependencies import cleanup_all_sessions
from app.core.exceptions import (
    AIPProAPIException,
    custom_exception_handler,
    validation_exception_handler,
    http_exception_handler,
    general_exception_handler
)

# Import routers
from app.api.v1.api import api_router

# Import middleware
from app.middleware.cors import setup_cors

# Setup logging
from utils import setup_logging
logger = setup_logging(logging.INFO)

# Lifespan context manager for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application lifecycle - startup and shutdown events.
    """
    # Startup
    logger.info("Starting AIPPro Interview API...")
    logger.info(f"Environment: {api_settings.app_name} v{api_settings.app_version}")
    logger.info(f"API docs available at: http://{api_settings.host}:{api_settings.port}/docs")
    
    # Ensure directories exist
    from app.core.config import ensure_directories
    ensure_directories()
    
    yield
    
    # Shutdown
    logger.info("Shutting down AIPPro Interview API...")
    # Cleanup all active sessions
    cleanup_all_sessions()
    logger.info("Cleanup completed. Goodbye!")

# Create FastAPI application
app = FastAPI(
    title=api_settings.app_name,
    version=api_settings.app_version,
    description="AI-powered interview system API for conducting automated technical interviews",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Setup CORS middleware
setup_cors(app)

# Add custom exception handlers
app.add_exception_handler(AIPProAPIException, custom_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

# Add request ID middleware
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    """Add unique request ID to each request for tracking."""
    import uuid
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response

# Add logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all incoming requests and responses."""
    import time
    start_time = time.time()
    
    # Log request
    logger.info(f"Request: {request.method} {request.url.path}")
    
    # Process request
    response = await call_next(request)
    
    # Calculate duration
    duration = time.time() - start_time
    
    # Log response
    logger.info(
        f"Response: {request.method} {request.url.path} "
        f"- Status: {response.status_code} - Duration: {duration:.3f}s"
    )
    
    return response

# Include API router
app.include_router(api_router, prefix=api_settings.api_v1_prefix)

# Root endpoint
@app.get("/")
async def root():
    """
    Root endpoint - API information and health check.
    """
    return {
        "name": api_settings.app_name,
        "version": api_settings.app_version,
        "status": "running",
        "api_v1": api_settings.api_v1_prefix,
        "documentation": {
            "swagger": "/docs",
            "redoc": "/redoc",
            "openapi": "/openapi.json"
        },
        "health_check": f"{api_settings.api_v1_prefix}/system/health"
    }

# Health check endpoint (duplicate at root level for convenience)
@app.get("/health")
async def health():
    """Quick health check endpoint."""
    return {"status": "healthy"}

# Custom 404 handler
@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    """Custom 404 error handler."""
    return JSONResponse(
        status_code=404,
        content={
            "error": {
                "code": "NOT_FOUND",
                "message": f"Path {request.url.path} not found",
                "status_code": 404
            }
        }
    )

# Run the application
if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=api_settings.host,
        port=api_settings.port,
        reload=api_settings.reload,
        log_level=api_settings.log_level.lower()
    )
