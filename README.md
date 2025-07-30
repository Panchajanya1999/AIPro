[![Lint](https://github.com/Panchajanya1999/AIPro/actions/workflows/lint.yml/badge.svg)](https://github.com/Panchajanya1999/AIPro/actions/workflows/lint.yml)

# AIPPro - AI-Powered Interview System

AIPPro is an advanced AI-driven interview system that conducts automated technical interviews, providing a seamless and objective evaluation experience for both candidates and recruiters.

## Overview

AIPPro leverages state-of-the-art AI technologies to create a comprehensive interview experience:

- **Speech-to-Text**: Using OpenAI's Whisper model to transcribe candidate responses
- **Text-to-Speech**: Microsoft Edge TTS with multi-voice panel simulation for natural-sounding questions
- **Question Generation**: OpenAI's GPT-4.1 to create tailored interview questions based on job descriptions and resumes
- **Response Evaluation**: AI-powered grading with contextual follow-up questions
- **Dual Database Support**: ChromaDB for vector storage and PostgreSQL for structured data
- **Automated Database Setup**: One-command database creation, initialization and migration
- **Multi-Voice Panel**: Simulates a real interview panel with different interviewer personalities
- **Advanced Logging**: Comprehensive logging system with noise suppression for clean console output
- **Input Validation**: Robust validation for all inputs to ensure data quality
- **Resource Management**: Automatic cleanup of temporary files and memory management

## Features

- **Automated Interviews**: Conduct full technical interviews without human intervention
- **Dynamic Question Generation**: Questions tailored to job descriptions and candidate resumes
- **Semantic Response Evaluation**: AI-powered grading based on relevance and quality (0-10 scale)
- **Follow-up Questions**: Context-aware follow-up questions to dive deeper into candidate responses
- **Multi-Voice Interview Panel**: Different AI voices simulate multiple interviewers with varying personalities
- **Voice Interaction**: Natural voice interface using speech recognition and synthesis
- **Persistent Storage**: Comprehensive session data with unique candidate identifiers
- **Learning System**: Dual database approach with ChromaDB for vector similarity and PostgreSQL for structured analytics
- **Multi-tenant Architecture**: Organization-based data isolation for enterprise deployment
- **Response Time Analysis**: Track how long candidates take to formulate responses
- **Similar Response Recognition**: Find patterns across different candidates
- **Configurable System**: Centralized configuration management with environment variable support
- **Clean Console Output**: Intelligent noise suppression showing only essential interview information
- **Memory Management**: Automatic memory monitoring and cleanup for long interview sessions
- **Validation System**: Comprehensive input validation for job descriptions, resumes, and audio quality

## System Architecture

```
┌────────────────┐      ┌───────────────┐      ┌──────────────────┐
│ Edge TTS Multi │      │ Speech-to-Text │      │  ChromaDB Vector │
│  Voice Panel   │      │    (Whisper)   │      │     Database     │
└───────┬────────┘      └───────┬───────┘      └─────────┬────────┘
        │                       │                        │
        ▼                       ▼                        ▼
┌──────────────────────────────────────────────────────────────────┐
│                                                                  │
│                       Core Interview Engine                      │
│                     (with Resource Management)                   │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────┐
│                                                                  │
│           Configuration & Validation Layer                       │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────┐
│                                                                  │
│                 GPT-4.1 Question & Grading Engine                │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────┐
│                                                                  │
│              File System (Session & Candidate Data)              │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

## Technical Components

### Speech Processing
- **Text-to-Speech**: Microsoft Edge TTS with multiple neural voices
  - Single voice mode: EdgeTTSVoice class
  - Multi-voice panel mode: MultiVoiceEdgeTTS class
  - Configurable speech rate and volume
  - Support for different interviewer personalities
- **Speech-to-Text**: OpenAI Whisper for accurate transcription with quality validation

### AI Models
- **GPT-4.1**: Powers question generation, response evaluation, and follow-up questions
- **Sentence Transformers**: Powers embedding generation for ChromaDB (all-MiniLM-L6-v2)

### Data Storage
- **PostgreSQL**: Primary database for structured data
  - Multi-tenant organization support
  - Interview sessions and results
  - Candidate information and responses  
  - Question bank with categorization
  - Analytics and reporting data
- **ChromaDB**: Vector database for semantic storage and retrieval
  - Standard questions collection
  - Candidate responses collection
  - Job descriptions storage
  - Automatic retry logic for database operations
- **File System**: Structured storage of interview sessions with unique identifiers

### Utility Modules
- **Configuration Management**: Centralized configuration with environment variable support
- **Resource Manager**: Automatic cleanup of temporary files and resources
- **Logger Configuration**: Advanced logging with noise suppression
- **Validation Module**: Input validation and sanitization
- **Memory Management**: Monitor and manage memory usage during interviews
- **Noise Suppressor**: Suppress unnecessary warnings and errors from third-party libraries

### Libraries Used
- `sounddevice`: Audio recording
- `numpy`: Numerical operations
- `whisper`: Speech recognition
- `openai`: GPT-4.1 API
- `edge-tts`: Microsoft Edge Text-to-Speech
- `pygame`: Audio playback
- `pdfplumber`: Resume parsing
- `chromadb`: Vector database
- `psycopg2`: PostgreSQL database adapter
- `sqlalchemy`: Database ORM
- `alembic`: Database migrations
- `python-dotenv`: Environment variables
- `scipy`: Audio file handling
- `psutil`: System resource monitoring
- `aiohttp`: Async HTTP client for EdgeTTS
- `urllib3`: HTTP client with SSL handling

## Installation & Setup

1. Clone the repository:
```bash
git clone https://github.com/yourusername/aippro.git
cd aippro
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install all dependencies:
```bash
# Install core dependencies
pip install -r requirements.txt

# Install API dependencies  
pip install -r requirements_api.txt

# Install database dependencies
pip install -r requirements_db.txt
```

4. Set up the database (PostgreSQL):
```bash
# Quick setup with automated script
python setup_db.py

# Or follow manual setup in db/README.md
```

5. Configure your environment:
```bash
# Copy the example environment file
cp .env.example .env

# Edit the .env file and configure the required settings
```

**Required Configuration** - Edit your `.env` file and set these values:

```bash
# 1. Choose your LLM provider and set the corresponding API key
LLM_PROVIDER=openai  # Options: openai, groq, anthropic, ollama

# Set the API key for your chosen provider:
OPENAI_API_KEY=your_openai_api_key_here        # Required if using OpenAI
# GROQ_API_KEY=your_groq_api_key_here          # Required if using Groq
# ANTHROPIC_API_KEY=your_anthropic_api_key     # Required if using Anthropic
# OLLAMA_BASE_URL=http://localhost:11434       # Required if using Ollama (ensure Ollama is running)

# 2. Database credentials (required for PostgreSQL)
DB_HOST=localhost
DB_PORT=5432
DB_USER=aippro_user  
DB_PASSWORD=your_secure_password_here
DB_NAME=aippro

# 3. Optional: If using OpenAI TTS instead of Edge TTS
# TTS_PROVIDER=openai  # Requires OPENAI_API_KEY above
```

**All other settings have sensible defaults and are optional.**

6. Prepare interview files:
```bash
mkdir -p resources
# Add your job description (jd.txt) and candidate resume (resume.pdf) to the resources directory
```

7. Ensure your job description includes required sections:
   - Responsibilities or Duties
   - Requirements or Required Skills
   - Skills or Competencies

## Quick Start

For the fastest setup with OpenAI:

```bash
# 1. Set up environment
cp .env.example .env
echo "OPENAI_API_KEY=your_actual_api_key_here" >> .env
echo "DB_USER=aippro_user" >> .env
echo "DB_PASSWORD=your_secure_password" >> .env
echo "DB_NAME=aippro" >> .env

# 2. Install all dependencies
pip install -r requirements.txt -r requirements_api.txt -r requirements_db.txt

# 3. Set up database (auto-creates PostgreSQL database if it doesn't exist)
python setup_db.py
# Or to skip the prompt: python setup_db.py --auto-create-db

# 4. Start the backend API server
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 5. In a new terminal, start the frontend server
# (Install http-server globally if not already: npm install -g http-server)
cd frontend && http-server -p 3000

# 6. Access the UI at http://127.0.0.1:3000
```

**Note**: The traditional CLI mode (`python main.py`) is still available for command-line usage.

## Usage

### Web UI Mode (Recommended)

1. **Start the backend API**:
```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

2. **Start the frontend server** (in a new terminal):
```bash
# Install http-server globally if not already installed
npm install -g http-server

# Start the frontend server
cd frontend && http-server -p 3000
```

3. **Access the UI**: Open your browser and navigate to `http://127.0.0.1:3000`

### CLI Mode

Run the interview system from command line:
```bash
python main.py
```

The system will:
- Show only essential information in the console (questions, responses, grades)
- Save detailed logs to the `logs/` directory
- Automatically clean up temporary files
- Validate all inputs before processing

### Configuration Options

Configuration is managed through `config/config.py`. You can override defaults using environment variables:

- `AIPPRO_NUM_QUESTIONS`: Number of interview questions (default: 2)
- `AIPPRO_MULTI_VOICE`: Enable/disable multi-voice panel (default: true)
- `AIPPRO_INTERVIEW_MODE`: Interview tone - "friendly", "normal", "challenging", "intimidating" (default: "normal")
- `AIPPRO_LLM_MODEL`: LLM model to use (default: "gpt-4")

### Multi-Voice Panel Modes

The multi-voice panel supports different interview atmospheres:
- **Friendly**: Warm and encouraging tone
- **Normal**: Professional and neutral
- **Challenging**: More rigorous questioning
- **Intimidating**: Strict evaluation approach

### Database Management

**PostgreSQL Database:**
```bash
# Automatic database creation and setup (if database doesn't exist)
python setup_db.py --auto-create-db

# Check database setup status
python setup_db.py --validate-only

# Fresh database setup (drops existing data)
python setup_db.py --fresh

# Run only migrations
python setup_db.py --migrate-only
```

**ChromaDB Vector Database:**
```bash
cd management
python check_chromaDB.py
```

**Database Schema Updates:**
```bash
cd db
alembic revision --autogenerate -m "Description of change" 
alembic upgrade head
```

## Directory Structure

```
aippro/
├── main.py                     # Main interview system
├── setup_db.py                # Automated database setup script
├── config/                     # Configuration management
│   ├── __init__.py
│   └── config.py              # Centralized configuration
├── db/                         # Database setup and migrations
│   ├── README.md              # Database setup guide
│   ├── models.py              # SQLAlchemy database models
│   ├── init_db.py            # Database initialization
│   └── migrations/            # Alembic migration files
│       └── env.py
├── system/                     # System modules
│   ├── database/
│   │   ├── chromaDB.py        # ChromaDB integration
│   │   └── db_integration.py  # PostgreSQL integration
│   ├── file_handling/
│   │   └── file_handlers.py   # Enhanced resume processing
│   └── utils/
│       └── unique_identifier.py  # Candidate ID and file management
├── voice/                      # Voice modules
│   ├── edgeTTS.py             # Single voice TTS
│   └── multiedgeTTS.py        # Multi-voice panel TTS
├── utils/                      # Utility modules
│   ├── __init__.py
│   ├── resources/
│   │   └── resource_manager.py  # Resource and temp file management
│   ├── logging/
│   │   └── logger_config.py     # Logging configuration
│   ├── validation/
│   │   └── validation.py        # Input validation
│   ├── memory/
│   │   └── memory_utils.py      # Memory management
│   └── audio/
│       └── noise_suppressor.py  # Suppress third-party noise
├── management/                 # Management tools
│   └── check_chromaDB.py      # Database status checker
├── databases/                  # ChromaDB storage
│   └── chroma_db/             # Vector database files
├── logs/                       # Application logs (auto-created)
│   ├── aippro_YYYYMMDD.log   # Detailed logs
│   └── errors.log             # Error logs
├── out/                        # Interview output files
│   └── [candidate_id_name]/   # Individual candidate directories
├── resources/                  # Input files
│   ├── jd.txt                 # Job description
│   └── resume.pdf             # Candidate resume
├── .env                       # Environment variables
└── .env.example               # Example environment file
```

## Interview Flow

1. **Initialization**:
   - Suppress third-party library warnings
   - Validate configuration
   - Database health check
   - Load and validate job description
   - Load and validate resume
   - Generate unique candidate ID
   - Create candidate directory
   - Store job description in ChromaDB

2. **Question Generation**:
   - Check ChromaDB for relevant existing questions
   - Validate retrieved questions (ensure they're actual questions)
   - Generate additional questions using GPT-4.1 if needed
   - Validate OpenAI responses
   - Prepare exactly configured number of questions

3. **Panel Introduction** (Multi-voice mode):
   - Multiple AI voices introduce themselves
   - Set the tone based on configured interview mode

4. **Interview Process** (for each question):
   - Present question using appropriate voice/interviewer
   - Record candidate response with audio quality validation
   - Transcribe response using Whisper (with noise suppression)
   - Validate transcription quality
   - Search for similar high-quality responses in database
   - Generate and ask follow-up question
   - Record and transcribe follow-up response
   - Grade combined responses (0-10 scale)
   - Store responses in ChromaDB with grades
   - Monitor memory usage and cleanup if needed

5. **Finalization**:
   - Calculate average grade and response time
   - Generate overall performance comment
   - Save complete transcript and metadata
   - Store questions in database for future use
   - Find candidates with similar response patterns
   - Deliver final evaluation with appropriate tone
   - Clean up all temporary resources

## Data Persistence

Each interview generates:
- **PostgreSQL Records**: Structured data in database tables
  - Organizations and candidate information
  - Interview sessions with metadata
  - Question bank with classifications  
  - Response grades and analytics
  - Session results and comparisons
- **Unique Candidate Directory**: `out/[candidate_id]_[candidate_name]/`
- **Audio Recordings**: All responses saved as WAV files  
- **Full Transcript**: Complete interview transcript with grades
- **Metadata JSON**: Structured data including:
  - Candidate information
  - Questions and responses
  - Individual grades
  - Response times
  - Overall performance metrics
- **Vector Embeddings**: Questions and responses stored in ChromaDB

## Input Validation

The system validates:
- **Job Descriptions**: Must contain required sections (responsibilities, requirements, skills)
- **Resumes**: Must have extractable text and valid candidate name
- **Audio Quality**: Checks for silence, clipping, and appropriate duration
- **API Responses**: Validates question format and grade values
- **File Names**: Sanitizes all file names to prevent security issues

## Logging and Output

- **Console Output**: Shows only essential information (questions, responses, grades)
- **Log Files**: Detailed debugging information saved to `logs/` directory
- **Error Handling**: Comprehensive error logging with stack traces
- **Noise Suppression**: Filters out SSL errors, warnings, and third-party library messages

## ChromaDB Integration

AIPPro uses ChromaDB to:

1. **Store Standard Questions**: Build a repository of interview questions by job role
2. **Store Candidate Responses**: Save responses with grades for analysis
3. **Find Relevant Questions**: Retrieve appropriate questions for new interviews
4. **Find Similar Responses**: Compare candidate answers to high-performing responses
5. **Find Similar Candidates**: Identify candidates with similar response patterns

Features:
- Automatic retry logic for database operations
- Connection pooling for better performance
- Graceful degradation if database is unavailable
- Telemetry disabled for privacy

## Multi-Voice Panel Features

The multi-voice panel simulates a real interview experience with:

- **Lead Interviewer**: Neutral, professional tone
- **Technical Interviewer**: Focuses on technical details
- **Senior Interviewer**: Calm, experienced perspective
- **HR Representative**: Friendly, welcoming approach
- **Strict Evaluator**: Serious, evaluative tone

Voice selection is automatic based on content:
- Main questions rotate between lead, technical, and senior voices
- Follow-up questions use technical or senior voices
- Evaluations use the strict voice
- Welcoming content uses the HR voice

## Resource Management

- **Automatic Cleanup**: Temporary files are automatically deleted
- **Memory Monitoring**: Tracks memory usage during interviews
- **Garbage Collection**: Clears model caches when memory is high
- **Emergency Cleanup**: Ensures cleanup even on unexpected exit
- **Age-based Cleanup**: Removes old temporary files from previous sessions

## Future Enhancements

- **Web Interface**: Browser-based interface for easier access
- **Video Integration**: Capture and analyze facial expressions and body language
- **Real-time Feedback**: Provide immediate feedback after each response
- **Custom Evaluation Metrics**: Allow customization of grading criteria
- **Interview Templates**: Pre-defined interview patterns for specific roles
- **Candidate Dashboard**: Web interface for candidates to view their results
- **Recruiter Portal**: Analytics and comparison tools for recruiters
- **Multi-language Support**: Conduct interviews in different languages
- **Integration APIs**: Connect with existing HR and ATS systems
- **Batch Processing**: Interview multiple candidates sequentially
- **Advanced Analytics**: Performance trends and insights across candidates

## Troubleshooting

### Common Issues

1. **Audio Issues**: 
   - Ensure your microphone is properly connected and permissions are granted
   - Check audio levels aren't too loud (clipping) or too quiet
   - The system will prompt to re-record if audio quality is poor

2. **PostgreSQL Database Issues**:
   - If database doesn't exist, `setup_db.py` will prompt to create it automatically
   - Use `python setup_db.py --auto-create-db` to skip the prompt
   - Ensure PostgreSQL is running: `sudo systemctl status postgresql`
   - Verify database credentials in `.env` file
   - Test connection: `psql -h localhost -U username -d database_name`
   - Run database validation: `python setup_db.py --validate-only`

3. **ChromaDB Issues**: 
   - Check that the `databases/` directory has write permissions
   - The system will continue without ChromaDB if it fails

4. **API Errors**: 
   - Verify your OpenAI API key is valid and has sufficient credits
   - Check your internet connection
   - The system validates all API responses

5. **PDF Reading**: 
   - Ensure the resume PDF contains extractable text (not scanned images)
   - Check that candidate name is clearly mentioned in the resume
   - The system now filters out email parts that might be mistaken for names

6. **Validation Errors**:
   - Job descriptions must include sections for responsibilities, requirements, and skills
   - Resumes must be at least 100 characters and have a valid candidate name

### Performance Tips

- Keep interviews to 2-5 questions for optimal experience
- Ensure good microphone quality for accurate transcription
- Test with different voice modes to find the best fit for your use case
- Monitor the `logs/` directory size and clean up old logs periodically
- For long interviews, the system automatically manages memory

## Code Quality & Linting

### Linting with Ruff

This project uses [Ruff](https://github.com/astral-sh/ruff) for fast Python linting and code formatting. Ruff is configured to check for code style issues, common errors, and maintain consistent formatting.

### Running Linting Locally

1. **Check for linting issues**:
   ```bash
   ruff check .
   ```

2. **Auto-fix linting issues** (where possible):
   ```bash
   ruff check . --fix
   ```

3. **Check code formatting**:
   ```bash
   ruff format --check .
   ```

4. **Format code automatically**:
   ```bash
   ruff format .
   ```

5. **Show linting statistics**:
   ```bash
   ruff check . --statistics
   ```

### Linting Configuration

Ruff is configured in `pyproject.toml` with:
- Line length: 88 characters (Black compatible)
- Python version: 3.9+
- Enabled rules: pycodestyle (E), Pyflakes (F), isort (I), and more
- Excluded directories: venv, build, dist, migrations, etc.

### CI/CD Integration

Linting is automatically run on:
- Every push to `master` or `main` branches
- Every pull request targeting these branches

The GitHub Actions workflow will fail if there are linting errors or formatting issues.

### Pre-commit Hook (Optional)

To run linting before every commit:
```bash
pip install pre-commit
cat > .pre-commit-config.yaml << EOF
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.8.7
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
EOF
pre-commit install
```

### Debugging

- Check `logs/aippro_YYYYMMDD.log` for detailed execution logs
- Check `logs/errors.log` for error stack traces
- Enable DEBUG level logging by setting `LOG_LEVEL=DEBUG` in your `.env` file
- Available log levels: DEBUG, INFO, WARNING, ERROR, CRITICAL
- Use `check_chromaDB.py` to verify database state

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- OpenAI for Whisper and GPT-4.1
- Microsoft for Edge TTS
- The ChromaDB team for their vector database
- All contributors to the open-source libraries used in this project

## Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## Support

For issues and questions:
- Check the troubleshooting section
- Review logs in the `logs/` directory
- Open an issue on GitHub with relevant log excerpts
