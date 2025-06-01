# tests/conftest.py

"""
Shared pytest fixtures and configuration for AIPPro tests.

This file is automatically loaded by pytest and provides common fixtures
that can be used across all test files.
"""

import pytest
import os
import tempfile
import shutil
from unittest.mock import MagicMock, patch, mock_open
from pathlib import Path
import numpy as np
from datetime import datetime
import json

# Add parent directory to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

# ===== Configuration Fixtures =====

@pytest.fixture
def mock_config():
    """Mock configuration object with default test values"""
    config = MagicMock()
    
    # Audio settings
    config.sample_rate = 16000
    config.temp_wav_file = "temp_recording.wav"
    
    # Interview settings
    config.num_questions = 3
    config.multi_voice_enabled = False
    config.interview_mode = "normal"
    
    # Model settings
    config.openai_model = "gpt-4"
    config.whisper_model = "base"
    config.embedding_model = "all-MiniLM-L6-v2"
    
    # Voice settings
    config.default_voice = "en-US-JennyNeural"
    config.voice_rate = "+10%"
    config.voice_volume = "+0%"
    
    # File paths
    config.resources_dir = "resources"
    config.output_dir = "out"
    config.database_dir = "databases"
    config.transcript_file = "interview_transcript.txt"
    
    # Grading settings
    config.min_grade = 0
    config.max_grade = 10
    config.default_grade = 5
    config.high_quality_threshold = 8
    
    # Database settings
    config.max_similar_responses = 3
    config.max_similar_candidates = 3
    
    # Validation
    config.validate.return_value = True
    
    return config


# ===== External Service Mocks =====

@pytest.fixture
def mock_openai_client():
    """Mock OpenAI client with common responses"""
    with patch('openai.OpenAI') as mock_class:
        client = MagicMock()
        
        # Default response for chat completions
        response = MagicMock()
        response.choices = [MagicMock()]
        response.choices[0].message.content = "Default test response"
        
        client.chat.completions.create.return_value = response
        mock_class.return_value = client
        
        yield client


@pytest.fixture
def mock_whisper_model():
    """Mock Whisper model for audio transcription"""
    with patch('whisper.load_model') as mock_load:
        model = MagicMock()
        
        # Default transcription result
        model.transcribe.return_value = {
            "text": "This is a test transcription.",
            "segments": [{"start": 0, "end": 2, "text": "This is a test transcription.", "confidence": 0.95}]
        }
        
        mock_load.return_value = model
        yield model


@pytest.fixture
def mock_chromadb_client():
    """Mock ChromaDB client with collections"""
    with patch('chromadb.PersistentClient') as mock_class:
        client = MagicMock()
        
        # Mock collections
        questions_collection = MagicMock()
        responses_collection = MagicMock()
        
        # Collection behaviors
        questions_collection.count.return_value = 10
        questions_collection.query.return_value = {
            "documents": [["What is Python?", "Explain OOP concepts."]],
            "metadatas": [[{"job_title": "Python Developer"}, {"job_title": "Python Developer"}]]
        }
        
        responses_collection.count.return_value = 5
        responses_collection.query.return_value = {
            "documents": [["Python is a high-level programming language."]],
            "metadatas": [[{"grade": 8, "candidate_id": "test123"}]]
        }
        
        client.get_or_create_collection.side_effect = lambda name, **kwargs: {
            "standard_questions": questions_collection,
            "candidate_responses": responses_collection
        }.get(name, MagicMock())
        
        mock_class.return_value = client
        yield client, questions_collection, responses_collection


@pytest.fixture
def mock_edge_tts():
    """Mock Edge TTS for text-to-speech"""
    with patch('edge_tts.Communicate') as mock_communicate:
        instance = MagicMock()
        instance.save = MagicMock(return_value=None)
        mock_communicate.return_value = instance
        yield mock_communicate


@pytest.fixture
def mock_pygame():
    """Mock pygame for audio playback"""
    with patch('pygame.mixer.init') as mock_init, \
         patch('pygame.mixer.music.load') as mock_load, \
         patch('pygame.mixer.music.play') as mock_play, \
         patch('pygame.mixer.music.get_busy', return_value=False) as mock_busy, \
         patch('pygame.mixer.get_init', return_value=True) as mock_get_init:
        
        yield {
            'init': mock_init,
            'load': mock_load,
            'play': mock_play,
            'get_busy': mock_busy,
            'get_init': mock_get_init
        }


@pytest.fixture
def mock_sounddevice():
    """Mock sounddevice for audio recording"""
    with patch('sounddevice.InputStream') as mock_stream, \
         patch('sounddevice.query_devices') as mock_devices:
        
        # Mock device list
        mock_devices.return_value = [
            {'name': 'Built-in Microphone', 'max_input_channels': 2, 'default_samplerate': 44100},
            {'name': 'USB Microphone', 'max_input_channels': 1, 'default_samplerate': 48000}
        ]
        
        yield {
            'stream': mock_stream,
            'devices': mock_devices
        }


# ===== Sample Data Fixtures =====

@pytest.fixture
def sample_jd():
    """Sample job description that passes validation"""
    return """Job Title: Python Developer (Fresher)

Job Description:
We are seeking a motivated Python Developer (Fresher) to join our team.

Responsibilities:
- Write clean and maintainable Python code
- Debug and fix basic errors in Python scripts
- Work on tasks involving data manipulation
- Collaborate with team members

Required Skills:
- Proficiency in core Python concepts
- Understanding of basic data structures
- Familiarity with file I/O operations
- Problem-solving skills

Requirements:
- B.E./B.Tech in Computer Science or related field
- Academic projects involving Python
- No prior professional experience required

Location: Remote/Hybrid"""


@pytest.fixture
def sample_resume():
    """Sample resume text that passes validation"""
    return """Rajesh Kumar
Python Developer Fresher

Email: rajesh.kumar@email.com
Phone: +91-9876543210

Education:
B.Tech in Computer Science
ABC University, 2023
CGPA: 8.5/10

Skills:
- Python Programming
- Data Structures and Algorithms  
- Basic Web Development (HTML, CSS)
- SQL Basics
- Git Version Control

Projects:
1. Student Management System (Python, SQLite)
   - Developed a CLI application for managing student records
   - Implemented CRUD operations
   - Used SQLite for data persistence

2. Weather Data Analyzer (Python, Pandas)
   - Created a script to analyze weather patterns
   - Used Pandas for data manipulation
   - Generated visualizations with Matplotlib

Academic Achievements:
- First place in college coding competition
- Completed Python certification from Coursera

Languages:
- English (Fluent)
- Hindi (Native)
"""


@pytest.fixture
def sample_audio_data():
    """Generate sample audio data for testing"""
    # 2 seconds of audio at 16kHz
    duration = 2.0
    sample_rate = 16000
    t = np.linspace(0, duration, int(sample_rate * duration))
    
    # Generate a 440Hz sine wave (A4 note)
    frequency = 440
    audio = 0.5 * np.sin(2 * np.pi * frequency * t)
    
    # Add some noise
    noise = 0.05 * np.random.randn(len(t))
    audio += noise
    
    return audio.astype(np.float32)


@pytest.fixture
def sample_questions():
    """Sample interview questions"""
    return [
        "Can you explain the difference between a list and a tuple in Python?",
        "How do you handle exceptions in Python? Give an example.",
        "What is your understanding of object-oriented programming in Python?",
        "Describe a Python project you've worked on and the challenges you faced.",
        "How would you optimize a Python script that's running slowly?"
    ]


@pytest.fixture
def sample_responses():
    """Sample candidate responses"""
    return [
        "A list is mutable and can be modified after creation, while a tuple is immutable. Lists use square brackets [], tuples use parentheses ().",
        "I use try-except blocks to handle exceptions. For example, try: file = open('data.txt') except FileNotFoundError: print('File not found').",
        "OOP in Python involves classes and objects. It includes concepts like inheritance, encapsulation, and polymorphism.",
        "I worked on a student management system using Python and SQLite. The main challenge was handling concurrent database access.",
        "To optimize Python code, I would profile it first using cProfile, then optimize bottlenecks using techniques like list comprehensions and avoiding global variables."
    ]


# ===== Temporary Directory Fixtures =====

@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files"""
    temp_path = tempfile.mkdtemp()
    yield temp_path
    # Cleanup after test
    shutil.rmtree(temp_path, ignore_errors=True)


@pytest.fixture
def temp_audio_file(temp_dir):
    """Create a temporary audio file path"""
    return os.path.join(temp_dir, "test_audio.wav")


@pytest.fixture
def temp_pdf_file(temp_dir, sample_resume):
    """Create a temporary PDF file with resume content"""
    # For testing, we'll create a text file that mimics PDF behavior
    pdf_path = os.path.join(temp_dir, "test_resume.pdf")
    with open(pdf_path, 'w') as f:
        f.write(sample_resume)
    return pdf_path


# ===== Database Fixtures =====

@pytest.fixture
def mock_db_session():
    """Mock database session"""
    with patch('db.get_session') as mock_get_session:
        session = MagicMock()
        
        # Mock context manager
        mock_context = MagicMock()
        mock_context.__enter__.return_value = session
        mock_context.__exit__.return_value = None
        
        mock_get_session.return_value = mock_context
        yield session


@pytest.fixture
def mock_interview_session_data():
    """Sample interview session data"""
    return {
        "session_id": "12345678-1234-5678-1234-567812345678",
        "candidate_id": "abc12345",
        "candidate_name": "Rajesh Kumar",
        "candidate_email": "rajesh.kumar@interview.local",
        "job_title": "Python Developer",
        "status": "completed",
        "questions": [
            {
                "question_number": 1,
                "question": "What is Python?",
                "response": "Python is a high-level programming language.",
                "follow_up": "Can you give examples of Python use cases?",
                "follow_up_response": "Web development, data science, automation.",
                "grade": 8
            }
        ],
        "average_grade": 8.0,
        "duration_seconds": 1200,
        "timestamp": datetime.now().isoformat()
    }


# ===== Helper Fixtures =====

@pytest.fixture
def mock_logger():
    """Mock logger for testing logging calls"""
    logger = MagicMock()
    logger.info = MagicMock()
    logger.warning = MagicMock()
    logger.error = MagicMock()
    logger.debug = MagicMock()
    return logger


@pytest.fixture
def capture_stdout():
    """Capture stdout for testing print statements"""
    import io
    import sys
    
    old_stdout = sys.stdout
    sys.stdout = buffer = io.StringIO()
    
    yield buffer
    
    sys.stdout = old_stdout


@pytest.fixture(autouse=True)
def reset_environment():
    """Reset environment variables before each test"""
    original_env = os.environ.copy()
    yield
    os.environ.clear()
    os.environ.update(original_env)


@pytest.fixture
def mock_time():
    """Mock time.time() for consistent timing tests"""
    with patch('time.time') as mock_time:
        mock_time.return_value = 1234567890.0
        yield mock_time


# ===== Pytest Configuration =====

def pytest_configure(config):
    """Configure pytest with custom markers"""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "requires_api: marks tests that require API keys"
    )
    config.addinivalue_line(
        "markers", "audio: marks tests that involve audio processing"
    )
    config.addinivalue_line(
        "markers", "database: marks tests that involve database operations"
    )


# ===== Test Utilities =====

@pytest.fixture
def assert_called_with_partial():
    """Helper to assert mock was called with arguments containing certain values"""
    def _assert_called_with_partial(mock_obj, **expected_kwargs):
        """Assert that mock was called with arguments containing expected values"""
        assert mock_obj.called, f"Expected {mock_obj} to be called"
        
        actual_kwargs = mock_obj.call_args.kwargs
        for key, expected_value in expected_kwargs.items():
            assert key in actual_kwargs, f"Expected key '{key}' in call arguments"
            if isinstance(expected_value, str) and isinstance(actual_kwargs[key], str):
                assert expected_value in actual_kwargs[key], \
                    f"Expected '{expected_value}' to be in {actual_kwargs[key]}"
            else:
                assert actual_kwargs[key] == expected_value, \
                    f"Expected {key}={expected_value}, got {key}={actual_kwargs[key]}"
    
    return _assert_called_with_partial


@pytest.fixture
def create_mock_file():
    """Helper to create mock file objects"""
    def _create_mock_file(content):
        return mock_open(read_data=content)
    return _create_mock_file
