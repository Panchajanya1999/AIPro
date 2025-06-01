# tests/__init__.py

"""
Test suite for AIPPro Interview System

This package contains all unit tests, integration tests, and fixtures
for testing the AIPPro components.
"""

# This allows tests to import from the parent directory
import sys
from pathlib import Path

# Add the parent directory to the path so we can import our modules
sys.path.insert(0, str(Path(__file__).parent.parent))
