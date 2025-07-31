# Claude Development Guidelines for AIPro

This document serves as the comprehensive guide for Claude when working on the AIPro Interview System. It contains all necessary information about the project structure, development standards, and guidelines to ensure consistent and high-quality contributions.

## 🎯 Project Overview

**AIPro** is an AI-powered technical interview system that automates the interview process using advanced AI technologies:

- **Interview Engine**: Conducts technical interviews with voice interaction
- **Multi-LLM Support**: Works with OpenAI, Groq, Anthropic, and Ollama
- **Speech Processing**: Whisper STT for transcription, Edge/OpenAI TTS for voice synthesis
- **Resume Parsing**: Parsely API integration for intelligent resume analysis
- **Vector Database**: ChromaDB for question management and similarity search
- **Full-Stack Application**: FastAPI backend with vanilla JS frontend
- **Persistent Storage**: PostgreSQL for interview data and session management

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (Web UI)                         │
│                    HTML/CSS/JavaScript                           │
└────────────────────┬────────────────────────────────────────────┘
                     │ HTTP/REST API
┌────────────────────▼────────────────────────────────────────────┐
│                    FastAPI Backend (app/)                        │
│  ┌─────────────┐ ┌──────────────┐ ┌──────────────────────────┐ │
│  │   Endpoints │ │   Schemas    │ │     Dependencies         │ │
│  │   (API v1)  │ │  (Pydantic)  │ │  (Session Management)    │ │
│  └──────┬──────┘ └──────────────┘ └──────────────────────────┘ │
└─────────┼───────────────────────────────────────────────────────┘
          │
┌─────────▼───────────────────────────────────────────────────────┐
│                    Core System (system/)                         │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌──────────────┐ │
│  │ Interview  │ │   Audio    │ │    TTS     │ │Resume Parser │ │
│  │  Session   │ │ Processing │ │  Synthesis │ │  (Parsely)   │ │
│  └────────────┘ └────────────┘ └────────────┘ └──────────────┘ │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌──────────────┐ │
│  │    LLM     │ │   Vector   │ │    File    │ │Verification  │ │
│  │ Providers  │ │  Database  │ │  Handling  │ │  (Liveness)  │ │
│  └────────────┘ └────────────┘ └────────────┘ └──────────────┘ │
└─────────────────────────────────────────────────────────────────┘
          │
┌─────────▼───────────────────────────────────────────────────────┐
│                    Data Layer (db/)                              │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐                  │
│  │PostgreSQL  │ │  ChromaDB  │ │   Models   │                  │
│  │(Persistent)│ │  (Vector)  │ │(SQLAlchemy)│                  │
│  └────────────┘ └────────────┘ └────────────┘                  │
└─────────────────────────────────────────────────────────────────┘
```

## 📁 Complete Project Structure

```
aippro/
├── .github/
│   └── workflows/
│       └── claude.yml              # Claude PR Assistant workflow
├── app/                            # FastAPI application layer
│   ├── __init__.py
│   ├── main.py                     # FastAPI app initialization
│   ├── api/
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── api.py              # Main API router
│   │       └── endpoints/          # API endpoints
│   │           ├── __init__.py
│   │           ├── database.py     # Database management endpoints
│   │           ├── grading.py      # Response grading endpoints
│   │           ├── interview.py    # Interview session endpoints
│   │           ├── questions.py    # Question generation endpoints
│   │           ├── system.py       # System health/status endpoints
│   │           └── verification.py # Liveness verification endpoints
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py               # API configuration
│   │   ├── dependencies.py         # Shared dependencies
│   │   └── exceptions.py           # Custom exceptions
│   ├── middleware/
│   │   ├── __init__.py
│   │   └── cors.py                 # CORS configuration
│   ├── schemas/                    # Pydantic models
│   │   ├── __init__.py
│   │   ├── database.py
│   │   ├── grading.py
│   │   ├── interview.py
│   │   ├── questions.py
│   │   ├── system.py
│   │   └── verification.py
│   └── README.md                   # API documentation
├── config/                         # Configuration management
│   ├── __init__.py
│   └── config.py                   # Centralized configuration
├── databases/                      # Database storage (auto-created)
│   └── chroma_db/                  # ChromaDB vector database files
├── db/                             # Database layer
│   ├── __init__.py
│   ├── config.py                   # Database configuration
│   ├── crud.py                     # CRUD operations
│   ├── init_db.py                  # Database initialization
│   ├── models.py                   # SQLAlchemy models
│   ├── README.md                   # Database setup guide
│   ├── setup_postgres.sh           # PostgreSQL setup script
│   └── migrations/                 # Alembic migrations
│       ├── alembic.ini
│       ├── env.py
│       ├── script.py.mako
│       └── versions/
├── frontend/                       # Web UI
│   ├── index.html                  # Main application page
│   ├── assets/
│   │   ├── css/
│   │   │   ├── style.css          # Main styles
│   │   │   └── components.css     # Component styles
│   │   └── js/
│   │       ├── api.js             # API client
│   │       ├── app.js             # Main application logic
│   │       └── components.js      # UI components
│   └── README.md                   # Frontend documentation
├── logs/                           # Application logs (auto-created)
│   ├── aippro_YYYYMMDD.log        # Daily logs
│   ├── api.log                    # API server logs
│   └── errors.log                 # Error logs
├── management/                     # Management tools
│   └── check_chromaDB.py          # Database status checker
├── out/                            # Interview output files
│   └── [candidate_id_name]/       # Individual candidate directories
│       ├── [timestamp]_audio.wav
│       ├── [timestamp]_metadata.json
│       ├── [timestamp]_parsed_resume.json
│       └── [timestamp]_transcript.txt
├── resources/                      # Input files
│   ├── jd.txt                     # Job description
│   └── resume.pdf                 # Candidate resume
├── system/                         # Core system modules
│   ├── __init__.py
│   ├── audio/
│   │   ├── __init__.py
│   │   └── audio_handler.py       # Audio recording/processing
│   ├── database/
│   │   ├── __init__.py
│   │   ├── chromaDB.py            # ChromaDB integration
│   │   └── db_integration.py      # PostgreSQL integration
│   ├── file_handling/
│   │   ├── __init__.py
│   │   └── file_handlers.py       # File processing utilities
│   ├── interview/
│   │   ├── __init__.py
│   │   └── interview_session.py   # Interview session management
│   ├── llm_providers/
│   │   ├── __init__.py
│   │   ├── base.py                # Base LLM interface
│   │   ├── factory.py             # LLM provider factory
│   │   ├── anthropic_llm.py       # Anthropic Claude integration
│   │   ├── groq_llm.py            # Groq integration
│   │   ├── ollama_llm.py          # Ollama integration
│   │   ├── openai_llm.py          # OpenAI integration
│   │   ├── README.md              # LLM provider documentation
│   │   └── test_llm_providers.py  # Provider testing script
│   ├── resume_parser/
│   │   ├── __init__.py
│   │   └── parsely_client.py      # Parsely API client
│   ├── tts/
│   │   ├── __init__.py
│   │   └── tts_handler.py         # TTS synthesis handler
│   ├── utils/
│   │   ├── __init__.py
│   │   └── unique_identifier.py   # ID generation utilities
│   └── verification/
│       ├── __init__.py
│       ├── liveness_detector.py   # Liveness detection
│       └── resources/             # Verification resources
├── temp_uploads/                   # Temporary file storage (auto-created)
├── utils/                          # Utility modules
│   ├── __init__.py
│   ├── audio/
│   │   ├── __init__.py
│   │   └── noise_suppressor.py   # Audio noise suppression
│   ├── logging/
│   │   ├── __init__.py
│   │   └── logger_config.py      # Logging configuration
│   ├── memory/
│   │   ├── __init__.py
│   │   └── memory_utils.py       # Memory management
│   ├── resources/
│   │   ├── __init__.py
│   │   └── resource_manager.py   # Resource cleanup
│   └── validation/
│       ├── __init__.py
│       └── validation.py         # Input validation
├── voice/                          # Voice modules (legacy)
│   ├── __init__.py
│   ├── edgeTTS.py                # Single voice TTS
│   └── multiedgeTTS.py           # Multi-voice panel TTS
├── .env                           # Environment variables (create from .env.example)
├── .env.example                   # Example environment file
├── .gitignore                     # Git ignore file
├── alembic.ini                    # Alembic configuration
├── CLAUDE.md                      # This file
├── main.py                        # CLI entry point
├── README.md                      # Project documentation
├── requirements.txt               # Core dependencies
├── requirements_api.txt           # API dependencies
├── requirements_db.txt            # Database dependencies
├── run_api.py                     # API server launcher
└── setup_db.py                    # Database setup script
```

## 🔧 Development Standards

### Code Quality Requirements

**IMPORTANT**: Before pushing any code changes, you MUST run `ruff` to ensure code quality and consistency:

```bash
# Check code for issues
ruff check .

# Auto-fix fixable issues
ruff check --fix .

# Format code
ruff format .
```

### Pre-Push Checklist

1. **Run ruff checks**:
   ```bash
   ruff check . && ruff format .
   ```

2. **Run tests** (if applicable):
   ```bash
   pytest tests/
   ```

3. **Update CLAUDE.md** if you've added/removed files:
   - Update the project structure tree
   - Add any new configuration requirements
   - Document new external services

4. **Check for sensitive data**:
   - No API keys in code
   - No hardcoded credentials
   - Use environment variables

### Python Code Standards

```python
# Good Example - Following Standards
from typing import Optional, Dict, List
import logging

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from system.llm_providers.factory import get_llm_provider
from utils.logging.logger_config import get_logger

logger = get_logger(__name__)


class InterviewService:
    """Service for managing interview sessions."""
    
    def __init__(self, db: Session):
        self.db = db
        self.llm = get_llm_provider()
        
    async def create_session(
        self, 
        job_description: str,
        resume_data: Dict[str, any]
    ) -> Optional[str]:
        """
        Create a new interview session.
        
        Args:
            job_description: Job description text
            resume_data: Parsed resume data
            
        Returns:
            Session ID if successful, None otherwise
        """
        try:
            # Implementation here
            logger.info(f"Creating session for {resume_data.get('name', 'Unknown')}")
            # ...
        except Exception as e:
            logger.error(f"Failed to create session: {e}")
            raise
```

### Error Handling Pattern

```python
# Use custom exceptions for external services
from typing import Optional

class ParselyError(Exception):
    """Base exception for Parsely API errors."""
    pass

class ParselyTimeoutError(ParselyError):
    """Raised when Parsely API times out."""
    pass

class ParselyAPIError(ParselyError):
    """Raised for Parsely API errors."""
    pass

# Usage
try:
    result = await parsely_client.parse_resume(file_path)
except ParselyTimeoutError:
    logger.error("Resume parsing timed out")
    return {"error": "Parsing timeout", "retry": True}
except ParselyAPIError as e:
    logger.error(f"Parsely API error: {e}")
    return {"error": str(e), "retry": False}
except Exception as e:
    logger.error(f"Unexpected error: {e}")
    raise
```

### API Endpoint Pattern

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.schemas.interview import InterviewCreate, InterviewResponse

router = APIRouter()

@router.post("/", response_model=InterviewResponse)
async def create_interview(
    interview_data: InterviewCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new interview session.
    
    - **job_description**: Job description text
    - **resume**: Base64 encoded resume file
    
    Returns:
        Interview session details
    """
    try:
        # Validate input
        if not interview_data.job_description:
            raise HTTPException(status_code=400, detail="Job description required")
            
        # Process request
        service = InterviewService(db)
        session_id = await service.create_session(
            interview_data.job_description,
            interview_data.resume
        )
        
        return InterviewResponse(
            session_id=session_id,
            status="created"
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Interview creation failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
```

## 🔌 External Services Configuration

### Parsely API (Resume Parsing)
```bash
# Environment variables
PARSELY_BASE_URL=https://api.parsely.com    # API endpoint
PARSELY_API_TIMEOUT=120                      # Timeout in seconds
PARSELY_API_KEY=your_key_here               # API key (when implemented)
```

### LLM Providers
```bash
# Choose provider
LLM_PROVIDER=openai    # Options: openai, groq, anthropic, ollama

# Provider-specific keys
OPENAI_API_KEY=sk-...
GROQ_API_KEY=gsk_...
ANTHROPIC_API_KEY=sk-ant-...
OLLAMA_BASE_URL=http://localhost:11434

# Model configuration
LLM_MODEL=gpt-4
LLM_TEMPERATURE=0.7
LLM_TIMEOUT=30
```

### Database Configuration
```bash
# PostgreSQL
DB_HOST=localhost
DB_PORT=5432
DB_USER=aippro_user
DB_PASSWORD=secure_password
DB_NAME=aippro

# ChromaDB
CHROMA_PERSIST_DIRECTORY=./databases/chroma_db
CHROMA_COLLECTION_NAME=aippro_questions
```

### Audio Configuration
```bash
# Audio settings
AUDIO_SAMPLE_RATE=16000
AUDIO_CHANNELS=1
AUDIO_FORMAT=wav
NOISE_SUPPRESSION_ENABLED=true
```

## 📝 File Structure Update Process

**IMPORTANT**: When you add, remove, or move files in the project:

1. **Update this CLAUDE.md file**:
   ```bash
   # Generate current structure (Linux/Mac)
   tree -I 'venv|__pycache__|*.pyc|.git|logs|databases|out|temp_uploads' > structure.txt
   
   # Or manually update the structure in CLAUDE.md
   ```

2. **Update relevant documentation**:
   - If adding new API endpoints, update `app/README.md`
   - If adding new system modules, update module's README
   - If changing database schema, update `db/README.md`

3. **Update .gitignore if needed**:
   - Add any new generated file patterns
   - Add new directories that shouldn't be tracked

## 🚀 Common Development Tasks

### Adding a New API Endpoint

1. Create schema in `app/schemas/your_feature.py`
2. Create endpoint in `app/api/v1/endpoints/your_feature.py`
3. Add router to `app/api/v1/api.py`
4. Update dependencies if needed in `app/core/dependencies.py`
5. Add tests in `tests/api/test_your_feature.py`
6. Run `ruff check . && ruff format .`
7. Update API documentation

### Integrating a New External Service

1. Create client in `system/your_service/client.py`
2. Add configuration to `config/config.py`
3. Add environment variables to `.env.example`
4. Implement error handling with custom exceptions
5. Add health check in system status endpoint
6. Document the service in this file
7. Run `ruff check . && ruff format .`

### Adding a New LLM Provider

1. Create provider class in `system/llm_providers/your_provider.py`
2. Inherit from `BaseLLMProvider`
3. Implement all required methods
4. Add to factory in `system/llm_providers/factory.py`
5. Update `system/llm_providers/README.md`
6. Test with `python system/llm_providers/test_llm_providers.py`
7. Run `ruff check . && ruff format .`

### Database Schema Changes

1. Modify models in `db/models.py`
2. Create migration: `alembic revision --autogenerate -m "description"`
3. Review generated migration in `db/migrations/versions/`
4. Apply migration: `alembic upgrade head`
5. Update CRUD operations in `db/crud.py`
6. Test with both PostgreSQL and SQLite
7. Run `ruff check . && ruff format .`

## 🔍 Debugging Guidelines

### Enable Debug Logging
```python
# In your module
import logging
logging.getLogger(__name__).setLevel(logging.DEBUG)

# Or set environment variable
export LOG_LEVEL=DEBUG
```

### Common Issues and Solutions

1. **Import Errors**:
   - Ensure you're running from project root
   - Check PYTHONPATH includes project root
   - Verify all `__init__.py` files exist

2. **Database Connection Issues**:
   - Check PostgreSQL is running: `sudo systemctl status postgresql`
   - Verify credentials in `.env`
   - Check database exists: `psql -U postgres -l`

3. **API Rate Limits**:
   - Implement exponential backoff
   - Cache responses when possible
   - Use batch operations

4. **Memory Issues**:
   - Monitor with `system/memory/memory_utils.py`
   - Clean up resources with context managers
   - Use streaming for large files

## 🧪 Testing Guidelines

### Unit Tests
```python
# tests/test_your_module.py
import pytest
from unittest.mock import Mock, patch

from your_module import YourClass

class TestYourClass:
    @pytest.fixture
    def instance(self):
        return YourClass()
    
    def test_method_success(self, instance):
        # Arrange
        expected = "result"
        
        # Act
        result = instance.method()
        
        # Assert
        assert result == expected
    
    @patch('your_module.external_service')
    def test_with_mock(self, mock_service, instance):
        # Arrange
        mock_service.return_value = {"status": "ok"}
        
        # Act
        result = instance.method_using_service()
        
        # Assert
        mock_service.assert_called_once()
        assert result["status"] == "ok"
```

### Integration Tests
```python
# tests/integration/test_api_integration.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_interview_flow():
    # Create session
    response = client.post("/api/v1/interview/prepare", json={
        "job_description": "Test JD",
        "resume": "Test resume content"
    })
    assert response.status_code == 200
    session_id = response.json()["session_id"]
    
    # Start interview
    response = client.post(f"/api/v1/interview/{session_id}/start")
    assert response.status_code == 200
```

## 🛡️ Security Guidelines

### API Security
- Always validate input with Pydantic schemas
- Use parameterized queries for database operations
- Implement rate limiting for public endpoints
- Sanitize file uploads and check file types
- Never log sensitive information

### Configuration Security
- Store secrets in environment variables
- Use `.env` for local development only
- Never commit `.env` to version control
- Rotate API keys regularly
- Use least privilege principle for database access

### File Handling Security
```python
import os
from pathlib import Path
from utils.validation.validation import validate_file_type

ALLOWED_EXTENSIONS = {'.pdf', '.doc', '.docx', '.txt'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

def secure_file_upload(file_path: str, content: bytes) -> bool:
    # Validate file type
    if not validate_file_type(file_path, ALLOWED_EXTENSIONS):
        raise ValueError("Invalid file type")
    
    # Check file size
    if len(content) > MAX_FILE_SIZE:
        raise ValueError("File too large")
    
    # Sanitize filename
    safe_name = Path(file_path).name
    safe_name = "".join(c for c in safe_name if c.isalnum() or c in "._-")
    
    # Save to secure location
    safe_path = Path("uploads") / safe_name
    safe_path.parent.mkdir(exist_ok=True)
    safe_path.write_bytes(content)
    
    return True
```

## 📊 Performance Guidelines

### Database Optimization
- Use connection pooling
- Create appropriate indexes
- Batch operations when possible
- Use async operations for I/O
- Monitor query performance

### Caching Strategy
```python
from functools import lru_cache
from typing import Dict, Optional
import hashlib

class CacheManager:
    def __init__(self):
        self._cache: Dict[str, any] = {}
    
    def get_cache_key(self, *args, **kwargs) -> str:
        """Generate cache key from arguments."""
        key_data = str(args) + str(sorted(kwargs.items()))
        return hashlib.md5(key_data.encode()).hexdigest()
    
    @lru_cache(maxsize=100)
    def get_cached_result(self, key: str) -> Optional[any]:
        """Get cached result by key."""
        return self._cache.get(key)
    
    def set_cache(self, key: str, value: any, ttl: int = 3600):
        """Set cache with TTL."""
        self._cache[key] = value
        # Implement TTL logic
```

### Resource Management
- Use context managers for file operations
- Implement connection pooling
- Clean up temporary files
- Monitor memory usage
- Use streaming for large data

## 📋 Current TODOs and Known Issues

### High Priority
- [ ] Implement Parsely API authentication
- [ ] Add comprehensive test coverage (target: 80%+)
- [ ] Implement Redis for session management
- [ ] Add WebSocket support for real-time updates
- [ ] Implement user authentication system

### Medium Priority
- [ ] Add rate limiting for all endpoints
- [ ] Implement caching for parsed resumes
- [ ] Add batch processing for interviews
- [ ] Improve error recovery mechanisms
- [ ] Add monitoring and alerting

### Low Priority
- [ ] Optimize ChromaDB queries
- [ ] Add support for more file formats
- [ ] Implement interview scheduling
- [ ] Add multilingual support
- [ ] Create admin dashboard

### Known Issues
- Memory usage increases with long interviews (implement streaming)
- Parsely API sometimes times out (implement retry logic)
- Audio recording issues on some browsers (add browser detection)
- Large file uploads can timeout (implement chunked uploads)

## 🤝 Contributing Guidelines

### Before You Start
1. Read this entire document
2. Set up your development environment
3. Run existing tests to ensure setup works
4. Create a feature branch from `main`

### Development Process
1. Write clear commit messages. Include Fixes [Fixes commit <sha>]
2. Write Before/After summary for a commit, describing how the behaviour was previoulsy and what this chnage did to address it.
3. Follow the code standards above
4. Add tests for new features
5. Update documentation
6. Run `ruff check . && ruff format .`
7. Update CLAUDE.md if structure changes

### Pull Request Checklist
- [ ] Code passes all ruff checks
- [ ] Tests pass (if applicable)
- [ ] Documentation updated
- [ ] No hardcoded values
- [ ] No sensitive data exposed
- [ ] CLAUDE.md updated if needed

## 🆘 Getting Help

### Internal Resources
- Check existing code patterns in the codebase
- Review API documentation at `/docs` endpoint
- Look for similar implementations in system/
- Check module-specific README files

### External Resources
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Pydantic Documentation](https://pydantic-docs.helpmanual.io/)
- [ChromaDB Documentation](https://docs.trychroma.com/)

### Debug Commands
```bash
# Check system health
curl http://localhost:8000/api/v1/system/health

# View API documentation
open http://localhost:8000/docs

# Check database status
python management/check_chromaDB.py

# Test LLM providers
python system/llm_providers/test_llm_providers.py

# Monitor logs
tail -f logs/api.log
tail -f logs/errors.log
```

---

**Remember**: Always run `ruff check . && ruff format .` before pushing code!
