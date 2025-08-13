# app/core/config.py

import os
from typing import Optional

from dotenv import load_dotenv
from pydantic_settings import BaseSettings

# Load environment variables
load_dotenv()


class APISettings(BaseSettings):
    """API-specific configuration settings"""

    # API Settings
    app_name: str = "AIPPro Interview API"
    app_version: str = "1.0.0"
    api_v1_prefix: str = "/api/v1"

    # Server Settings
    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = True  # Set to False in production

    # CORS Settings
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:8080",
        "http://127.0.0.1:3000",
        "*",
    ]
    cors_allow_credentials: bool = True
    cors_allow_methods: list[str] = ["*"]
    cors_allow_headers: list[str] = ["*"]

    # File Upload Settings
    max_upload_size: int = 10 * 1024 * 1024  # 10MB
    allowed_resume_extensions: list[str] = [".pdf", ".doc", ".docx"]
    allowed_audio_extensions: list[str] = [".wav", ".mp3", ".m4a", ".webm"]

    # Temporary File Settings
    temp_upload_dir: str = "temp_uploads"
    cleanup_temp_files: bool = True

    # Session Settings
    session_timeout_minutes: int = 60  # Interview session timeout
    max_concurrent_sessions: int = 10

    # API Rate Limiting
    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 60

    # Logging
    log_level: str = "INFO"
    log_file: str = "logs/api.log"

    # Security
    api_key_enabled: bool = False  # Enable when auth is implemented
    api_keys: list[str] = []  # Add API keys when auth is implemented

    # Interview Settings (from existing config)
    # These will connect to your existing configuration
    resources_dir: str = os.getenv("RESOURCES_DIR", "resources")
    output_dir: str = os.getenv("OUTPUT_DIR", "out")
    database_dir: str = os.getenv("DATABASE_DIR", "databases")

    class Config:
        env_prefix = "AIPPRO_API_"  # Prefix for environment variables
        case_sensitive = False


# Create global settings instance
api_settings = APISettings()


# Helper functions
def get_api_settings() -> APISettings:
    """Get API settings instance"""
    return api_settings


def ensure_directories():
    """Ensure required directories exist"""
    directories = [
        api_settings.temp_upload_dir,
        os.path.dirname(api_settings.log_file),
    ]

    for directory in directories:
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)


# Create directories on import
ensure_directories()
