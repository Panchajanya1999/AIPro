# utils/logger_config.py

import logging
import logging.handlers
import os
import sys
import warnings
from datetime import datetime

import urllib3
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Logging configuration from environment
LOG_DIR = os.getenv("LOG_DIR", "logs")
LOG_FILE_PREFIX = os.getenv("LOG_FILE_PREFIX", "aippro")
LOG_MAX_BYTES = int(os.getenv("LOG_MAX_BYTES", "10485760"))  # 10MB default
LOG_BACKUP_COUNT = int(os.getenv("LOG_BACKUP_COUNT", "5"))

# Define what we want to see in console during interview
ESSENTIAL_MESSAGES = [
    "Question",
    "Response",
    "Follow-up",
    "Grade",
    "Thank you",
    "Interview Panel Introduction",
    "score",
    "Average",
    "Found",
]


class InterviewFilter(logging.Filter):
    """Filter to show only essential interview messages in console"""

    def filter(self, record):
        # Always show ERROR and CRITICAL messages
        if record.levelno >= logging.ERROR:
            # But suppress specific known errors that aren't critical
            error_msg = str(record.getMessage()).lower()
            if any(
                suppress in error_msg
                for suppress in [
                    "certificate_verify_failed",
                    "ssl",
                    "posthog",
                    "connection lost",
                    "future exception",
                    "connectionreseterror",
                    "sslwantreaderror",
                    "aiohttp",
                ]
            ):
                return False

        # For INFO messages, only show essential ones
        if record.levelno == logging.INFO:
            message = record.getMessage()
            # Check if message contains any essential keywords
            return any(keyword in message for keyword in ESSENTIAL_MESSAGES)

        # Suppress WARNING and DEBUG in console
        return False


def suppress_warnings():
    """Suppress various warnings from libraries"""
    # Suppress all Python warnings
    warnings.filterwarnings("ignore")

    # Suppress SSL warnings
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    # Suppress specific warning categories
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    warnings.filterwarnings("ignore", category=FutureWarning)
    warnings.filterwarnings("ignore", category=DeprecationWarning)
    warnings.filterwarnings("ignore", category=UserWarning)

    # Environment variables to reduce noise
    os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"  # Suppress TensorFlow logs
    os.environ["PYTHONWARNINGS"] = "ignore"  # Ignore all Python warnings
    os.environ["TOKENIZERS_PARALLELISM"] = "false"  # Suppress tokenizer warnings


def setup_logging(log_level=logging.INFO, console_only_essential=True):
    """Configure logging for the entire application"""

    # Suppress warnings first
    suppress_warnings()
    
    # Get root logger
    root_logger = logging.getLogger()
    
    # Check if logging is already configured by looking for existing handlers
    if root_logger.handlers:
        # Logging already configured, just update level and return
        root_logger.setLevel(log_level)
        return root_logger

    # Create logs directory if it doesn't exist
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR)

    # Create formatters
    detailed_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s"
    )
    simple_formatter = logging.Formatter(
        "%(message)s"  # Just the message for console
    )

    # Create handlers
    # Console handler with filter for essential messages only
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(simple_formatter)
    if console_only_essential:
        console_handler.addFilter(InterviewFilter())

    # File handler with detailed format (keeps everything)
    file_handler = logging.handlers.RotatingFileHandler(
        os.path.join(
            LOG_DIR, f"{LOG_FILE_PREFIX}_{datetime.now().strftime('%Y%m%d')}.log"
        ),
        maxBytes=LOG_MAX_BYTES,
        backupCount=LOG_BACKUP_COUNT,
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(detailed_formatter)

    # Error file handler
    error_handler = logging.FileHandler(os.path.join(LOG_DIR, "errors.log"))
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(detailed_formatter)

    # Configure root logger
    root_logger.setLevel(log_level)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(error_handler)

    # Aggressively silence third-party loggers
    noisy_loggers = [
        "openai",
        "whisper",
        "edge_tts",
        "chromadb",
        "aiohttp",
        "asyncio",
        "urllib3",
        "requests",
        "httpx",
        "httpcore",
        "sentence_transformers",
        "transformers",
        "torch",
        "tqdm",
        "filelock",
        "huggingface_hub",
        "posthog",
        "backoff",
        "pdfplumber",
        "pdfminer",
        "PIL",
        "matplotlib",
        "absl",
        "tensorflow",
        "grpc",
        "h5py",
        "numba",
        "werkzeug",
        "azure",
        "concurrent.futures",
        "concurrent",
        "multiprocessing",
        "chardet",
    ]

    for logger_name in noisy_loggers:
        logger = logging.getLogger(logger_name)
        logger.setLevel(logging.CRITICAL)  # Only show CRITICAL errors
        logger.propagate = False  # Don't propagate to root logger

    # Special handling for specific problematic loggers
    logging.getLogger("chromadb.telemetry.posthog").disabled = True
    logging.getLogger("sentence_transformers.SentenceTransformer").setLevel(
        logging.CRITICAL
    )

    # Suppress stdout/stderr for certain operations
    class SuppressOutput:
        def __enter__(self):
            self._original_stdout = sys.stdout
            self._original_stderr = sys.stderr
            sys.stdout = open(os.devnull, "w")
            sys.stderr = open(os.devnull, "w")

        def __exit__(self, exc_type, exc_val, exc_tb):
            sys.stdout.close()
            sys.stderr.close()
            sys.stdout = self._original_stdout
            sys.stderr = self._original_stderr

    root_logger.suppress_output = SuppressOutput

    return root_logger


# Additional utility function to temporarily suppress all output
def quiet_mode():
    """Context manager to suppress all output temporarily"""

    class QuietMode:
        def __enter__(self):
            self._original_stdout = sys.stdout
            self._original_stderr = sys.stderr
            self._null = open(os.devnull, "w")
            sys.stdout = self._null
            sys.stderr = self._null
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            sys.stdout = self._original_stdout
            sys.stderr = self._original_stderr
            self._null.close()

    return QuietMode()
