import json
import os
import uuid
from datetime import datetime

from dotenv import load_dotenv

from utils import sanitize_filename

# Load environment variables
load_dotenv()

# Output directory configuration
OUTPUT_DIR = os.getenv("OUTPUT_DIR", "out")


def generate_candidate_id():
    """Generate a unique identifier for each candidate."""
    return str(uuid.uuid4())[:8]  # Using first 8 characters of UUID for readability


# In create_candidate_directory function:
def create_candidate_directory(candidate_id, candidate_name):
    """Create a directory structure for storing candidate-specific files."""

    # Create base output directory if it doesn't exist
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    # ADD SANITIZATION
    safe_name = sanitize_filename(candidate_name.replace(" ", "_"))

    # Create candidate-specific directory with ID and sanitized name
    candidate_dir = os.path.join(OUTPUT_DIR, f"{candidate_id}_{safe_name}")
    if not os.path.exists(candidate_dir):
        os.makedirs(candidate_dir)

    return candidate_dir


def save_interview_data(candidate_dir, data_type, data):
    """Save interview data to the candidate directory.

    Args:
        candidate_dir (str): Path to candidate directory
        data_type (str): Type of data (e.g., 'transcript', 'audio', 'metadata')
        data: The data to save (can be text, dict, etc.)
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if data_type == "transcript":
        # Save as text file
        file_path = os.path.join(candidate_dir, f"{timestamp}_transcript.txt")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(data)

    elif data_type == "metadata":
        # Save as JSON
        file_path = os.path.join(candidate_dir, f"{timestamp}_metadata.json")
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    elif data_type == "parsed_resume":
        # Save parsed resume data as JSON
        file_path = os.path.join(candidate_dir, f"{timestamp}_parsed_resume.json")
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    elif data_type == "audio":
        # Save audio file (assuming data is a file path)
        file_extension = os.path.splitext(data)[1]
        file_path = os.path.join(
            candidate_dir, f"{timestamp}_recording{file_extension}"
        )
        # If data is a path to an existing audio file, copy it
        if os.path.exists(data):
            import shutil

            shutil.copy2(data, file_path)

    return file_path


def save_interview_session(
    candidate_id,
    candidate_name,
    job_title,
    question_response_pairs,
    grades,
    average_grade,
    candidate_comment,
    extra_metadata=None,
):
    """Save a complete interview session."""
    # Create candidate directory
    candidate_dir = create_candidate_directory(candidate_id, candidate_name)

    # Prepare session metadata
    session_metadata = {
        "candidate_id": candidate_id,
        "candidate_name": candidate_name,
        "job_title": job_title,
        "interview_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "average_grade": average_grade,
        "questions": [],
    }

    # Add any extra metadata if provided
    if extra_metadata:
        session_metadata.update(extra_metadata)

    # Extract response times for mapping
    response_times = extra_metadata.get("response_times", []) if extra_metadata else []

    # Add each question and response to metadata with proper structure
    question_counter = 1
    response_time_index = 0

    for i, qr_data in enumerate(question_response_pairs, 1):
        # Get response time for this parent question
        parent_response_time = (
            response_times[response_time_index]
            if response_time_index < len(response_times)
            else None
        )
        response_time_index += 1

        # Add parent question
        parent_question_data = {
            "question_id": f"q{question_counter}",
            "question_number": question_counter,
            "question_type": "parent",
            "parent_question_id": None,
            "question": qr_data["question"],
            "response": qr_data["response"],
            "grade": qr_data.get("grades", {}).get(
                "parent", grades[i - 1] if i <= len(grades) else 0
            ),
            "response_time": parent_response_time,
        }
        session_metadata["questions"].append(parent_question_data)
        parent_question_id = f"q{question_counter}"
        question_counter += 1

        # Add follow-up questions as separate entries
        follow_ups = qr_data.get("follow_ups", [])
        follow_up_grades = qr_data.get("grades", {}).get("follow_ups", [])

        for j, (follow_up_question, follow_up_response) in enumerate(follow_ups):
            follow_up_grade = (
                follow_up_grades[j].get("grade", 0) if j < len(follow_up_grades) else 0
            )

            # Get response time for this follow-up (if available)
            follow_up_response_time = (
                response_times[response_time_index]
                if response_time_index < len(response_times)
                else None
            )
            response_time_index += 1

            follow_up_data = {
                "question_id": f"q{question_counter}",
                "question_number": question_counter,
                "question_type": "follow_up",
                "parent_question_id": parent_question_id,
                "question": follow_up_question,
                "response": follow_up_response,
                "grade": follow_up_grade,
                "response_time": follow_up_response_time,
            }
            session_metadata["questions"].append(follow_up_data)
            question_counter += 1

        # Add summary for the parent question with final averaged grade
        parent_question_data["final_grade"] = qr_data.get(
            "final_grade", grades[i - 1] if i <= len(grades) else 0
        )
        parent_question_data["follow_up_count"] = len(follow_ups)

    # Add final comment
    session_metadata["overall_comment"] = candidate_comment

    # Save metadata
    metadata_path = save_interview_data(candidate_dir, "metadata", session_metadata)

    # Create and save transcript
    transcript = "AIPPro Interview Transcript\n"
    transcript += f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    transcript += f"Candidate ID: {candidate_id}\n"
    transcript += f"Candidate: {candidate_name}\n"
    transcript += f"Position: {job_title}\n\n"
    transcript += "Questions and Responses:\n"

    # Debug: Log the number of questions
    print(f"[DEBUG] Number of question_response_pairs: {len(question_response_pairs)}")

    if not question_response_pairs:
        transcript += "[No questions and responses recorded]\n\n"
    else:
        for i, qr_data in enumerate(question_response_pairs, 1):
            transcript += f"\nQuestion {i}: {qr_data['question']}\n"
            transcript += f"Candidate Response: {qr_data['response']}\n"

            if qr_data.get("follow_ups"):
                for j, (follow_up, follow_up_response) in enumerate(
                    qr_data["follow_ups"], 1
                ):
                    transcript += f"  Follow-up {j}: {follow_up}\n"
                    transcript += f"  Follow-up Response {j}: {follow_up_response}\n"

            # Use final_grade if available, otherwise fall back to grades list
            grade = qr_data.get(
                "final_grade", grades[i - 1] if i <= len(grades) else "N/A"
            )
            transcript += f"Grade: {grade}/10\n"

    transcript += f"\nAverage Grade: {average_grade}/10\n\n"
    transcript += "Overall Comment:\n"
    transcript += f"{candidate_comment}\n"

    transcript_path = save_interview_data(candidate_dir, "transcript", transcript)

    return {
        "candidate_dir": candidate_dir,
        "metadata_path": metadata_path,
        "transcript_path": transcript_path,
    }
