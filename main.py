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
import system.unique_identifier
from dotenv import load_dotenv

# import existing modules
from system.unique_identifier import generate_candidate_id, create_candidate_directory, save_interview_data, save_interview_session
from system.chromaDB import setup_chromadb, find_relevant_questions, add_standard_questions, store_candidate_response, get_chromadb_stats, find_similar_candidates, find_similar_responses
from system.visual_analysis import VisualAnalyzer

# Configuration
SAMPLE_RATE = 16000  # For audio recording (Whisper expects 16kHz)
TEMP_WAV = "temp_recording.wav"
TRANSCRIPT_FILE = "interview_transcript.txt"
NUM_QUESTIONS = 2 # Number of interview questions (configurable)
ENABLE_VISUAL_ANALYSIS = True  # Set to False to disable visual analysis
OPENAI_MODEL = "gpt-4o"

# Initialize OpenAI client
load_dotenv()  # Load environment variables from .env file

# look for openai key in env if exported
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
    """Generate interview questions using GPT-4o and ChromaDB based on JD and resume."""
    
    # First check if we have relevant questions in the database
    client, questions_collection, _ = setup_chromadb()
    standard_questions = find_relevant_questions(questions_collection, jd, resume, n=NUM_QUESTIONS)
    
    # Validate standard questions (make sure they're not just the JD itself)
    valid_questions = []
    for q in standard_questions:
        # Check if it's a proper question (contains a question mark or starts with common question words)
        if '?' in q or any(q.strip().lower().startswith(word) for word in ["what", "how", "why", "when", "where", "tell", "explain", "describe"]):
            if len(q) < 1000:  # Also ensure it's not too long (like a full JD)
                valid_questions.append(q)
    
    # Generate additional questions if needed
    remaining_questions = NUM_QUESTIONS - len(valid_questions)
    if remaining_questions > 0:
        prompt = f"""
        You are an AI interviewer named AIPPro. Your task is to generate exactly {remaining_questions} relevant interview questions for a candidate based on the following job description and candidate resume. Ensure the questions are specific, tailored to the job role and the candidate's experience, and encourage detailed responses. Return only the questions as a numbered list.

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
        additional_questions = response.choices[0].message.content.strip().split("\n")
        additional_questions = [q.strip() for q in additional_questions if q.strip()]
        
    return valid_questions + additional_questions[:remaining_questions]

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

# use VisualAnalyzer
def enrich_grade_with_visual_analysis(grade, question, candidate_response, visual_data, jd, resume):
    """Enrich the interview grade with visual analysis data."""
    if not visual_data or not ENABLE_VISUAL_ANALYSIS:
        return grade
    
    prompt = f"""
    You are AIPPro, an AI interviewer. You asked the candidate: "{question}"
    The candidate responded: "{candidate_response}"
    
    During this response, the visual analysis system observed the following about the candidate's behavior:
    {visual_data}
    
    Based on both the verbal response and the non-verbal cues, and considering the job description and resume below, 
    adjust the original grade of {grade}/10. Consider confidence, engagement, and body language.
    Return only the numerical adjusted grade (e.g., 8).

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
        adjusted_grade = int(response.choices[0].message.content.strip())
        return min(max(adjusted_grade, 0), 10)
    except ValueError:
        return grade  # Return original grade if parsing fails

def generate_visual_summary(visual_analyzer, jd):
    """Generate a summary of the candidate's visual cues during the interview."""
    if not visual_analyzer or not ENABLE_VISUAL_ANALYSIS:
        return "Visual analysis was not enabled for this interview."
    
    report = visual_analyzer.generate_interview_report()
    
    # Use GPT-4o to generate a summary
    observations = report["sample_observations"]
    observations_text = "\n".join(observations)
    
    prompt = f"""
    As AIPPro, summarize the following visual observations from an interview candidate. 
    Focus on body language, engagement, confidence, and other non-verbal cues that might 
    be relevant for the job described below. Keep your summary concise (3-4 sentences).

    **Visual Observations**:
    {observations_text}

    **Job Description**:
    {jd}
    """
    
    response = openai.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=150
    )
    
    return response.choices[0].message.content.strip()

def main():
    global ENABLE_VISUAL_ANALYSIS
    
    try:
        # Start database health check
        try:
            stats = get_chromadb_stats()
            print(f"Database status: {stats['standard_questions_count']} standard questions and {stats['candidate_responses_count']} candidate responses stored")
        except Exception as e:
            print(f"Database health check warning: {e}")
        
        # Read JD and resume
        jd, job_title = read_file("resources/jd.txt")
        resume, candidate_name = read_pdf("resources/resume.pdf")
        
        # Store job description in ChromaDB for future context
        _, questions_collection, _ = setup_chromadb()
        try:
            # Create a unique ID for the job description
            jd_id = f"jd_{job_title.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}"
            questions_collection.upsert(
                documents=[jd],
                ids=[jd_id],
                metadatas=[{"job_title": job_title, "type": "job_description"}]
            )
            print(f"Job description stored with ID: {jd_id}")
        except Exception as e:
            print(f"Failed to store job description: {e}")
        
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
        
        # Initialize the visual analyzer if enabled
        visual_analyzer = None
        if ENABLE_VISUAL_ANALYSIS:
            try:
                visual_analyzer = VisualAnalyzer(
                    instruction="Describe the candidate's body language, facial expressions, and any visible emotions or reactions."
                )
                visual_analyzer.start()
                print("Visual analysis started")
            except Exception as e:
                print(f"Warning: Could not start visual analysis: {e}")
                ENABLE_VISUAL_ANALYSIS = False
        
        # Initialize lists for transcript
        question_response_pairs = []
        grades = []
        response_times = []
        # Initialize visual observations list
        visual_observations = []
        
        # Conduct interview
        for i, question in enumerate(questions, 1):
            print(f"\nQuestion {i}: {question}")
            text_to_speech(question)
            
            # If visual analysis is enabled, set a specific instruction for this question
            if visual_analyzer and ENABLE_VISUAL_ANALYSIS:
                visual_analyzer.set_instruction(
                    f"Observe the candidate while they answer question: {question}. Describe their body language, facial expressions, and confidence level."
                )
            
            # Record and transcribe initial response with timing
            start_time = time.time()
            audio_file = record_audio()
            end_time = time.time()
            response_time = round(end_time - start_time, 2)
            response_times.append(response_time)
            
            candidate_response = transcribe_audio(audio_file)
            print(f"Candidate Response: {candidate_response}")
            print(f"Response time: {response_time} seconds")
            
            # Get visual analysis if available
            visual_data = None
            if visual_analyzer and ENABLE_VISUAL_ANALYSIS:
                visual_data = visual_analyzer.get_latest_analysis()
                visual_observations.append(visual_data)
                print(f"Visual analysis: {visual_data}")
            
            # Save the audio file to candidate directory
            saved_audio = save_interview_data(candidate_dir, 'audio', audio_file)
            
            # Look for similar high-quality responses for this question
            _, _, candidate_responses_collection = setup_chromadb()
            try:
                similar_responses, similar_metadata = find_similar_responses(
                    candidate_responses_collection, 
                    candidate_response, 
                    min_grade=8, 
                    n=2
                )
                if similar_responses and len(similar_responses) > 0:
                    print(f"Found {len(similar_responses)} similar high-quality responses for reference")
            except Exception as e:
                print(f"Error finding similar responses: {e}")
                similar_responses = []
                similar_metadata = []
            
            # Generate and ask follow-up question
            follow_up = generate_follow_up_response(question, candidate_response, jd, resume)
            print(f"Follow-up Question: {follow_up}")
            text_to_speech(follow_up)
            
            # Record and transcribe follow-up response with timing
            start_time_follow_up = time.time()
            audio_file_follow_up = record_audio()
            end_time_follow_up = time.time()
            follow_up_response_time = round(end_time_follow_up - start_time_follow_up, 2)
            
            follow_up_response = transcribe_audio(audio_file_follow_up)
            print(f"Follow-up Response: {follow_up_response}")
            print(f"Follow-up response time: {follow_up_response_time} seconds")
            
            # Get visual analysis for follow-up if available
            follow_up_visual_data = None
            if visual_analyzer and ENABLE_VISUAL_ANALYSIS:
                follow_up_visual_data = visual_analyzer.get_latest_analysis()
                visual_observations.append(follow_up_visual_data)
                print(f"Follow-up visual analysis: {follow_up_visual_data}")
            
            # Save the follow-up audio file
            saved_follow_up_audio = save_interview_data(candidate_dir, 'audio', audio_file_follow_up)
            
            # Grade the response
            base_grade = grade_response(question, candidate_response, follow_up_response, jd, resume)
            
            # Enrich grade with visual data if available
            final_grade = base_grade
            if visual_data and ENABLE_VISUAL_ANALYSIS:
                final_grade = enrich_grade_with_visual_analysis(
                    base_grade, question, candidate_response, visual_data, jd, resume
                )
                print(f"Grade adjusted from {base_grade} to {final_grade} based on visual analysis")
            
            grades.append(final_grade)
            
            # Store initial response in ChromaDB
            try:
                store_candidate_response(
                    candidate_responses_collection, 
                    question, 
                    candidate_response, 
                    grade, 
                    candidate_id
                )
                print(f"Stored response in database with grade: {grade}/10")
            except Exception as e:
                print(f"Failed to store response in database: {e}")
            
            # Store follow-up response in ChromaDB
            try:
                store_candidate_response(
                    candidate_responses_collection, 
                    follow_up,  # The follow-up question
                    follow_up_response,  # The candidate's response to the follow-up
                    grade,  # Using same grade for simplicity
                    candidate_id
                )
                print(f"Stored follow-up response in database")
            except Exception as e:
                print(f"Failed to store follow-up response in database: {e}")
            
            # Store question, responses, and follow-up
            question_response_pairs.append((question, candidate_response, follow_up, follow_up_response))
        
        # Stop visual analysis if it was running
        if visual_analyzer and ENABLE_VISUAL_ANALYSIS:
            visual_analyzer.stop()
            print("Visual analysis stopped")
        
        # Calculate average grade
        average_grade = calculate_average_grade(grades)
        
        # Calculate average response time
        average_response_time = round(sum(response_times) / len(response_times), 2) if response_times else 0
        print(f"Average response time: {average_response_time} seconds")
        
        # Generate candidate comment
        candidate_comment = generate_candidate_comment(question_response_pairs, grades, jd, resume)
        
        # Generate visual analysis summary if available
        visual_summary = None
        if ENABLE_VISUAL_ANALYSIS and visual_analyzer:
            visual_summary = generate_visual_summary(visual_analyzer, jd)
            print(f"Visual analysis summary: {visual_summary}")
        
        # Combine verbal and visual observations in final assessment
        if visual_summary:
            candidate_comment += f"\n\nVisual Assessment: {visual_summary}"
        
        # Add response time information to the session metadata
        response_time_data = {
            "response_times": response_times,
            "average_response_time": average_response_time
        }
        
        # Save transcript and metadata
        saved_paths = save_interview_session(
            candidate_id, 
            candidate_name, 
            job_title, 
            question_response_pairs, 
            grades, 
            average_grade, 
            candidate_comment,
            extra_metadata=response_time_data,
            visual_summary=visual_summary,
            enable_visual_analysis=ENABLE_VISUAL_ANALYSIS,
            visual_observations=visual_observations
        )
        
        # Add interview questions to the standard question database
        try:
            added = add_standard_questions(
                questions_collection, 
                job_title, 
                [q[0] for q in question_response_pairs]
            )
            if added:
                print(f"Added {len(question_response_pairs)} questions to the database for future use")
        except Exception as e:
            print(f"Failed to add questions to database: {e}")
        
        # Find similar candidates based on performance
        try:
            similar_candidates = find_similar_candidates(
                candidate_responses_collection,
                " ".join([pair[1] for pair in question_response_pairs]),  # Combining all responses
                n=3
            )
            if similar_candidates and len(similar_candidates) > 0:
                print(f"Found {len(similar_candidates)} candidates with similar response patterns")
        except Exception as e:
            print(f"Error finding similar candidates: {e}")
            similar_candidates = []
        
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
        # Ensure visual analyzer is stopped
        if 'visual_analyzer' in locals() and visual_analyzer and ENABLE_VISUAL_ANALYSIS:
            visual_analyzer.stop()
        
        pygame.mixer.quit()

if __name__ == "__main__":
    main()
