# Add to main.py or create memory_utils.py

import gc
import os

import psutil
from dotenv import load_dotenv

try:
    import whisper
except ImportError:
    whisper = None

# Load environment variables
load_dotenv()

# Memory configuration
DEFAULT_MEMORY_THRESHOLD_MB = int(os.getenv("MEMORY_THRESHOLD_MB", "1000"))
MEMORY_CHECK_INTERVAL = int(
    os.getenv("MEMORY_CHECK_INTERVAL", "3")
)  # Check every N questions


class MemoryManager:
    """Monitor and manage memory usage during interviews"""

    def __init__(self, threshold_mb=None):
        self.threshold_mb = threshold_mb or DEFAULT_MEMORY_THRESHOLD_MB
        self.process = psutil.Process(os.getpid())
        self.initial_memory = self.get_memory_usage()

    def get_memory_usage(self):
        """Get current memory usage in MB"""
        return self.process.memory_info().rss / 1024 / 1024

    def check_memory(self):
        """Check if memory usage is above threshold"""
        current_memory = self.get_memory_usage()
        memory_increase = current_memory - self.initial_memory

        if memory_increase > self.threshold_mb:
            print(f"Warning: Memory usage increased by {memory_increase:.1f} MB")
            return True
        return False

    def cleanup(self):
        """Force garbage collection and clear caches"""
        # Clear Whisper model cache if it exists
        if whisper and hasattr(whisper, "_MODELS"):
            whisper._MODELS.clear()

        # Force garbage collection
        gc.collect()

        # Log memory after cleanup
        after_memory = self.get_memory_usage()
        print(f"Memory after cleanup: {after_memory:.1f} MB")


# Usage in main loop:
# memory_manager = MemoryManager(threshold_mb=500)
#
# for i, question in enumerate(questions):
#     # ... interview logic ...
#
#     # Check memory every few questions
#     if i % 3 == 0 and memory_manager.check_memory():
#         memory_manager.cleanup()
