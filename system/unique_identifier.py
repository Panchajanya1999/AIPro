import os
import uuid
import json
from datetime import datetime

def generate_candidate_id():
    """Generate a unique identifier for each candidate."""
    return str(uuid.uuid4())[:8]  # Using first 8 characters of UUID for readability

def create_candidate_directory(candidate_id, candidate_name):
    """Create a directory structure for storing candidate-specific files."""
    # Create base output directory if it doesn't exist
    if not os.path.exists("out"):
        os.makedirs("out")
    
    # Create candidate-specific directory with ID and name
    candidate_dir = os.path.join("out", f"{candidate_id}_{candidate_name.replace(' ', '_')}")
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
    
    if data_type == 'transcript':
        # Save as text file
        file_path = os.path.join(candidate_dir, f"{timestamp}_transcript.txt")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(data)
    
    elif data_type == 'metadata':
        # Save as JSON
        file_path = os.path.join(candidate_dir, f"{timestamp}_metadata.json")
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    
    elif data_type == 'audio':
        # Save audio file (assuming data is a file path)
        file_extension = os.path.splitext(data)[1]
        file_path = os.path.join(candidate_dir, f"{timestamp}_recording{file_extension}")
        # If data is a path to an existing audio file, copy it
        if os.path.exists(data):
            import shutil
            shutil.copy2(data, file_path)
    
    return file_path

def save_interview_session(candidate_id, candidate_name, job_title, question_response_pairs, grades, average_grade, candidate_comment, extra_metadata=None, visual_summary=None, enable_visual_analysis=False, visual_observations=None):

    """Save a complete interview session."""
    # Create candidate directory
    candidate_dir = create_candidate_directory(candidate_id, candidate_name)
    
    # Prepare session metadata
    session_metadata = {
        # Existing fields
        "candidate_id": candidate_id,
        "candidate_name": candidate_name,
        "job_title": job_title,
        "interview_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "average_grade": average_grade,
        
        # New visual analysis fields (if available)
        "visual_analysis_enabled": enable_visual_analysis,
        "visual_summary": visual_summary,
        "questions": []
    }

    # Add any extra metadata if provided
    if extra_metadata:
        session_metadata.update(extra_metadata)
    
    # Add each question and response to metadata
    for i, (question, response, follow_up, follow_up_response) in enumerate(question_response_pairs, 1):
        question_data = {
            "question_number": i,
            "question": question,
            "response": response,
            "follow_up_question": follow_up,
            "follow_up_response": follow_up_response,
            "grade": grades[i-1],
        }
        
        # Add visual data if available
        if enable_visual_analysis and visual_observations and i <= len(visual_observations):
            question_data["visual_observation"] = visual_observations[i-1]
        
        session_metadata["questions"].append(question_data)
    
    # Add final comment
    session_metadata["overall_comment"] = candidate_comment
    
    # Save metadata
    metadata_path = save_interview_data(candidate_dir, 'metadata', session_metadata)
    
    # Create and save transcript
    transcript = f"AIPPro Interview Transcript\n"
    transcript += f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    transcript += f"Candidate ID: {candidate_id}\n"
    transcript += f"Candidate: {candidate_name}\n"
    transcript += f"Position: {job_title}\n\n"
    transcript += "Questions and Responses:\n"
    
    for i, (question, response, follow_up, follow_up_response) in enumerate(question_response_pairs, 1):
        transcript += f"Question {i}: {question}\n"
        transcript += f"Candidate Response: {response}\n"
        transcript += f"Follow-up Question: {follow_up}\n"
        transcript += f"Follow-up Response: {follow_up_response}\n"
        transcript += f"Grade: {grades[i-1]}/10\n\n"
    
    transcript += f"Average Grade: {average_grade}/10\n\n"
    transcript += "Overall Comment:\n"
    transcript += f"{candidate_comment}\n"
    
    transcript_path = save_interview_data(candidate_dir, 'transcript', transcript)
    
    return {
        "candidate_dir": candidate_dir,
        "metadata_path": metadata_path,
        "transcript_path": transcript_path
    }
    