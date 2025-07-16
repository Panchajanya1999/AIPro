# AIPPro Interview System Frontend

A comprehensive web frontend for the AIPPro Interview System built with vanilla HTML, CSS, and JavaScript.

## Features

### Core Interview Flow
- **Upload Interface**: Support for both text input and file uploads (PDF, DOC, TXT)
- **Liveness Detection**: Camera-based verification before interviews
- **Interview Conductor**: Audio recording, real-time transcription, and grading
- **Results Display**: Comprehensive performance analysis and transcript download

### Management Dashboards
- **Session Management**: View and filter all interview sessions
- **Database Analytics**: Question bank management and response analysis
- **System Health**: Monitor API status and system performance

### API Integration
The frontend integrates with all available API endpoints:

#### Interview Endpoints
- `POST /api/v1/interview/prepare` - Text-based interview preparation
- `POST /api/v1/interview/prepare-files` - File-based interview preparation
- `POST /api/v1/interview/{session_id}/start` - Start interview session
- `POST /api/v1/interview/{session_id}/record-answer` - Submit audio responses
- `GET /api/v1/interview/{session_id}/results` - Get interview results
- `GET /api/v1/interview/sessions/active` - List active sessions
- `DELETE /api/v1/interview/{session_id}` - Delete session
- `GET /api/v1/interview/{session_id}/transcript/download` - Download transcript

#### Question Management
- `POST /api/v1/questions/generate` - Generate interview questions
- `POST /api/v1/questions/follow-up` - Generate follow-up questions
- `POST /api/v1/questions/bank/add` - Add questions to bank
- `POST /api/v1/questions/bank/search` - Search question bank
- `POST /api/v1/questions/validate` - Validate questions
- `GET /api/v1/questions/bank/stats` - Question bank statistics

#### Grading System
- `POST /api/v1/grading/grade` - Grade individual responses
- `POST /api/v1/grading/grade-batch` - Batch grade responses
- `GET /api/v1/grading/criteria` - Get grading criteria
- `POST /api/v1/grading/performance-comment` - Generate performance comments
- `POST /api/v1/grading/compare-responses` - Compare responses

#### System Management
- `GET /api/v1/system/health` - System health check
- `GET /api/v1/system/config` - System configuration
- `GET /api/v1/system/audio/devices` - Audio device management
- `POST /api/v1/system/audio/test` - Test audio recording
- `GET /api/v1/system/llm/providers` - LLM provider info
- `GET /api/v1/system/info` - System information
- `GET /api/v1/system/memory` - Memory usage
- `POST /api/v1/system/sessions/cleanup` - Clean up sessions
- `POST /api/v1/system/restart-services` - Restart services

#### Database Management
- `GET /api/v1/database/stats` - Database statistics
- `POST /api/v1/database/similar-responses` - Find similar responses
- `POST /api/v1/database/similar-candidates` - Find similar candidates
- `POST /api/v1/database/store-response` - Store responses
- `POST /api/v1/database/store-questions` - Store questions
- `GET /api/v1/database/health` - Database health
- `DELETE /api/v1/database/cleanup-old-data` - Cleanup old data
- `GET /api/v1/database/export` - Export data
- `GET /api/v1/database/sessions` - List all sessions

#### Verification
- `POST /api/v1/verification/verify-liveness` - Liveness verification

## File Structure

```
frontend/
├── index.html                 # Main application page
├── assets/
│   ├── css/
│   │   ├── style.css         # Main styles
│   │   └── components.css    # Component styles
│   └── js/
│       ├── api.js           # API client
│       ├── components.js    # UI components
│       └── app.js           # Main application logic
└── README.md                # This file
```

## Key Components

### APIClient (api.js)
- Handles all HTTP requests to the backend
- Includes error handling and response parsing
- Supports both JSON and FormData requests

### UI Components (components.js)
- LoadingOverlay: Global loading states
- ToastManager: Notification system
- ModalManager: Modal dialogs
- FormValidator: Form validation utilities
- AudioRecorder: Audio recording functionality
- TableRenderer: Dynamic table generation
- DateTimeUtils: Date/time formatting

### Application Logic (app.js)
- Main application state management
- Event handlers for all user interactions
- Page navigation and routing
- Interview flow management
- Real-time UI updates

## Getting Started

### Prerequisites
- Python 3.8+ with required dependencies installed
- Modern web browser (Chrome, Firefox, Safari, Edge)
- Microphone access for audio recording
- Camera access for liveness detection

### Quick Start

1. **Start the backend API server**:
   ```bash
   # Navigate to the backend directory
   cd backend
   
   # Activate virtual environment (if using one)
   source venv/bin/activate
   
   # Start the server
   python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

2. **Open the frontend**:
   ```bash
   # The server will be running on http://127.0.0.1:8000
   # Open frontend/index.html in a modern web browser
   # Or navigate to: file:///path/to/backend/frontend/index.html
   ```

3. **Verify setup**:
   - The application will automatically check system health
   - You should see the AIPPro Interview System dashboard
   - All API endpoints should be accessible

### Testing the Integration

You can use the provided test script to verify everything is working:

```bash
# Run the integration test
python test_frontend.py
```

This will:
- Start the API server
- Test all endpoints
- Create sample data
- Verify frontend files
- Provide usage instructions

## Browser Requirements

- Modern web browser with ES6+ support
- WebRTC support for audio recording
- Camera access for liveness detection
- Microphone access for interview recording

## Usage Flow

1. **Start Interview**: Upload job description and resume
2. **Liveness Check**: Complete camera verification
3. **Conduct Interview**: Record audio responses to questions
4. **View Results**: See grades, feedback, and transcript
5. **Manage Sessions**: Review historical interviews
6. **Database Analytics**: Analyze question bank and responses
7. **System Monitoring**: Check health and performance

## Features Implemented

- ✅ Complete interview workflow
- ✅ File upload support (PDF, DOC, TXT)
- ✅ Audio recording and playback
- ✅ Real-time transcription display
- ✅ Grading and feedback system
- ✅ Session management
- ✅ Database analytics
- ✅ System health monitoring
- ✅ Responsive design
- ✅ Toast notifications
- ✅ Loading states
- ✅ Error handling
- ✅ Pagination
- ✅ Data export
- ✅ Transcript download

## API Coverage

This frontend exercises **ALL** available API endpoints in the system, providing comprehensive testing and demonstration of the complete AIPPro Interview System functionality.

## Troubleshooting

### Common Issues

1. **Port 8000 already in use**:
   ```bash
   # Kill existing processes
   lsof -ti:8000 | xargs kill -9
   
   # Then restart the server
   python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

2. **API endpoints not working**:
   - Verify the server is running: `curl http://127.0.0.1:8000/health`
   - Check server logs for errors
   - Ensure all dependencies are installed

3. **Audio recording not working**:
   - Grant microphone permissions in browser
   - Use HTTPS or localhost for Web Audio API
   - Check browser compatibility

4. **File upload errors**:
   - Verify file formats (PDF, DOC, TXT for JD; PDF for resume)
   - Check file size limits
   - Ensure proper file encoding

5. **Database connection issues**:
   - Check PostgreSQL connection
   - Verify database credentials
   - Initialize database if needed

### Browser Compatibility
- ✅ Chrome 80+
- ✅ Firefox 75+
- ✅ Safari 13+
- ✅ Edge 80+

## Notes

- The frontend uses vanilla JavaScript for maximum compatibility
- All API calls include proper error handling
- The UI is fully responsive and mobile-friendly
- Audio recording uses the Web Audio API
- File uploads support multiple formats as per API specifications
- Real-time updates provide immediate feedback to users