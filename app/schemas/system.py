# app/schemas/system.py

from typing import Any, Optional

from pydantic import BaseModel, Field


class HealthCheckResponse(BaseModel):
    """Response model for health check"""

    status: str = Field(..., description="Overall system status")
    database: bool = Field(..., description="Database connectivity status")
    audio: bool = Field(..., description="Audio system status")
    tts: bool = Field(..., description="Text-to-speech status")
    parsely: bool = Field(..., description="Parsely service status")
    llm_provider: str = Field(..., description="Current LLM provider")
    whisper_model: str = Field(..., description="Current Whisper model")
    timestamp: str = Field(..., description="Health check timestamp")
    details: Optional[dict[str, Any]] = None


class SystemConfigResponse(BaseModel):
    """Response model for system configuration"""

    interview: dict[str, Any] = Field(..., description="Interview configuration")
    models: dict[str, str] = Field(..., description="Model configurations")
    audio: dict[str, Any] = Field(..., description="Audio settings")
    grading: dict[str, Any] = Field(..., description="Grading settings")
    directories: dict[str, str] = Field(..., description="Directory paths")
    api_version: str = Field(..., description="API version")


class AudioDeviceInfo(BaseModel):
    """Audio device information"""

    device_id: int
    name: str
    channels: int
    sample_rate: float


class AudioDevicesResponse(BaseModel):
    """Response with available audio devices"""

    input_devices: list[AudioDeviceInfo]
    default_device: Optional[int] = None
    total_devices: int


class TestAudioResponse(BaseModel):
    """Response for audio test"""

    audio_working: bool
    message: str
    detected_level: Optional[float] = None


class LLMProvidersResponse(BaseModel):
    """Response with available LLM providers"""

    current_provider: str
    available_providers: list[str]
    provider_details: dict[str, dict[str, Any]]


class APIInfoResponse(BaseModel):
    """API information response"""

    name: str
    version: str
    description: str
    endpoints_count: int
    rate_limit: Optional[dict[str, Any]] = None
    documentation_url: str = "/docs"


class ErrorResponse(BaseModel):
    """Standard error response"""

    error: dict[str, Any] = Field(
        ...,
        description="Error details",
        example={
            "code": "VALIDATION_ERROR",
            "message": "Invalid request data",
            "status_code": 422,
        },
    )


class MemoryUsageResponse(BaseModel):
    """Memory usage information"""

    memory_usage_mb: float
    memory_percent: float
    available_memory_mb: float
    active_sessions: int
    whisper_model_loaded: bool
    llm_client_active: bool


class SessionCleanupRequest(BaseModel):
    """Request to cleanup sessions"""

    session_ids: Optional[list[str]] = Field(
        None, description="Specific sessions to cleanup"
    )
    cleanup_all: bool = Field(False, description="Cleanup all sessions")
    force: bool = Field(False, description="Force cleanup even if active")


class SessionCleanupResponse(BaseModel):
    """Response after session cleanup"""

    cleaned_sessions: list[str]
    failed_cleanups: list[dict[str, str]]
    remaining_active: int


class TTSRequest(BaseModel):
    """Request for TTS generation"""

    text: str = Field(..., description="Text to convert to speech")
    voice: Optional[str] = Field(None, description="Voice to use for TTS")
    emotion: Optional[str] = Field(None, description="Emotion for TTS")
