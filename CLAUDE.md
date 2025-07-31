# Claude Development Guidelines for AIPro

This document provides guidelines and context for Claude when working on the AIPro Interview System codebase.

## Project Overview

AIPro is an AI-powered interview system that conducts technical interviews using:
- OpenAI GPT models for question generation and response evaluation
- Whisper for speech-to-text transcription
- TTS (Text-to-Speech) for voice synthesis
- Parsely API for resume parsing
- PostgreSQL database for data persistence

## Architecture

```
backend/
├── app/                    # FastAPI application
│   ├── api/               # API endpoints
│   ├── core/              # Core functionality (config, dependencies)
│   └── schemas/           # Pydantic models
├── db/                    # Database models and CRUD operations
├── system/                # Core business logic
│   ├── interview/         # Interview session management
│   ├── audio/            # Audio processing
│   ├── tts/              # Text-to-speech
│   └── resume_parser/    # Resume parsing with Parsely
├── frontend/              # Web UI (HTML/JS/CSS)
└── out/                   # Output directory for interview results
```

## Key Development Principles

1. **Error Handling**: Always use try-catch blocks with proper logging
2. **Security**: Sanitize inputs, use environment variables for sensitive data
3. **Logging**: Use structured logging with appropriate levels (debug, info, warning, error)
4. **Type Safety**: Use type hints for all function parameters and returns
5. **Testing**: Write unit tests for new functionality
6. **Documentation**: Document complex logic and API endpoints

## External Services

### Parsely API (Resume Parsing)
- Base URL: Configured via `PARSELY_BASE_URL` environment variable
- Timeout: Configured via `PARSELY_API_TIMEOUT` (default: 120 seconds)
- Authentication: Currently none (TODO: implement API key authentication)

### OpenAI API
- Used for question generation and response evaluation
- Configured via `OPENAI_API_KEY` environment variable

## Code Standards

### Python
- Follow PEP 8 style guide
- Use `ruff` for linting and formatting
- Minimum Python version: 3.10

### Error Handling
```python
# Use custom exceptions for external services
try:
    result = parsely_client.parse_resume(file_path)
except ParselyTimeoutError:
    logger.error("Resume parsing timed out")
    # Handle gracefully
except ParselyAPIError as e:
    logger.error(f"API error: {e}")
    # Handle API errors
```

### Configuration
- Use environment variables for all configuration
- Provide sensible defaults
- Never hardcode credentials or URLs

### Logging
```python
# Good
logger.info(f"Processing resume for candidate: {candidate_id}")
logger.error(f"Failed to parse resume: {error_message}")

# Avoid
print(f"Debug: {variable}")  # Use logger.debug instead
```

## Testing

Run tests with:
```bash
pytest tests/
```

## Security Considerations

1. **File Uploads**: Validate file types and sizes
2. **API Endpoints**: Implement proper authentication where needed
3. **Database Queries**: Use parameterized queries to prevent SQL injection
4. **Logging**: Never log sensitive information (passwords, API keys, PII)

## Common Tasks

### Adding a New API Endpoint
1. Create schema in `app/schemas/`
2. Add endpoint in `app/api/v1/endpoints/`
3. Update dependencies in `app/core/dependencies.py` if needed
4. Add tests in `tests/api/`

### Integrating External Services
1. Create client class in appropriate `system/` subdirectory
2. Use environment variables for configuration
3. Implement proper error handling with custom exceptions
4. Add health check in system status endpoint

### Database Changes
1. Create/modify models in `db/models.py`
2. Update CRUD operations in `db/crud.py`
3. Test with both PostgreSQL and SQLite

## Current TODOs

- Implement API authentication for Parsely service
- Add comprehensive test coverage
- Implement rate limiting for external API calls
- Add caching for parsed resume data
- Improve error recovery mechanisms

## Getting Help

- Check existing code patterns in the codebase
- Review API documentation in `/docs` endpoint
- Look for similar implementations in the system/ directory