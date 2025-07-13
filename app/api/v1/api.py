# app/api/v1/api.py

from fastapi import APIRouter

# Import all endpoint routers
from app.api.v1.endpoints import (
    interview,
    questions,
    grading,
    database,
    system
)

# Create main API router
api_router = APIRouter()

# Include all endpoint routers with their prefixes
api_router.include_router(
    interview.router,
    prefix="/interview",
    tags=["interview"]
)

api_router.include_router(
    questions.router,
    prefix="/questions",
    tags=["questions"]
)

api_router.include_router(
    grading.router,
    prefix="/grading",
    tags=["grading"]
)

api_router.include_router(
    database.router,
    prefix="/database",
    tags=["database"]
)

api_router.include_router(
    system.router,
    prefix="/system",
    tags=["system"]
)

# Root endpoint for API v1
@api_router.get("/")
async def root():
    """
    API v1 root endpoint.
    
    Returns basic information about the API version.
    """
    return {
        "message": "AIPPro Interview API v1",
        "version": "1.0.0",
        "endpoints": {
            "interview": "/api/v1/interview",
            "questions": "/api/v1/questions",
            "grading": "/api/v1/grading",
            "database": "/api/v1/database",
            "system": "/api/v1/system",
            "docs": "/docs",
            "redoc": "/redoc"
        }
    }
