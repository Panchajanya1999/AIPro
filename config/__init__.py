# config/__init__.py

"""
Configuration management for AIPPro Interview System
"""

from .config import InterviewConfig

# Create a singleton instance that can be imported
config = InterviewConfig.from_env()

__all__ = ["InterviewConfig", "config"]
