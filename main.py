import sounddevice as sd
import numpy as np
import whisper
import scipy.io.wavfile as wavfile
import os
import openai
from voice.edgeTTS import EdgeTTSVoice
from voice.multiedgeTTS import MultiVoiceEdgeTTS
import pygame
import time
from datetime import datetime
import pdfplumber
import re
import sys
from dotenv import load_dotenv

# import the config module from config/
from config import config

# import the unique identifier and file management functions
from system.unique_identifier import generate_candidate_id, create_candidate_directory, save_interview_data, save_interview_session

# import ChromaDB functions for question and response management
from system.chromaDB import setup_chromadb, find_relevant_questions, add_standard_questions, store_candidate_response, get_chromadb_stats, find_similar_candidates, find_similar_responses

# import utility functions for managing resources and temporary files
from utils.resource_manager import interview_resources, managed_temp_file, cleanup_audio_files

# import utility for logging
from utils import setup_logging
import logging

# import utility for validation
from utils import (
    ValidationError, 
    sanitize_filename, 
    validate_job_description, 
    validate_resume, 
    validate_audio_quality,
    validate_openai_response
)

# import utility for noise suppression
import utils.noise_suppressor
from utils import (
    suppress_stdout_stderr,
    suppress_specific_warnings,
    quiet_chromadb,
    quiet_whisper,
    quiet_edge_tts
)

# import utitlity for memeory manangement
from utils.memory_utils import MemoryManager

# early setup logging
logger = setup_logging(logging.INFO)

# Validate configuration on startup
if not config.validate():
    raise ValueError("Invalid configuration. Please check the settings.")


if not config.multi_voice_enabled:
    # Create and configure the TTS instance
    edge_tts_voice = EdgeTTSVoice(
        voice=config.default_voice,
        rate=config.voice_rate,
        volume=config.voice_volume
    )
else:
    # Create multi-voice instance
    multi_voice_tts = MultiVoiceEdgeTTS()
    # Set interview mode from config
    multi_voice_tts.set_interview_mode(config.interview_mode)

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
            
            # ADD VALIDATION
            is_valid, error_msg = validate_job_description(content)
            if not is_valid:
                raise ValidationError(f"Invalid job description: {error_msg}")
            
            # Extract job title (existing code)
            job_title_match = re.search(r"Job Title:\s*(.+)", content, re.IGNORECASE)
            job_title = job_title_match.group(1).strip() if job_title_match else "Unknown"
            
            # ADD SANITIZATION
            job_title = sanitize_filename(job_title)
            
            return content, job_title
    except FileNotFoundError:
        logger.error(f"File {file_path} not found")
        raise
    except ValidationError:
        logger.error(f"Validation failed for {file_path}")
        raise

def read_pdf(file_path):
    """Read content from a PDF file using pdfplumber and extract candidate name."""
    try:
        with suppress_specific_warnings():
            with pdfplumber.open(file_path) as pdf:
                text = ""
                for page in pdf.pages:
                    text += page.extract_text() or ""
                if not text.strip():
                    raise ValueError("No text could be extracted from the PDF.")
                    
                # Extract candidate name (existing code)
                name_match = re.search(r"Name:\s*([^\n]+)", text, re.IGNORECASE)
                if name_match:
                    candidate_name = name_match.group(1).strip()
                else:
                    first_line = text.split("\n")[0].strip()
                    candidate_name = first_line if first_line else "Unknown"
                
                # ADD VALIDATION
                is_valid, error_msg = validate_resume(text.strip(), candidate_name)
                if not is_valid:
                    raise ValidationError(f"Invalid resume: {error_msg}")
                
                # ADD SANITIZATION
                candidate_name = sanitize_filename(candidate_name)
                
                return text.strip(), candidate_name
    except FileNotFoundError:
        logger.error(f"PDF file {file_path} not found")
        raise
    except ValidationError:
        logger.error(f"Resume validation failed")
        raise
    except Exception as e:
        logger.error(f"Error reading PDF: {e}")
        raise

def generate_interview_questions(jd, resume):
    """Generate interview questions using GPT-4o and ChromaDB based on JD and resume."""
    
    logger.debug("Generating interview questions")
    # First check if we have relevant questions in the database
    with quiet_chromadb():
        # Use the setup_chromadb function to get the client and questions collection
        client, questions_collection, _ = setup_chromadb()
    standard_questions = find_relevant_questions(questions_collection, jd, resume, n=config.num_questions)
    logger.debug(f"Found {len(standard_questions)} questions from database")

    # Validate standard questions (make sure they're not just the JD itself)
    valid_questions = []
    for q in standard_questions:
        # Check if it's a proper question (contains a question mark or starts with common question words)
        if '?' in q or any(q.strip().lower().startswith(word) for word in ["what", "how", "why", "when", "where", "tell", "explain", "describe"]):
            if len(q) < 1000:  # Also ensure it's not too long (like a full JD)
                valid_questions.append(q)
    logger.debug(f"Validated {len(valid_questions)} questions from database")
    
    # Generate additional questions if needed
    remaining_questions = config.num_questions - len(valid_questions)
    if remaining_questions > 0:
        prompt = f"""
        You are an AI interviewer named AIPPro. Your task is to generate exactly {remaining_questions} relevant interview questions for a candidate based on the following job description and candidate resume. Ensure the questions are specific, tailored to the job role and the candidate's experience, and encourage detailed responses. Return only the questions as a numbered list.

        **Job Description**:
        {jd}

        **Candidate Resume**:
        {resume}
        """
        try:
            response = openai.chat.completions.create(
                model=config.openai_model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=500
            )
            logger.debug("OpenAI response received for additional questions")
        except Exception as e:
            logger.error(f"Error generating additional questions: {e}", exc_info=True)
            raise

        # ADD VALIDATION
        response_text = response.choices[0].message.content.strip()
        is_valid, error_msg = validate_openai_response(response_text, "questions")
        if not is_valid:
            logger.warning(f"Invalid questions from OpenAI: {error_msg}")
            # Fallback to generating again or using defaults
            
        additional_questions = response_text.split("\n")
        additional_questions = [q.strip() for q in additional_questions if q.strip()]
        
    return valid_questions + additional_questions[:remaining_questions]

def record_audio(resource_manager=None):
    """Record audio from microphone until Enter is pressed."""
    print("Press Enter to start answering...")
    input()
    print("Recording... Press Enter to stop.")
    
    recording = []
    def callback(indata, frames, time, status):
        recording.append(indata.copy())
    
    with sd.InputStream(samplerate=config.sample_rate, channels=1, callback=callback):
        input()
    
    audio = np.concatenate(recording, axis=0)
    
    # ADD VALIDATION
    is_valid, error_msg = validate_audio_quality(audio, config.sample_rate)
    if not is_valid:
        logger.warning(f"Audio quality issue: {error_msg}")
        # Optionally ask user to re-record
        print(f"Warning: {error_msg}")
        retry = input("Would you like to try recording again? (y/n): ")
        if retry.lower() == 'y':
            return record_audio(resource_manager)  # Recursive retry
    
    # Use managed temp file if no resource manager provided
    if resource_manager:
        wavfile.write(config.temp_wav_file, config.sample_rate, audio)
        resource_manager.add_temp_file(config.temp_wav_file)
        return config.temp_wav_file
    else:
        with managed_temp_file(suffix='.wav') as temp_wav:
            wavfile.write(temp_wav, config.sample_rate, audio)
            return temp_wav

def transcribe_audio(audio_path):
    """Transcribe audio using Whisper."""
    with quiet_whisper():
        model = whisper.load_model(config.whisper_model)
    result = model.transcribe(audio_path)
    transcribed_text = result["text"].strip()
    
    # ADD VALIDATION
    if not transcribed_text or len(transcribed_text) < 5:
        logger.warning("Transcription too short or empty")
        return "[No audible response detected]"
    
    return transcribed_text

def text_to_speech(text):
    if config.multi_voice_enabled:
        """Convert text to speech using multi-voice panel."""
        logger.debug(f"Speaking with multi-voice TTS: {text}")
        multi_voice_tts.speak(text)
    else:
        """Convert text to speech using EdgeTTS."""
        logger.debug(f"Speaking with EdgeTTS: {text}")
        edge_tts_voice.speak(text)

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

    logger.debug("Grading candidate response")
    response = openai.chat.completions.create(
        model=config.openai_model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=10
    )

    logger.debug("OpenAI response received for grading")

    # ADD VALIDATION
    grade_text = response.choices[0].message.content.strip()
    is_valid, error_msg = validate_openai_response(grade_text, "grade")
    
    if is_valid:
        return int(grade_text)
    else:
        logger.warning(f"Invalid grade format: {error_msg}, using default")
        return config.default_grade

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
    logger.debug("Generating follow-up question")
    response = openai.chat.completions.create(
        model=config.openai_model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=100
    )
    return response.choices[0].message.content.strip()

def calculate_average_grade(grades):
    """Calculate the average grade from a list of grades."""
    return round(sum(grades) / len(grades), 2) if grades else 0

def generate_candidate_comment(question_response_pairs, grades, jd, resume):
    """Generate a comment on the candidate's overall performance."""
    logger.debug("Generating overall performance comment")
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
        model=config.openai_model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=100
    )
    return response.choices[0].message.content.strip()

def save_transcript(candidate_name, job_title, question_response_pairs, grades, average_grade, candidate_comment):
    """Save the interview transcript to a file."""
    with open(config.transcript_file, "w", encoding="utf-8") as f:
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
    logger.info(f"Transcript saved to {config.transcript_file}")

def main():
    # Clean up any old temporary files from previous runs
    cleanup_audio_files(max_age_hours=1)
    
    # call memory management context manager to handle temporary files
    memory_manager = MemoryManager(threshold_mb=500)
    
    with interview_resources() as resource_manager:
        try:
            # Start database health check
            with suppress_specific_warnings():
                try:
                    stats = get_chromadb_stats()
                    logger.info(f"Database status: {stats['standard_questions_count']} standard questions and {stats['candidate_responses_count']} candidate responses stored")
                except Exception as e:
                    logger.warning(f"Database health check warning: {e}")
            
            # Read JD and resume
            jd, job_title = read_file("resources/jd.txt")
            resume, candidate_name = read_pdf("resources/resume.pdf")
            
            # Store job description in ChromaDB for future context
            with quiet_chromadb():
                # Use the setup_chromadb function to get the client and questions collection
                _, questions_collection, _ = setup_chromadb()
            try:
                # Create a unique ID for the job description
                jd_id = f"jd_{job_title.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}"
                questions_collection.upsert(
                    documents=[jd],
                    ids=[jd_id],
                    metadatas=[{"job_title": job_title, "type": "job_description"}]
                )
                logger.info(f"Job description stored with ID: {jd_id}")
            except Exception as e:
                logger.error(f"Failed to store job description: {e}")
            
            # Generate a unique ID for the candidate
            candidate_id = generate_candidate_id()
            logger.info(f"Candidate ID: {candidate_id}")
            
            # Create candidate directory
            candidate_dir = create_candidate_directory(candidate_id, candidate_name)
            
            # Generate interview questions
            logger.info(f"Generating {config.num_questions} interview questions...")
            questions = generate_interview_questions(jd, resume)
            if len(questions) < config.num_questions:
                logger.warning(f"Warning: Only {len(questions)} questions generated instead of {config.num_questions}.")
            
            # Initialize lists for transcript
            question_response_pairs = []
            grades = []
            response_times = []
            
            if config.multi_voice_enabled:
                # Optional: Add intimidating panel introduction after generating questions
                print("\n=== Interview Panel Introduction ===")
                multi_voice_tts.panel_introduction()
                time.sleep(1)  # Dramatic pause
            
            # Conduct interview
            for i, question in enumerate(questions, 1):
                logger.info(f"\nQuestion {i}: {question}")
                text_to_speech(question)
                
                # Record and transcribe initial response with timing
                start_time = time.time()
                audio_file = record_audio(resource_manager)
                end_time = time.time()
                response_time = round(end_time - start_time, 2)
                response_times.append(response_time)
                
                candidate_response = transcribe_audio(audio_file)
                logger.info(f"Candidate Response: {candidate_response}")
                logger.debug(f"Response time: {response_time} seconds")
                
                # Save the audio file to candidate directory
                saved_audio = save_interview_data(candidate_dir, 'audio', audio_file)
                
                # Look for similar high-quality responses for this question
                with quiet_chromadb():
                    # Use the setup_chromadb function to get the client and candidate responses collection  
                    _, _, candidate_responses_collection = setup_chromadb()
                try:
                    similar_responses, similar_metadata = find_similar_responses(
                        candidate_responses_collection, 
                        candidate_response, 
                        min_grade=8, 
                        n=2
                    )
                    if similar_responses and len(similar_responses) > 0:
                        logger.info(f"Found {len(similar_responses)} similar high-quality responses for reference")
                except Exception as e:
                    logger.error(f"Error finding similar responses: {e}")
                    similar_responses = []
                    similar_metadata = []
                
                # Generate and ask follow-up question
                follow_up = generate_follow_up_response(question, candidate_response, jd, resume)
                print(f"Follow-up Question: {follow_up}")
                text_to_speech(follow_up)
                
                # Record and transcribe follow-up response with timing
                start_time_follow_up = time.time()
                audio_file_follow_up = record_audio(resource_manager)
                end_time_follow_up = time.time()
                follow_up_response_time = round(end_time_follow_up - start_time_follow_up, 2)
                
                follow_up_response = transcribe_audio(audio_file_follow_up)
                logger.info(f"Follow-up Response: {follow_up_response}")
                logger.debug(f"Follow-up response time: {follow_up_response_time} seconds")
                
                # Save the follow-up audio file
                saved_follow_up_audio = save_interview_data(candidate_dir, 'audio', audio_file_follow_up)
                
                # Grade the response
                grade = grade_response(question, candidate_response, follow_up_response, jd, resume)
                grades.append(grade)
                
                # Store responses in ChromaDB
                try:
                    store_candidate_response(
                        candidate_responses_collection, 
                        question, 
                        candidate_response, 
                        grade, 
                        candidate_id
                    )
                    logger.info(f"Stored response in database with grade: {grade}/10")
                    
                    store_candidate_response(
                        candidate_responses_collection, 
                        follow_up,
                        follow_up_response,
                        grade,
                        candidate_id
                    )
                    logger.info(f"Stored follow-up response in database")
                except Exception as e:
                    logger.warning(f"Failed to store responses in database: {e}")
                
                # Store question, responses, and follow-up
                question_response_pairs.append((question, candidate_response, follow_up, follow_up_response))
                
                # ============= ADD MEMORY CHECK HERE =============
                # Check memory every 3 questions (for longer interviews)
                # Since you're using 1-based indexing (i starts at 1), check when i is divisible by 3
                if i % 3 == 0 and memory_manager.check_memory():
                    logger.info("High memory usage detected, performing cleanup...")
                    memory_manager.cleanup()
                # =================================================
            
            # Calculate average grade
            average_grade = calculate_average_grade(grades)
            
            # Calculate average response time
            average_response_time = round(sum(response_times) / len(response_times), 2) if response_times else 0
            print(f"Average response time: {average_response_time} seconds")
            
            # Generate candidate comment
            candidate_comment = generate_candidate_comment(question_response_pairs, grades, jd, resume)
            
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
                extra_metadata=response_time_data
            )
            
            # Register the transcript file for cleanup if needed
            if config.transcript_file and os.path.exists(config.transcript_file):
                resource_manager.add_temp_file(config.transcript_file)
            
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
                    " ".join([pair[1] for pair in question_response_pairs]),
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
            if config.multi_voice_enabled:
                # Use strict voice for final evaluation
                if average_grade < 7:
                    multi_voice_tts.speak_with_emotion(final_message, "serious")
                else:
                    multi_voice_tts.speak_with_emotion(final_message, "neutral")
            else:
                text_to_speech(final_message)
            
        except Exception as e:
            logger.error(f"An error occurred: {e}")
            import traceback
            traceback.print_exc()
            raise  # Re-raise to ensure cleanup happens

if __name__ == "__main__":
    try:
        logger.info("Starting AIPPro Interview System")
        logger.info(f"Configuration: {config.num_questions} questions, "
                   f"{'multi-voice' if config.multi_voice_enabled else 'single-voice'} mode")
        main()
        logger.info("Interview completed successfully")
    except KeyboardInterrupt:
        logger.info("Interview interrupted by user")
    except Exception as e:
        logger.error(f"Interview failed: {e}", exc_info=True)
        sys.exit(1)
    finally:
        # Cleanup temporary audio files
        cleanup_audio_files(max_age_hours=1)
        logger.info("Temporary audio files cleaned up")
        pygame.mixer.quit()
        logger.info("Pygame mixer quit")
        logger.info("AIPPro Interview System shutdown complete")
        sys.exit(0)
# Ensure cleanup on exit

