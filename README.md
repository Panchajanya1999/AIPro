# AIPPro - AI-Powered Interview System

AIPPro is an advanced AI-driven interview system that conducts automated technical interviews, providing a seamless and objective evaluation experience for both candidates and recruiters.

## Overview

AIPPro leverages state-of-the-art AI technologies to create a comprehensive interview experience:

- **Speech-to-Text**: Using OpenAI's Whisper model to transcribe candidate responses
- **Text-to-Speech**: Google TTS for natural-sounding questions
- **Question Generation**: OpenAI's GPT-4o to create tailored interview questions based on job descriptions and resumes
- **Response Evaluation**: AI-powered grading with contextual follow-up questions
- **Vector Database**: ChromaDB for storing and retrieving questions and responses to improve over time

## Features

- **Automated Interviews**: Conduct full technical interviews without human intervention
- **Dynamic Question Generation**: Questions tailored to job descriptions and candidate resumes
- **Semantic Response Evaluation**: AI-powered grading based on relevance and quality
- **Follow-up Questions**: Context-aware follow-up questions to dive deeper into candidate responses
- **Voice Interaction**: Natural voice interface using speech recognition and synthesis
- **Persistent Storage**: Comprehensive session data with unique candidate identifiers
- **Learning System**: ChromaDB vector database that improves with each interview conducted
- **Response Time Analysis**: Track how long candidates take to formulate responses
- **Similar Response Recognition**: Find patterns across different candidates

## System Architecture

```
┌────────────────┐      ┌───────────────┐      ┌──────────────────┐
│ Text-to-Speech │      │ Speech-to-Text │      │  ChromaDB Vector │
│   (Google TTS) │      │    (Whisper)   │      │     Database     │
└───────┬────────┘      └───────┬───────┘      └─────────┬────────┘
        │                       │                        │
        ▼                       ▼                        ▼
┌──────────────────────────────────────────────────────────────────┐
│                                                                  │
│                       Core Interview Engine                      │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────┐
│                                                                  │
│                 GPT-4o Question & Grading Engine                 │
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
- **Text-to-Speech**: Google TTS (gTTS) for natural voice synthesis
- **Speech-to-Text**: OpenAI Whisper for accurate transcription

### AI Models
- **GPT-4o**: Powers question generation, response evaluation, and follow-up questions
- **Sentence Transformers**: Powers embedding generation for ChromaDB

### Data Storage
- **ChromaDB**: Vector database for semantic storage and retrieval
- **File System**: Structured storage of interview sessions with unique identifiers

### Libraries Used
- `sounddevice`: Audio recording
- `numpy`: Numerical operations
- `whisper`: Speech recognition
- `openai`: GPT-4o API
- `gtts`: Google Text-to-Speech
- `pygame`: Audio playback
- `pdfplumber`: Resume parsing
- `chromadb`: Vector database
- `python-dotenv`: Environment variables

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

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create a `.env` file with your OpenAI API key:
```
OPENAI_API_KEY=your_api_key_here
```

5. Prepare test files:
```
mkdir -p tests
# Add your JD (jd.txt) and resume (resume.pdf) to the tests directory
```

## Usage

Run the interview system:
```bash
python main.py
```

Check ChromaDB statistics:
```bash
python check_chromadb.py
```

## Directory Structure

```
aippro/
├── main.py                 # Main interview system
├── chromaDB.py             # ChromaDB integration
├── unique_identifier.py    # Candidate ID and file management
├── check_chromadb.py       # Database status checker
├── databases/              # ChromaDB storage
│   └── chroma_db/          # Vector database files
├── out/                    # Interview output files
│   └── [candidate_id]/     # Individual candidate directories
├── tests/                  # Test files
│   ├── jd.txt              # Job description
│   └── resume.pdf          # Candidate resume
└── .env                    # Environment variables
```

## Interview Flow

1. **Initialization**:
   - Load job description and resume
   - Generate unique candidate ID
   - Create candidate directory
   - Store job description in ChromaDB

2. **Question Generation**:
   - Retrieve relevant questions from ChromaDB if available
   - Generate new questions using GPT-4o if needed

3. **Interview Process** (for each question):
   - Ask question using text-to-speech
   - Record and transcribe candidate response with timing
   - Generate follow-up question
   - Record and transcribe follow-up response with timing
   - Grade responses

4. **Finalization**:
   - Calculate average grade and response time
   - Generate overall performance comment
   - Save transcript and metadata
   - Store questions and responses in ChromaDB
   - Find similar candidates (if available)

5. **Data Persistence**:
   - Interview audio recordings
   - Full transcript
   - Structured metadata (JSON)
   - Vector embeddings in ChromaDB

## ChromaDB Integration

AIPPro uses ChromaDB to store and retrieve:

1. **Standard Questions**: Reuse relevant questions from previous interviews
2. **Candidate Responses**: Store and analyze responses with their grades
3. **Job Descriptions**: Maintain context for better question generation

The system improves over time as it conducts more interviews, building a comprehensive knowledge base of questions and high-quality responses.

## Future Enhancements

- **Multi-language Support**: Add support for interviews in different languages
- **Video Integration**: Capture and analyze facial expressions and body language
- **Custom Evaluation Metrics**: Allow customization of grading criteria
- **Interview Templates**: Pre-defined interview patterns for specific roles
- **Candidate Dashboard**: Web interface for candidates to view their results
- **Recruiter Portal**: Analytics and comparison tools for recruiters

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- OpenAI for Whisper and GPT-4o
- Google for TTS
- The ChromaDB team for their vector database
- All the open-source libraries that made this project possible
