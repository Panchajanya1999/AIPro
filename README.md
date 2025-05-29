# AIPPro - AI-Powered Interview System

AIPPro is an advanced AI-driven interview system that conducts automated technical interviews, providing a seamless and objective evaluation experience for both candidates and recruiters.

## Overview

AIPPro leverages state-of-the-art AI technologies to create a comprehensive interview experience:

- **Speech-to-Text**: Using OpenAI's Whisper model to transcribe candidate responses
- **Text-to-Speech**: Microsoft Edge TTS with multi-voice panel simulation for natural-sounding questions
- **Question Generation**: OpenAI's GPT-4.1 to create tailored interview questions based on job descriptions and resumes
- **Response Evaluation**: AI-powered grading with contextual follow-up questions
- **Vector Database**: ChromaDB for storing and retrieving questions and responses to improve over time
- **Multi-Voice Panel**: Simulates a real interview panel with different interviewer personalities

## Features

- **Automated Interviews**: Conduct full technical interviews without human intervention
- **Dynamic Question Generation**: Questions tailored to job descriptions and candidate resumes
- **Semantic Response Evaluation**: AI-powered grading based on relevance and quality (0-10 scale)
- **Follow-up Questions**: Context-aware follow-up questions to dive deeper into candidate responses
- **Multi-Voice Interview Panel**: Different AI voices simulate multiple interviewers with varying personalities
- **Voice Interaction**: Natural voice interface using speech recognition and synthesis
- **Persistent Storage**: Comprehensive session data with unique candidate identifiers
- **Learning System**: ChromaDB vector database that improves with each interview conducted
- **Response Time Analysis**: Track how long candidates take to formulate responses
- **Similar Response Recognition**: Find patterns across different candidates
- **Configurable Interview Length**: Easily adjust the number of questions (NUM_QUESTIONS)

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
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────┐
│                                                                  │
│                 GPT-4.1 Question & Grading Engine                 │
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
- **Speech-to-Text**: OpenAI Whisper for accurate transcription

### AI Models
- **GPT-4.1**: Powers question generation, response evaluation, and follow-up questions
- **Sentence Transformers**: Powers embedding generation for ChromaDB (all-MiniLM-L6-v2)

### Data Storage
- **ChromaDB**: Vector database for semantic storage and retrieval
  - Standard questions collection
  - Candidate responses collection
  - Job descriptions storage
- **File System**: Structured storage of interview sessions with unique identifiers

### Libraries Used
- `sounddevice`: Audio recording
- `numpy`: Numerical operations
- `whisper`: Speech recognition
- `openai`: GPT-4.1 API
- `edge-tts`: Microsoft Edge Text-to-Speech
- `pygame`: Audio playback
- `pdfplumber`: Resume parsing
- `chromadb`: Vector database
- `python-dotenv`: Environment variables
- `scipy`: Audio file handling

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

5. Prepare interview files:
```bash
mkdir -p resources
# Add your job description (jd.txt) and candidate resume (resume.pdf) to the resources directory
```

## Usage

### Running an Interview

Run the interview system:
```bash
python main.py
```

### Configuration Options

In `main.py`, you can configure:
- `NUM_QUESTIONS`: Number of interview questions (default: 2)
- `MULTI`: Enable/disable multi-voice panel (default: True)
- `OPENAI_MODEL`: GPT model to use (default: "gpt-4.1")

### Multi-Voice Panel Modes

When using multi-voice mode, you can set different interview tones:
```python
multi_voice_tts.set_interview_mode("challenging")  # Options: "friendly", "normal", "challenging", "intimidating"
```

### Checking Database Status

Check ChromaDB statistics:
```bash
cd management
python check_chromaDB.py
```

## Directory Structure

```
aippro/
├── main.py                     # Main interview system
├── system/                     # System modules
│   ├── chromaDB.py            # ChromaDB integration
│   └── unique_identifier.py   # Candidate ID and file management
├── voice/                      # Voice modules
│   ├── edgeTTS.py             # Single voice TTS
│   └── multiedgeTTS.py        # Multi-voice panel TTS
├── management/                 # Management tools
│   └── check_chromaDB.py      # Database status checker
├── databases/                  # ChromaDB storage
│   └── chroma_db/             # Vector database files
├── out/                        # Interview output files
│   └── [candidate_id_name]/   # Individual candidate directories
├── resources/                  # Input files
│   ├── jd.txt                 # Job description
│   └── resume.pdf             # Candidate resume
└── .env                       # Environment variables
```

## Interview Flow

1. **Initialization**:
   - Database health check
   - Load job description and extract job title
   - Load resume and extract candidate name
   - Generate unique candidate ID
   - Create candidate directory
   - Store job description in ChromaDB

2. **Question Generation**:
   - Check ChromaDB for relevant existing questions
   - Validate retrieved questions (ensure they're actual questions)
   - Generate additional questions using GPT-4.1 if needed
   - Prepare exactly NUM_QUESTIONS for the interview

3. **Panel Introduction** (Multi-voice mode):
   - Multiple AI voices introduce themselves
   - Set the tone for the interview

4. **Interview Process** (for each question):
   - Present question using appropriate voice/interviewer
   - Record candidate response with timing
   - Transcribe response using Whisper
   - Search for similar high-quality responses in database
   - Generate and ask follow-up question
   - Record and transcribe follow-up response with timing
   - Grade combined responses (0-10 scale)
   - Store responses in ChromaDB with grades

5. **Finalization**:
   - Calculate average grade and response time
   - Generate overall performance comment
   - Save complete transcript and metadata
   - Store questions in database for future use
   - Find candidates with similar response patterns
   - Deliver final evaluation with appropriate tone

## Data Persistence

Each interview generates:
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

## ChromaDB Integration

AIPPro uses ChromaDB to:

1. **Store Standard Questions**: Build a repository of interview questions by job role
2. **Store Candidate Responses**: Save responses with grades for analysis
3. **Find Relevant Questions**: Retrieve appropriate questions for new interviews
4. **Find Similar Responses**: Compare candidate answers to high-performing responses
5. **Find Similar Candidates**: Identify candidates with similar response patterns

The system validates retrieved questions to ensure they are actual questions (containing "?" or starting with question words) and not job descriptions or other text.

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

## Troubleshooting

### Common Issues

1. **Audio Issues**: Ensure your microphone is properly connected and permissions are granted
2. **Database Errors**: Check that the `databases/` directory has write permissions
3. **API Errors**: Verify your OpenAI API key is valid and has sufficient credits
4. **PDF Reading**: Ensure the resume PDF contains extractable text (not scanned images)

### Performance Tips

- Keep interviews to 2-5 questions for optimal experience
- Ensure good microphone quality for accurate transcription
- Test with different voice modes to find the best fit for your use case

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- OpenAI for Whisper and GPT-4.1
- Microsoft for Edge TTS
- The ChromaDB team for their vector database
- All contributors to the open-source libraries used in this project
