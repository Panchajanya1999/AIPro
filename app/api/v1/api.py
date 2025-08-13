# app/api/v1/api.py

from fastapi import APIRouter

# Import all endpoint routers
from app.api.v1.endpoints import auth, database, grading, interview, questions, system
from app.api.verification import endpoints as verification_endpoints

# Create main API router
api_router = APIRouter()

# Include all endpoint routers with their prefixes
api_router.include_router(interview.router, prefix="/interview")

api_router.include_router(questions.router, prefix="/questions")

api_router.include_router(grading.router, prefix="/grading")

api_router.include_router(database.router, prefix="/database")

api_router.include_router(system.router, prefix="/system")

api_router.include_router(verification_endpoints.router, prefix="/verification")

api_router.include_router(auth.router, prefix="/auth")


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
            "verification": "/api/v1/verification",
            "auth": "/api/v1/auth",
            "docs": "/docs",
            "redoc": "/redoc",
        },
    }
