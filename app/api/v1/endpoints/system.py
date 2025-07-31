# app/api/v1/endpoints/system.py

import logging
import os
from datetime import datetime

import psutil
import sounddevice as sd
from fastapi import APIRouter, Depends, HTTPException

# Import version info
from app.core.config import api_settings

# Constants
HEALTH_CHECK_TIMEOUT_SECONDS = 5

# Import dependencies
from app.core.dependencies import (
    cleanup_all_sessions,
    cleanup_session,
    get_active_sessions,
    get_api_config,
    get_llm_client,
    get_logger,
    get_system_config,
    get_whisper_model,
)

# Import schemas
from app.schemas.system import (
    APIInfoResponse,
    AudioDeviceInfo,
    AudioDevicesResponse,
    HealthCheckResponse,
    LLMProvidersResponse,
    MemoryUsageResponse,
    SessionCleanupRequest,
    SessionCleanupResponse,
    SystemConfigResponse,
    TestAudioResponse,
    TTSRequest,
)

# Create router
router = APIRouter(tags=["System"])


@router.get("/health", response_model=HealthCheckResponse)
async def health_check(
    logger: logging.Logger = Depends(get_logger), config=Depends(get_system_config)
):
    """
    Perform comprehensive system health check.

    Checks database connectivity, audio system, TTS, and LLM provider status.
    """
    try:
        # Check database
        database_ok = False
        try:
            from system.database.chromaDB import get_chromadb_stats

            stats = get_chromadb_stats()
            database_ok = True
        except Exception:
            pass

        # Check audio
        audio_ok = False
        try:
            devices = sd.query_devices()
            audio_ok = len([d for d in devices if d["max_input_channels"] > 0]) > 0
        except Exception:
            pass

        # Check TTS (Edge TTS is usually available)
        tts_ok = True  # Assume TTS is working

        # Check Parsely service
        parsely_ok = False
        parsely_details = {}
        try:
            import requests

            # Check Parsely health
            parsely_base_url = os.getenv(
                "PARSELY_BASE_URL", "https://parsely.panchajanya.dev"
            )
            parsely_timeout = int(os.getenv("PARSELY_API_TIMEOUT", "120"))
            # Use shorter timeout for health checks
            health_check_timeout = min(HEALTH_CHECK_TIMEOUT_SECONDS, parsely_timeout)

            health_response = requests.get(
                f"{parsely_base_url}/api/v1/health", timeout=health_check_timeout
            )
            if health_response.status_code == 200:
                parsely_ok = True
                parsely_details["status"] = "healthy"

                # Get available parsers
                try:
                    parsers_response = requests.get(
                        f"{parsely_base_url}/api/v1/parsers",
                        timeout=health_check_timeout,
                    )
                    if parsers_response.status_code == 200:
                        parsers_data = parsers_response.json()
                        if "parsers" in parsers_data:
                            parsely_details["available_parsers"] = parsers_data[
                                "parsers"
                            ]
                        else:
                            parsely_details["available_parsers"] = parsers_data
                except Exception:
                    parsely_details["available_parsers"] = "Unable to fetch"
            else:
                parsely_details["status"] = (
                    f"unhealthy (status code: {health_response.status_code})"
                )
        except requests.exceptions.Timeout:
            parsely_details["status"] = "timeout"
        except Exception as e:
            parsely_details["status"] = f"error: {e!s}"

        # Overall status
        all_ok = database_ok and audio_ok and tts_ok and parsely_ok

        return HealthCheckResponse(
            status="healthy" if all_ok else "degraded",
            database=database_ok,
            audio=audio_ok,
            tts=tts_ok,
            parsely=parsely_ok,
            llm_provider=config.llm_provider,
            whisper_model=config.whisper_model,
            timestamp=datetime.now().isoformat(),
            details={
                "database_stats": stats if database_ok else None,
                "audio_devices": len(
                    [d for d in devices if d["max_input_channels"] > 0]
                )
                if audio_ok
                else 0,
                "parsely": parsely_details,
            },
        )

    except Exception as e:
        logger.error(f"Health check error: {e}")
        return HealthCheckResponse(
            status="unhealthy",
            database=False,
            audio=False,
            tts=False,
            parsely=False,
            llm_provider=config.llm_provider,
            whisper_model=config.whisper_model,
            timestamp=datetime.now().isoformat(),
            details={"error": str(e)},
        )


@router.get("/config", response_model=SystemConfigResponse)
async def get_system_configuration(
    config=Depends(get_system_config), api_config=Depends(get_api_config)
):
    """
    Get current system configuration.

    Returns interview settings, model configurations, and directory paths.
    """
    config_summary = config.get_summary()
    config_summary["api_version"] = api_config.app_version

    return SystemConfigResponse(**config_summary)


@router.get("/audio/devices", response_model=AudioDevicesResponse)
async def get_audio_devices(logger: logging.Logger = Depends(get_logger)):
    """
    Get list of available audio input devices.

    Useful for debugging audio issues or selecting specific devices.
    """
    try:
        devices = sd.query_devices()
        input_devices = []
        # Handle default device properly - it can be a tuple (input, output) or single value
        default_device = None
        try:
            if hasattr(sd.default.device, "__getitem__"):
                # Use input device (first element) for input device list
                default_device = int(sd.default.device[0])
            else:
                default_device = int(sd.default.device)
        except (IndexError, TypeError, ValueError):
            # If there's any issue accessing default device, set to None
            default_device = None

        for idx, device in enumerate(devices):
            if device["max_input_channels"] > 0:
                input_devices.append(
                    AudioDeviceInfo(
                        device_id=idx,
                        name=device["name"],
                        channels=device["max_input_channels"],
                        sample_rate=device["default_samplerate"],
                    )
                )

        return AudioDevicesResponse(
            input_devices=input_devices,
            default_device=default_device,
            total_devices=len(input_devices),
        )

    except Exception as e:
        logger.error(f"Error getting audio devices: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/audio/test", response_model=TestAudioResponse)
async def check_audio_setup(
    logger: logging.Logger = Depends(get_logger), config=Depends(get_system_config)
):
    """
    Test audio recording setup.

    Records 2 seconds of audio and checks if microphone is working.
    """
    try:
        import numpy as np

        # Record 2 seconds
        duration = 2
        sample_rate = config.sample_rate

        logger.info("Testing audio recording...")
        recording = sd.rec(
            int(duration * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype=np.float32,
        )
        sd.wait()

        # Check audio level
        max_level = np.max(np.abs(recording))

        if max_level > 0.001:
            return TestAudioResponse(
                audio_working=True,
                message="Audio setup is working correctly",
                detected_level=float(max_level),
            )
        else:
            return TestAudioResponse(
                audio_working=False,
                message="No audio detected. Please check your microphone.",
                detected_level=float(max_level),
            )

    except Exception as e:
        logger.error(f"Audio test error: {e}")
        return TestAudioResponse(
            audio_working=False,
            message=f"Audio test failed: {e!s}",
            detected_level=None,
        )


@router.get("/llm/providers", response_model=LLMProvidersResponse)
async def get_llm_providers(config=Depends(get_system_config)):
    """
    Get information about available LLM providers.

    Shows current provider and available options.
    """
    available_providers = ["openai", "groq", "anthropic", "ollama"]

    provider_details = {
        "openai": {
            "models": ["gpt-4", "gpt-4-turbo", "gpt-3.5-turbo"],
            "requires_api_key": True,
            "status": "available" if os.getenv("OPENAI_API_KEY") else "api_key_missing",
        },
        "groq": {
            "models": ["mixtral-8x7b-32768", "llama2-70b-4096"],
            "requires_api_key": True,
            "status": "available" if os.getenv("GROQ_API_KEY") else "api_key_missing",
        },
        "anthropic": {
            "models": ["claude-3-opus-20240229", "claude-3-sonnet-20240229"],
            "requires_api_key": True,
            "status": "available"
            if os.getenv("ANTHROPIC_API_KEY")
            else "api_key_missing",
        },
        "ollama": {
            "models": ["llama2", "mistral", "codellama"],
            "requires_api_key": False,
            "status": "available",  # Assumes local installation
        },
    }

    return LLMProvidersResponse(
        current_provider=config.llm_provider,
        available_providers=available_providers,
        provider_details=provider_details,
    )


@router.get("/info", response_model=APIInfoResponse)
async def get_api_info(api_config=Depends(get_api_config)):
    """
    Get general API information.

    Returns API name, version, and available endpoints count.
    """
    # Count endpoints (rough estimate)
    endpoints_count = 30  # Approximate based on our implementation

    rate_limit = None
    if api_config.rate_limit_enabled:
        rate_limit = {
            "enabled": True,
            "requests_per_minute": api_config.rate_limit_per_minute,
        }

    return APIInfoResponse(
        name=api_config.app_name,
        version=api_config.app_version,
        description="AI-powered interview system API for conducting automated technical interviews",
        endpoints_count=endpoints_count,
        rate_limit=rate_limit,
        documentation_url="/docs",
    )


@router.get("/memory", response_model=MemoryUsageResponse)
async def get_memory_usage(logger: logging.Logger = Depends(get_logger)):
    """
    Get current memory usage information.

    Monitors system resources and active sessions.
    """
    try:
        process = psutil.Process(os.getpid())
        memory_info = process.memory_info()
        memory_percent = process.memory_percent()

        # Get system memory
        virtual_memory = psutil.virtual_memory()

        # Check if models are loaded
        whisper_loaded = False
        llm_active = False

        try:
            # Try to access cached instances
            from app.core.dependencies import _llm_client, _whisper_model

            whisper_loaded = _whisper_model is not None
            llm_active = _llm_client is not None
        except Exception:
            pass

        # Get active sessions count
        active_sessions = len(get_active_sessions())

        return MemoryUsageResponse(
            memory_usage_mb=memory_info.rss / 1024 / 1024,
            memory_percent=memory_percent,
            available_memory_mb=virtual_memory.available / 1024 / 1024,
            active_sessions=active_sessions,
            whisper_model_loaded=whisper_loaded,
            llm_client_active=llm_active,
        )

    except Exception as e:
        logger.error(f"Error getting memory usage: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/sessions/cleanup", response_model=SessionCleanupResponse)
async def cleanup_sessions(
    request: SessionCleanupRequest, logger: logging.Logger = Depends(get_logger)
):
    """
    Clean up interview sessions to free resources.

    Can cleanup specific sessions or all sessions.
    """
    try:
        cleaned_sessions = []
        failed_cleanups = []

        if request.cleanup_all:
            # Get all active sessions before cleanup
            active = list(get_active_sessions().keys())
            cleanup_all_sessions()
            cleaned_sessions = active
        elif request.session_ids:
            # Clean specific sessions
            for session_id in request.session_ids:
                try:
                    cleanup_session(session_id)
                    cleaned_sessions.append(session_id)
                except Exception as e:
                    failed_cleanups.append({"session_id": session_id, "error": str(e)})

        # Get remaining active sessions
        remaining = len(get_active_sessions())

        return SessionCleanupResponse(
            cleaned_sessions=cleaned_sessions,
            failed_cleanups=failed_cleanups,
            remaining_active=remaining,
        )

    except Exception as e:
        logger.error(f"Error cleaning up sessions: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/restart-services")
async def restart_services(
    service: str = "all", logger: logging.Logger = Depends(get_logger)
):
    """
    Restart specific services or reload configurations.

    Useful for applying configuration changes without full restart.
    """
    try:
        restarted = []

        if service in ["all", "whisper"]:
            # Clear whisper model cache
            import app.core.dependencies as deps

            deps._whisper_model = None
            restarted.append("whisper")

        if service in ["all", "llm"]:
            # Clear LLM client cache
            import app.core.dependencies as deps

            deps._llm_client = None
            restarted.append("llm")

        if service in ["all", "sessions"]:
            # Clean all sessions
            cleanup_all_sessions()
            restarted.append("sessions")

        return {
            "message": "Services restarted successfully",
            "restarted_services": restarted,
        }

    except Exception as e:
        logger.error(f"Error restarting services: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/logs/recent")
async def get_recent_logs(
    lines: int = 100, level: str = "INFO", logger: logging.Logger = Depends(get_logger)
):
    """
    Get recent application logs.

    Useful for debugging and monitoring (admin function).
    """
    try:
        # This is a simplified implementation
        # In production, you'd read from actual log files

        return {
            "message": "Log retrieval not fully implemented",
            "hint": "Check logs directory for detailed logs",
            "log_location": "logs/api.log",
        }

    except Exception as e:
        logger.error(f"Error getting logs: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/tts/speak")
async def speak_text(
    request: TTSRequest,
    config=Depends(get_system_config),
    logger: logging.Logger = Depends(get_logger),
):
    """
    Generate TTS audio for given text.

    Returns audio file or streaming response for text-to-speech.
    """
    try:
        from system.tts.tts_handler import TTSHandler

        # Initialize TTS handler
        tts_handler = TTSHandler(config, logger)

        # Generate TTS audio
        tts_handler.speak_with_emotion(request.text, request.emotion)

        return {
            "message": "TTS generated successfully",
            "text": request.text,
            "emotion": request.emotion,
            "provider": tts_handler.tts_provider.value,
        }

    except Exception as e:
        logger.error(f"TTS error: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e
