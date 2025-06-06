# utils/noise_suppressor.py

import io
import logging
import os

# Disable SSL verification for problematic libraries
import ssl
import sys
import warnings
from contextlib import contextmanager, redirect_stderr, redirect_stdout

ssl._create_default_https_context = ssl._create_unverified_context

# Environment variables to suppress various warnings
os.environ["PYTHONWARNINGS"] = "ignore"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["TQDM_DISABLE"] = "1"
os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"
os.environ["TRANSFORMERS_NO_ADVISORY_WARNINGS"] = "1"

# Disable ChromaDB telemetry
os.environ["ANONYMIZED_TELEMETRY"] = "false"
os.environ["CHROMA_TELEMETRY"] = "false"

# Suppress PostHog telemetry
os.environ["POSTHOG_DISABLED"] = "1"


@contextmanager
def suppress_stdout_stderr():
    """Context manager to suppress all stdout and stderr"""
    with open(os.devnull, "w") as null_file:
        old_stdout = sys.stdout
        old_stderr = sys.stderr
        try:
            sys.stdout = null_file
            sys.stderr = null_file
            yield
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr


@contextmanager
def suppress_specific_warnings():
    """Context manager to suppress specific warning types"""
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=RuntimeWarning)
        warnings.filterwarnings("ignore", category=UserWarning)
        warnings.filterwarnings("ignore", category=FutureWarning)
        warnings.filterwarnings("ignore", category=DeprecationWarning)
        warnings.filterwarnings("ignore", message=".*SSL.*")
        warnings.filterwarnings("ignore", message=".*certificate.*")
        warnings.filterwarnings("ignore", message=".*CropBox.*")
        warnings.filterwarnings("ignore", message=".*MediaBox.*")
        yield


@contextmanager
def quiet_chromadb():
    """Suppress ChromaDB initialization noise"""
    # Temporarily redirect stdout/stderr
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        # Disable specific loggers
        chromadb_loggers = [
            "chromadb",
            "chromadb.telemetry",
            "chromadb.telemetry.posthog",
            "chromadb.config",
            "sentence_transformers",
            "torch",
            "transformers",
        ]

        original_levels = {}
        for logger_name in chromadb_loggers:
            logger = logging.getLogger(logger_name)
            original_levels[logger_name] = logger.level
            logger.setLevel(logging.CRITICAL)

        try:
            yield
        finally:
            # Restore original levels
            for logger_name, level in original_levels.items():
                logging.getLogger(logger_name).setLevel(level)


@contextmanager
def quiet_whisper():
    """Suppress Whisper model loading messages"""
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        whisper_logger = logging.getLogger("whisper")
        original_level = whisper_logger.level
        whisper_logger.setLevel(logging.ERROR)
        try:
            yield
        finally:
            whisper_logger.setLevel(original_level)


@contextmanager
def quiet_edge_tts():
    """Suppress Edge TTS connection errors"""
    edge_loggers = ["edge_tts", "aiohttp", "asyncio"]
    original_levels = {}

    for logger_name in edge_loggers:
        logger = logging.getLogger(logger_name)
        original_levels[logger_name] = logger.level
        logger.setLevel(logging.CRITICAL)

    try:
        yield
    finally:
        for logger_name, level in original_levels.items():
            logging.getLogger(logger_name).setLevel(level)


def initialize_quiet_mode():
    """Initialize all suppressions at startup"""
    # Set up warnings
    warnings.filterwarnings("ignore")

    # Configure logging for noisy libraries
    noisy_loggers = [
        "chromadb",
        "chromadb.telemetry",
        "chromadb.telemetry.posthog",
        "sentence_transformers",
        "transformers",
        "torch",
        "tqdm",
        "urllib3",
        "requests",
        "aiohttp",
        "asyncio",
        "posthog",
        "backoff",
        "pdfplumber",
        "pdfminer",
        "filelock",
        "huggingface_hub",
    ]

    for logger_name in noisy_loggers:
        logging.getLogger(logger_name).setLevel(logging.CRITICAL)

    # Disable specific features that cause noise
    try:
        import chromadb.telemetry as telemetry

        telemetry.posthog = None
    except (ImportError, AttributeError):
        pass

    # Suppress SSL warnings
    import urllib3

    urllib3.disable_warnings()


# Auto-initialize on import
initialize_quiet_mode()
