import sounddevice as sd
import numpy as np
import whisper
import scipy.io.wavfile as wavfile
import os
import openai
from gtts import gTTS
import pygame
import time
from datetime import datetime
import pdfplumber
import re
import unique_identifier
from dotenv import load_dotenv
from unique_identifier import generate_candidate_id, create_candidate_directory, save_interview_data, save_interview_session


# Configuration
SAMPLE_RATE = 16000  # For audio recording (Whisper expects 16kHz)
TEMP_WAV = "temp_recording.wav"
TRANSCRIPT_FILE = "interview_transcript.txt"
NUM_QUESTIONS = 2 # Number of interview questions (configurable)
OPENAI_MODEL = "gpt-4o"

# Initialize OpenAI client
load_dotenv()  # Load environment variables from .env file
openai.api_key = os.getenv("OPENAI_API_KEY")
if not openai.api_key:
    raise ValueError("Please set the OPENAI_API_KEY environment variable.")

# Initialize pygame for audio playback
pygame.mixer.init()

def read_file(file_path):
    """Read content from a text file."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read().strip()
            # Extract job title (assuming it starts with "Job Title:")
            job_title_match = re.search(r"Job Title:\s*(.+)", content, re.IGNORECASE)
            job_title = job_title_match.group(1).strip() if job_title_match else "Unknown"
            return content, job_title
    except FileNotFoundError:
        raise FileNotFoundError(f"File {file_path} not found.")

def read_pdf(file_path):
    """Read content from a PDF file using pdfplumber and extract candidate name."""
    try:
        with pdfplumber.open(file_path) as pdf:
            text = ""
            for page in pdf.pages:
                text += page.extract_text() or ""
            if not text.strip():
                raise ValueError("No text could be extracted from the PDF.")
            # Extract candidate name (assuming "Name:" or first line)
            name_match = re.search(r"Name:\s*([^\n]+)", text, re.IGNORECASE)
            if name_match:
                candidate_name = name_match.group(1).strip()
            else:
                # Fallback: Assume name is at the start of the resume
                first_line = text.split("\n")[0].strip()
                candidate_name = first_line if first_line else "Unknown"
            return text.strip(), candidate_name
    except FileNotFoundError:
        raise FileNotFoundError(f"File {file_path} not found.")
    except Exception as e:
        raise ValueError(f"Error reading PDF: {e}")

def generate_interview_questions(jd, resume):
    """Generate interview questions using GPT-4o based on JD and resume."""
    prompt = f"""
    You are an AI interviewer named AIPPro. Your task is to generate exactly {NUM_QUESTIONS} relevant interview questions for a candidate based on the following job description and candidate resume. Ensure the questions are specific, tailored to the job role and the candidate's experience, and encourage detailed responses. Return only the questions as a numbered list.

    **Job Description**:
    {jd}

    **Candidate Resume**:
    {resume}
    """
    response = openai.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=500
    )
    questions = response.choices[0].message.content.strip().split("\n")
    questions = [q.strip() for q in questions if q.strip()]
    if len(questions) < NUM_QUESTIONS:
        print(f"Warning: Only {len(questions)} questions generated instead of {NUM_QUESTIONS}.")
    return questions[:NUM_QUESTIONS]

def record_audio():
    """Record audio from microphone until Enter is pressed."""
    print("Press Enter to start answering...")
    input()
    print("Recording... Press Enter to stop.")
    
    recording = []
    def callback(indata, frames, time, status):
        recording.append(indata.copy())
    
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, callback=callback):
        input()
    
    audio = np.concatenate(recording, axis=0)
    wavfile.write(TEMP_WAV, SAMPLE_RATE, audio)
    return TEMP_WAV

def transcribe_audio(audio_path):
    """Transcribe audio using Whisper."""
    model = whisper.load_model("base")
    result = model.transcribe(audio_path)
    return result["text"].strip()

def text_to_speech(text):
    """Convert text to speech using gTTS and play it faster."""
    tts = gTTS(text=text, lang="en", slow=False)  # Explicitly set to normal speed
    audio_file = "temp_tts.mp3"
    tts.save(audio_file)
    
    pygame.mixer.music.load(audio_file)
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        time.sleep(0.05)  # Reduced sleep for faster playback
    
    pygame.mixer.music.unload()
    os.remove(audio_file)

def grade_response(question, candidate_response, follow_up_response, jd, resume):
    """Grade the candidate's response and follow-up using GPT-4o (0-10 scale)."""
    prompt = f"""
    You are AIPPro, an AI interviewer. You asked the candidate: "{question}"
    The candidate responded: "{candidate_response}"
    You followed up with a question or feedback, and the candidate responded: "{follow_up_response}"
    Based on the job description and resume below, evaluate both responses for relevance, clarity, and alignment with the job requirements. Assign a numerical grade from 0 to 10, where:
    - 0: Completely irrelevant or no response.
    - 5: Moderately relevant, but lacks detail or clarity.
    - 10: Highly relevant, clear, and well-aligned with the job.
    Return only the numerical grade (e.g., 8).

    **Job Description**:
    {jd}

    **Candidate Resume**:
    {resume}
    """
    response = openai.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=10
    )
    try:
        grade = int(response.choices[0].message.content.strip())
        return min(max(grade, 0), 10)
    except ValueError:
        return 5  # Default to moderate grade if parsing fails

def generate_follow_up_response(question, candidate_response, jd, resume):
    """Generate a follow-up question or feedback using GPT-4o."""
    prompt = f"""
    You are AIPPro, an AI interviewer. You asked the candidate: "{question}"
    The candidate responded: "{candidate_response}"
    Based on the job description and resume below, provide a concise follow-up question to clarify or deepen the candidate's response. Ensure the question is specific, relevant, and encourages a detailed answer. Return only the follow-up question.

    **Job Description**:
    {jd}

    **Candidate Resume**:
    {resume}
    """
    response = openai.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=100
    )
    return response.choices[0].message.content.strip()

def calculate_average_grade(grades):
    """Calculate the average grade from a list of grades."""
    return round(sum(grades) / len(grades), 2) if grades else 0

def generate_candidate_comment(question_response_pairs, grades, jd, resume):
    """Generate a comment on the candidate's overall performance."""
    summary = ""
    for i, (question, response, follow_up, _) in enumerate(question_response_pairs, 1):
        summary += f"Question {i}: {question}\nResponse: {response}\nFollow-up Response: {follow_up}\nGrade: {grades[i-1]}/10\n\n"
    prompt = f"""
    You are AIPPro, an AI interviewer. Based on the following interview summary, provide a concise comment (2-3 sentences) on the candidate's overall performance. Highlight strengths and areas for improvement, keeping the tone professional and constructive.

    **Interview Summary**:
    {summary}

    **Job Description**:
    {jd}

    **Candidate Resume**:
    {resume}
    """
    response = openai.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=100
    )
    return response.choices[0].message.content.strip()

def save_transcript(candidate_name, job_title, question_response_pairs, grades, average_grade, candidate_comment):
    """Save the interview transcript to a file."""
    with open(TRANSCRIPT_FILE, "w", encoding="utf-8") as f:
        f.write(f"AIPPro Interview Transcript\n")
        f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Candidate: {candidate_name}\n")
        f.write(f"Position: {job_title}\n\n")
        f.write("Questions and Responses:\n")
        for i, (question, response, follow_up, follow_up_response) in enumerate(question_response_pairs, 1):
            f.write(f"Question {i}: {question}\n")
            f.write(f"Candidate Response: {response}\n")
            f.write(f"Follow-up Question: {follow_up}\n")
            f.write(f"Follow-up Response: {follow_up_response}\n")
            f.write(f"Grade: {grades[i-1]}/10\n\n")
        f.write(f"Average Grade: {average_grade}/10\n\n")
        f.write("Overall Comment:\n")
        f.write(f"{candidate_comment}\n")
    print(f"Transcript saved to {TRANSCRIPT_FILE}")

def main():
    try:
        # Read JD and resume
        jd, job_title = read_file("tests/jd.txt")
        resume, candidate_name = read_pdf("tests/resume.pdf")
        
        # Generate a unique ID for the candidate
        candidate_id = generate_candidate_id()
        print(f"Candidate ID: {candidate_id}")
        
        # Create candidate directory
        candidate_dir = create_candidate_directory(candidate_id, candidate_name)
        
        # Generate interview questions
        print(f"Generating {NUM_QUESTIONS} interview questions...")
        questions = generate_interview_questions(jd, resume)
        if len(questions) < NUM_QUESTIONS:
            print(f"Warning: Only {len(questions)} questions generated instead of {NUM_QUESTIONS}.")
        
        # Initialize lists for transcript
        question_response_pairs = []
        grades = []
        
        # Conduct interview
        for i, question in enumerate(questions, 1):
            print(f"\nQuestion {i}: {question}")
            text_to_speech(question)
            
            # Record and transcribe initial response
            audio_file = record_audio()
            candidate_response = transcribe_audio(audio_file)
            print(f"Candidate Response: {candidate_response}")
            
            # Save the audio file to candidate directory
            saved_audio = save_interview_data(candidate_dir, 'audio', audio_file)
            
            # Generate and ask follow-up question
            follow_up = generate_follow_up_response(question, candidate_response, jd, resume)
            print(f"Follow-up Question: {follow_up}")
            text_to_speech(follow_up)
            
            # Record and transcribe follow-up response
            audio_file_follow_up = record_audio()
            follow_up_response = transcribe_audio(audio_file_follow_up)
            print(f"Follow-up Response: {follow_up_response}")
            
            # Save the follow-up audio file
            saved_follow_up_audio = save_interview_data(candidate_dir, 'audio', audio_file_follow_up)
            
            # Grade the response
            grade = grade_response(question, candidate_response, follow_up_response, jd, resume)
            grades.append(grade)
            
            # Store question, responses, and follow-up
            question_response_pairs.append((question, candidate_response, follow_up, follow_up_response))
        
        # Calculate average grade
        average_grade = calculate_average_grade(grades)
        
        # Generate candidate comment
        candidate_comment = generate_candidate_comment(question_response_pairs, grades, jd, resume)
        
        # Save transcript and metadata
        saved_paths = save_interview_session(
            candidate_id, 
            candidate_name, 
            job_title, 
            question_response_pairs, 
            grades, 
            average_grade, 
            candidate_comment
        )
        
        print(f"Interview data saved to: {saved_paths['candidate_dir']}")
        
        # Final message
        final_message = f"Thank you {candidate_name} for participating in the interview. Your overall score is {average_grade} out of 10. {candidate_comment}"
        print(final_message)
        text_to_speech(final_message)
        
    except Exception as e:
        print(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()
    finally:
        pygame.mixer.quit()

if __name__ == "__main__":
    main()
