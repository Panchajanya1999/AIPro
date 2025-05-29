# utils/resource_manager.py

import contextlib
import tempfile
import shutil
import os
import glob
import pygame
import logging
from typing import List, Optional
import atexit

logger = logging.getLogger(__name__)

class ResourceManager:
    """Manages temporary files and system resources for interview sessions"""
    
    def __init__(self):
        self.temp_files: List[str] = []
        self.temp_dirs: List[str] = []
        self._pygame_initialized = False
        
        # Register cleanup on program exit
        atexit.register(self._emergency_cleanup)
    
    def add_temp_file(self, filepath: str):
        """Register a temporary file for cleanup"""
        if filepath and os.path.exists(filepath):
            self.temp_files.append(filepath)
            logger.debug(f"Registered temp file: {filepath}")
    
    def add_temp_dir(self, dirpath: str):
        """Register a temporary directory for cleanup"""
        if dirpath and os.path.exists(dirpath):
            self.temp_dirs.append(dirpath)
            logger.debug(f"Registered temp directory: {dirpath}")
    
    def init_pygame(self):
        """Initialize pygame mixer if needed"""
        if not pygame.mixer.get_init():
            pygame.mixer.init()
            self._pygame_initialized = True
            logger.info("Pygame mixer initialized")
    
    def cleanup_pygame(self):
        """Properly shut down pygame mixer"""
        try:
            if pygame.mixer.get_init():
                # Stop any playing sounds
                pygame.mixer.music.stop()
                pygame.mixer.quit()
                logger.info("Pygame mixer shut down")
        except Exception as e:
            logger.warning(f"Error shutting down pygame: {e}")
    
    def cleanup_files(self):
        """Clean up all registered temporary files"""
        for temp_file in self.temp_files:
            try:
                if os.path.exists(temp_file):
                    # If it's an audio file being used by pygame, unload it first
                    if temp_file.endswith(('.mp3', '.wav', '.ogg')):
                        try:
                            pygame.mixer.music.unload()
                        except:
                            pass
                    
                    os.remove(temp_file)
                    logger.debug(f"Removed temp file: {temp_file}")
            except Exception as e:
                logger.warning(f"Could not remove {temp_file}: {e}")
        
        # Clear the list
        self.temp_files.clear()
    
    def cleanup_dirs(self):
        """Clean up all registered temporary directories"""
        for temp_dir in self.temp_dirs:
            try:
                if os.path.exists(temp_dir):
                    shutil.rmtree(temp_dir)
                    logger.debug(f"Removed temp directory: {temp_dir}")
            except Exception as e:
                logger.warning(f"Could not remove directory {temp_dir}: {e}")
        
        # Clear the list
        self.temp_dirs.clear()
    
    def cleanup_pattern_files(self, patterns: List[str] = None):
        """Clean up files matching specific patterns"""
        if patterns is None:
            patterns = ["temp_*.wav", "temp_*.mp3", "temp_edge_tts*.mp3", "temp_recording*.wav"]
        
        for pattern in patterns:
            for file in glob.glob(pattern):
                try:
                    os.remove(file)
                    logger.debug(f"Removed pattern file: {file}")
                except Exception as e:
                    logger.warning(f"Could not remove {file}: {e}")
    
    def _emergency_cleanup(self):
        """Emergency cleanup called on program exit"""
        try:
            self.cleanup_files()
            self.cleanup_dirs()
            self.cleanup_pattern_files()
            self.cleanup_pygame()
        except Exception as e:
            # Don't raise exceptions in atexit handler
            print(f"Emergency cleanup error: {e}")
    
    def full_cleanup(self):
        """Perform full cleanup of all resources"""
        logger.info("Starting full resource cleanup")
        self.cleanup_files()
        self.cleanup_dirs()
        self.cleanup_pattern_files()
        self.cleanup_pygame()
        logger.info("Resource cleanup completed")


@contextlib.contextmanager
def interview_resources():
    """Context manager for interview resources cleanup"""
    manager = ResourceManager()
    
    try:
        # Initialize pygame if needed
        manager.init_pygame()
        
        # Yield the manager so the main code can register files
        yield manager
        
    except Exception as e:
        logger.error(f"Error in interview resources context: {e}")
        raise
    
    finally:
        # Always perform cleanup
        manager.full_cleanup()


@contextlib.contextmanager
def managed_temp_file(suffix=None, prefix='temp_', dir=None, delete=True):
    """Context manager for a single temporary file with automatic cleanup"""
    temp_file = None
    try:
        # Create a named temporary file
        with tempfile.NamedTemporaryFile(suffix=suffix, prefix=prefix, dir=dir, delete=False) as tf:
            temp_file = tf.name
        
        yield temp_file
        
    finally:
        if delete and temp_file and os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except Exception as e:
                logger.warning(f"Could not remove temp file {temp_file}: {e}")


# Utility function for audio file cleanup
def cleanup_audio_files(directory: str = ".", max_age_hours: int = 24):
    """
    Clean up old audio files that might have been left behind
    
    Args:
        directory: Directory to clean
        max_age_hours: Remove files older than this many hours
    """
    import time
    
    current_time = time.time()
    max_age_seconds = max_age_hours * 3600
    
    patterns = ["temp_*.wav", "temp_*.mp3", "*.tmp"]
    cleaned_count = 0
    
    for pattern in patterns:
        for file_path in glob.glob(os.path.join(directory, pattern)):
            try:
                file_age = current_time - os.path.getmtime(file_path)
                if file_age > max_age_seconds:
                    os.remove(file_path)
                    cleaned_count += 1
                    logger.info(f"Cleaned old file: {file_path}")
            except Exception as e:
                logger.warning(f"Could not clean {file_path}: {e}")
    
    if cleaned_count > 0:
        logger.info(f"Cleaned {cleaned_count} old temporary files")
    
    return cleaned_count
