# AIPPro Interview API Documentation

## 📋 Table of Contents
- [Overview](#overview)
- [Quick Start](#quick-start)
- [API Structure](#api-structure)
- [Authentication](#authentication)
- [Endpoints Documentation](#endpoints-documentation)
- [Usage Examples](#usage-examples)
- [Error Handling](#error-handling)
- [Configuration](#configuration)
- [Development Guide](#development-guide)
- [Deployment](#deployment)
- [Troubleshooting](#troubleshooting)

## 🎯 Overview

This API wraps the existing AIPPro terminal-based interview system into RESTful HTTP endpoints. It allows conducting AI-powered interviews through web requests without modifying the core interview engine.

### What This API Does:
- ✅ Exposes existing interview functionality via HTTP
- ✅ Handles file uploads (JD, Resume, Audio)
- ✅ Manages interview sessions
- ✅ Provides question generation and grading
- ✅ Queries the ChromaDB database
- ✅ System health monitoring

### What It Doesn't Do (Yet):
- ❌ User authentication (no user system exists)
- ❌ Business processes from CDD (opportunities, scheduling)
- ❌ Job posting/application management
- ❌ Multi-tenant support

## 🚀 Quick Start

### 1. Install Dependencies
```bash
# From project root
pip install -r requirements_api.txt
```

### 2. Start the API Server
```bash
python run_api.py

# Or with custom settings
python run_api.py --host 0.0.0.0 --port 8080 --reload
```

### 3. Access the API
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **API Base URL**: http://localhost:8000/api/v1

## 📁 API Structure

```
app/
├── api/
│   └── v1/
│       ├── endpoints/
│       │   ├── interview.py    # Interview session management
│       │   ├── questions.py    # Question generation
│       │   ├── grading.py      # Response grading
│       │   ├── database.py     # ChromaDB queries
│       │   └── system.py       # Health & config
│       └── api.py              # Main router
├── core/
│   ├── config.py               # API configuration
│   ├── dependencies.py         # Shared dependencies
│   └── exceptions.py           # Custom exceptions
├── schemas/                    # Pydantic models
│   ├── interview.py
│   ├── questions.py
│   ├── grading.py
│   ├── database.py
│   └── system.py
├── middleware/
│   └── cors.py                 # CORS configuration
└── main.py                     # FastAPI application
```

## 🔐 Authentication

**Currently: NO AUTHENTICATION** 

The API is completely open. When implementing auth later:
```python
# Future auth header example
headers = {
    "Authorization": "Bearer YOUR_JWT_TOKEN"
}
```

## 📚 Endpoints Documentation

### Interview Endpoints (`/api/v1/interview`)

#### 1. Prepare Interview Session
```http
POST /api/v1/interview/prepare
Content-Type: application/json

{
  "job_description": "Job Title: Python Developer...",
  "resume": "John Doe\nSoftware Engineer..."
}

Response:
{
  "session_id": "abc12345",
  "candidate_name": "John Doe",
  "job_title": "Python Developer",
  "questions": ["Tell me about...", "What is your experience..."],
  "num_questions": 5,
  "interview_mode": "normal"
}
```

#### 2. Prepare with File Uploads
```http
POST /api/v1/interview/prepare-files
Content-Type: multipart/form-data

jd_file: job_description.pdf
resume_file: resume.pdf

Response: Same as above
```

#### 3. Start Interview
```http
POST /api/v1/interview/{session_id}/start

{
  "interview_mode": "normal",  // or "friendly", "challenging", "intimidating"
  "multi_voice": true
}
```

#### 4. Submit Audio Answer
```http
POST /api/v1/interview/{session_id}/record-answer
Content-Type: multipart/form-data

question_number: 1
audio_file: answer.wav

Response:
{
  "question_number": 1,
  "transcription": "I have 5 years of experience...",
  "follow_up_question": "Can you elaborate on...",
  "grade": 8,
  "response_time_seconds": 45.2
}
```

#### 5. Get Results
```http
GET /api/v1/interview/{session_id}/results

Response:
{
  "session_id": "abc12345",
  "candidate_name": "John Doe",
  "average_grade": 7.5,
  "transcript": "Complete interview transcript...",
  "overall_comment": "The candidate demonstrated...",
  "similar_candidates": ["candidate_xyz", "candidate_123"]
}
```

### Questions Endpoints (`/api/v1/questions`)

#### Generate Questions
```http
POST /api/v1/questions/generate

{
  "job_description": "...",
  "resume": "...",
  "num_questions": 5
}
```

#### Generate Follow-up
```http
POST /api/v1/questions/follow-up

{
  "original_question": "What is your experience with Python?",
  "candidate_response": "I have 5 years...",
  "job_description": "...",
  "resume": "..."
}
```

### Grading Endpoints (`/api/v1/grading`)

#### Grade Response
```http
POST /api/v1/grading/grade

{
  "question": "Explain microservices",
  "candidate_response": "Microservices are...",
  "job_description": "...",
  "resume": "..."
}

Response:
{
  "grade": 8,
  "max_grade": 10,
  "grade_category": "excellent"
}
```

### Database Endpoints (`/api/v1/database`)

#### Get Statistics
```http
GET /api/v1/database/stats

Response:
{
  "standard_questions_count": 150,
  "candidate_responses_count": 450,
  "storage_size_mb": 25.3
}
```

#### Find Similar Responses
```http
POST /api/v1/database/similar-responses

{
  "response": "I have experience with Django...",
  "min_grade": 8,
  "limit": 3
}
```

### System Endpoints (`/api/v1/system`)

#### Health Check
```http
GET /api/v1/system/health

Response:
{
  "status": "healthy",
  "database": true,
  "audio": true,
  "tts": true,
  "llm_provider": "openai",
  "whisper_model": "base"
}
```

## 💡 Usage Examples

### Complete Interview Flow (Python)
```python
import requests
import json

BASE_URL = "http://localhost:8000/api/v1"

# Step 1: Prepare interview
with open("jd.txt", "r") as f:
    jd_content = f.read()
with open("resume.txt", "r") as f:
    resume_content = f.read()

prepare_response = requests.post(
    f"{BASE_URL}/interview/prepare",
    json={
        "job_description": jd_content,
        "resume": resume_content
    }
)
session_data = prepare_response.json()
session_id = session_data["session_id"]
questions = session_data["questions"]

print(f"Session ID: {session_id}")
print(f"Questions: {len(questions)}")

# Step 2: Start interview
start_response = requests.post(
    f"{BASE_URL}/interview/{session_id}/start",
    json={
        "interview_mode": "normal",
        "multi_voice": True
    }
)

# Step 3: Submit answers (with audio file)
for i, question in enumerate(questions, 1):
    print(f"\nQuestion {i}: {question}")
    
    # Record audio (in real app)
    # For testing, use a pre-recorded file
    with open(f"answer_{i}.wav", "rb") as audio:
        answer_response = requests.post(
            f"{BASE_URL}/interview/{session_id}/record-answer",
            data={"question_number": i},
            files={"audio_file": audio}
        )
    
    result = answer_response.json()
    print(f"Grade: {result['grade']}/10")
    print(f"Follow-up: {result.get('follow_up_question', 'None')}")

# Step 4: Get final results
results = requests.get(f"{BASE_URL}/interview/{session_id}/results").json()
print(f"\nFinal Grade: {results['average_grade']}/10")
print(f"Comment: {results['overall_comment']}")
```

### Using cURL
```bash
# Prepare interview
curl -X POST http://localhost:8000/api/v1/interview/prepare \
  -H "Content-Type: application/json" \
  -d '{
    "job_description": "Job Title: Python Developer...",
    "resume": "John Doe..."
  }'

# Submit audio answer
curl -X POST http://localhost:8000/api/v1/interview/abc123/record-answer \
  -F "question_number=1" \
  -F "audio_file=@answer.wav"

# Get results
curl http://localhost:8000/api/v1/interview/abc123/results
```

### JavaScript/Frontend Example
```javascript
// Prepare interview
const prepareInterview = async () => {
  const response = await fetch('http://localhost:8000/api/v1/interview/prepare', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      job_description: jdText,
      resume: resumeText
    })
  });
  
  const data = await response.json();
  return data;
};

// Submit audio
const submitAudio = async (sessionId, questionNumber, audioBlob) => {
  const formData = new FormData();
  formData.append('question_number', questionNumber);
  formData.append('audio_file', audioBlob, 'answer.wav');
  
  const response = await fetch(
    `http://localhost:8000/api/v1/interview/${sessionId}/record-answer`,
    {
      method: 'POST',
      body: formData
    }
  );
  
  return await response.json();
};
```

## ❌ Error Handling

All errors follow this format:
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable error message",
    "status_code": 400
  }
}
```

### Common Error Codes:
- `SESSION_NOT_FOUND` - Invalid session ID
- `VALIDATION_ERROR` - Invalid request data
- `FILE_SIZE_EXCEEDED` - Upload too large
- `AUDIO_PROCESSING_FAILED` - Audio transcription failed
- `LLM_SERVICE_ERROR` - AI model error
- `DATABASE_ERROR` - ChromaDB error

### Error Response Examples:
```json
// 404 - Session not found
{
  "error": {
    "code": "SESSION_NOT_FOUND",
    "message": "Interview session 'xyz' not found",
    "status_code": 404
  }
}

// 422 - Validation error
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid request data",
    "details": [...],
    "status_code": 422
  }
}
```

## ⚙️ Configuration

### Environment Variables
```bash
# API Settings
AIPPRO_API_HOST=0.0.0.0
AIPPRO_API_PORT=8000
AIPPRO_API_RELOAD=true

# CORS Settings
AIPPRO_API_CORS_ORIGINS=["http://localhost:3000"]

# File Upload
AIPPRO_API_MAX_UPLOAD_SIZE=10485760  # 10MB
AIPPRO_API_TEMP_UPLOAD_DIR=temp_uploads

# Session Management
AIPPRO_API_SESSION_TIMEOUT_MINUTES=60
AIPPRO_API_MAX_CONCURRENT_SESSIONS=10

# Rate Limiting
AIPPRO_API_RATE_LIMIT_ENABLED=true
AIPPRO_API_RATE_LIMIT_PER_MINUTE=60
```

### Configuration Object (`app/core/config.py`)
```python
api_settings = APISettings(
    app_name="AIPPro Interview API",
    app_version="1.0.0",
    cors_origins=["http://localhost:3000"],
    max_upload_size=10 * 1024 * 1024,  # 10MB
    # ... more settings
)
```

## 🛠️ Development Guide

### Adding New Endpoints

1. **Create Schema** (`app/schemas/your_feature.py`):
```python
from pydantic import BaseModel

class YourRequest(BaseModel):
    field: str
    
class YourResponse(BaseModel):
    result: str
```

2. **Create Endpoint** (`app/api/v1/endpoints/your_feature.py`):
```python
from fastapi import APIRouter, Depends
from app.schemas.your_feature import YourRequest, YourResponse

router = APIRouter()

@router.post("/your-endpoint", response_model=YourResponse)
async def your_endpoint(request: YourRequest):
    # Call existing functionality
    result = existing_function(request.field)
    return YourResponse(result=result)
```

3. **Add to Router** (`app/api/v1/api.py`):
```python
from app.api.v1.endpoints import your_feature

api_router.include_router(
    your_feature.router,
    prefix="/your-feature",
    tags=["your-feature"]
)
```

### Testing

```bash
# Run tests (when implemented)
pytest app/tests/

# Manual testing with httpie
http POST localhost:8000/api/v1/interview/prepare \
  job_description="..." resume="..."

# Load testing
locust -f locustfile.py --host=http://localhost:8000
```

## 🚀 Deployment

### Development
```bash
python run_api.py --reload
```

### Production with Gunicorn
```bash
pip install gunicorn
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Docker
```dockerfile
FROM python:3.9

WORKDIR /app
COPY requirements.txt requirements_api.txt ./
RUN pip install -r requirements.txt -r requirements_api.txt

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Nginx Reverse Proxy
```nginx
server {
    listen 80;
    server_name api.yourdomain.com;
    
    location / {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }
}
```

## 🔧 Troubleshooting

### Common Issues

#### 1. "Module not found" errors
```bash
# Make sure you're in the project root
cd /path/to/aippro
python run_api.py
```

#### 2. Port already in use
```bash
# Kill process on port 8000
lsof -ti:8000 | xargs kill -9

# Or use different port
python run_api.py --port 8001
```

#### 3. CORS errors
```python
# Add your frontend URL to app/core/config.py
cors_origins: List[str] = ["http://localhost:3000", "http://yourfrontend.com"]
```

#### 4. File upload issues
```python
# Check max upload size in config
max_upload_size: int = 10 * 1024 * 1024  # Increase if needed
```

#### 5. Session not found
- Sessions are stored in memory
- Restarting server clears all sessions
- Implement Redis for persistent sessions

### Debug Mode
```bash
# Enable debug logging
export LOG_LEVEL=DEBUG
python run_api.py --reload
```

### Check Logs
```bash
# API logs
tail -f logs/api.log

# Error logs
tail -f logs/errors.log
```

## 📝 Notes for Future Me

1. **Authentication TODO**: When implementing auth, add middleware to `app/main.py` and protect endpoints with `Depends(get_current_user)`

2. **Database Sessions**: Currently using in-memory session storage. For production, implement Redis or database storage in `app/core/dependencies.py`

3. **File Cleanup**: Temp files are cleaned up per request. Consider a background task for orphaned files.

4. **Rate Limiting**: Basic rate limiting is configured but not enforced. Add `slowapi` middleware when needed.

5. **WebSocket Support**: For real-time interview, add WebSocket endpoints in a new file `app/api/v1/endpoints/ws.py`

6. **Scaling**: Current design handles ~10 concurrent interviews. For more, implement:
   - Redis for session storage
   - Celery for async audio processing
   - S3 for file storage

## 🎯 Quick Testing Checklist

- [ ] Start API: `python run_api.py`
- [ ] Open Swagger UI: http://localhost:8000/docs
- [ ] Test health endpoint: http://localhost:8000/health
- [ ] Try interview flow in Swagger UI
- [ ] Check error handling with invalid data
- [ ] Test file uploads with Postman

## 📞 API Support

If you forget something:
1. Check this README
2. Look at Swagger docs (auto-generated)
3. Check the code comments
4. Read the schemas for request/response formats

