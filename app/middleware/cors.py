# app/middleware/cors.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import api_settings

def setup_cors(app: FastAPI) -> None:
    """
    Configure CORS middleware for the FastAPI application.
    
    Args:
        app: FastAPI application instance
    """
    app.add_middleware(
        CORSMiddleware,
        allow_origins=api_settings.cors_origins,
        allow_credentials=api_settings.cors_allow_credentials,
        allow_methods=api_settings.cors_allow_methods,
        allow_headers=api_settings.cors_allow_headers,
    )
    app.logger.info("CORS middleware configured with origins: %s", api_settings.cors_origins)