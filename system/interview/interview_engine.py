# system/interview_engine.py

import logging
from typing import List, Tuple, Optional, Dict, Any
from datetime import datetime
import os
from dotenv import load_dotenv

from utils import (
    validate_llm_response,
    quiet_chromadb,
    suppress_specific_warnings
)
from system.llm_providers.llm_provider import BaseLLMProvider
from system.database.chromaDB import (
    setup_chromadb,
    find_relevant_questions,
    add_standard_questions,
    store_candidate_response,
    find_similar_responses,
    find_similar_candidates
)

# Load environment variables
load_dotenv()

# LLM API configuration from environment
LLM_MAX_TOKENS_QUESTIONS = int(os.getenv("LLM_MAX_TOKENS_QUESTIONS", os.getenv("OPENAI_MAX_TOKENS_QUESTIONS", "500")))
LLM_MAX_TOKENS_FOLLOWUP = int(os.getenv("LLM_MAX_TOKENS_FOLLOWUP", os.getenv("OPENAI_MAX_TOKENS_FOLLOWUP", "100")))
LLM_MAX_TOKENS_GRADE = int(os.getenv("LLM_MAX_TOKENS_GRADE", os.getenv("OPENAI_MAX_TOKENS_GRADE", "10")))
LLM_MAX_TOKENS_COMMENT = int(os.getenv("LLM_MAX_TOKENS_COMMENT", os.getenv("OPENAI_MAX_TOKENS_COMMENT", "100")))

class InterviewEngine:
    """Handles interview question generation, response evaluation, and grading."""
    
    def __init__(self, llm_client: BaseLLMProvider, config, logger: Optional[logging.Logger] = None):
        """
        Initialize InterviewEngine with dependencies.
        
        Args:
            llm_client: LLM provider client instance
            config: Application configuration
            logger: Logger instance for logging operations
        """
        self.llm = llm_client
        self.config = config
        self.logger = logger or logging.getLogger(__name__)
        
        # Initialize ChromaDB collections
        self.client = None
        self.questions_collection = None
        self.responses_collection = None
        self._setup_chromadb()
    
    def _setup_chromadb(self):
        """Initialize ChromaDB collections for questions and responses."""
        try:
            with quiet_chromadb():
                self.client, self.questions_collection, self.responses_collection = setup_chromadb()
            self.logger.info("ChromaDB collections initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize ChromaDB: {e}")
            # Continue without database - graceful degradation
            self.client = None
            self.questions_collection = None
            self.responses_collection = None
    
    def generate_interview_questions(self, jd: str, resume: str) -> List[str]:
        """
        Generate interview questions based on job description and resume.
        
        Args:
            jd: Job description content
            resume: Resume content
            
        Returns:
            List of interview questions
        """
        self.logger.debug("Generating interview questions")
        
        # Validate inputs
        if not jd or not resume:
            self.logger.error("Job description or resume is empty")
            return []
        
        # Generate questions
        questions = self._generate_questions(jd, resume)
        
        if not questions:
            self.logger.warning("No valid questions generated")
        
        return questions

    def _generate_questions(self, jd: str, resume: str) -> List[str]:
        """
        Generate interview questions based on job description and resume.
        
        Args:
            jd: Job description content
            resume: Resume content
            
        Returns:
            List of interview questions
        """
        self.logger.debug("Generating interview questions")
        questions = []
        
        # First check database for relevant questions
        if self.questions_collection:
            try:
                with suppress_specific_warnings():
                    standard_questions = find_relevant_questions(
                        self.questions_collection, 
                        jd, 
                        resume, 
                        n=self.config.num_questions
                    )
                self.logger.debug(f"Found {len(standard_questions)} questions from database")
                
                # Validate questions
                for q in standard_questions:
                    if self._is_valid_question(q):
                        questions.append(q)
                
                self.logger.debug(f"Validated {len(questions)} questions from database")
            except Exception as e:
                self.logger.warning(f"Error retrieving questions from database: {e}")
        
        # Generate additional questions if needed
        remaining_questions = self.config.num_questions - len(questions)
        if remaining_questions > 0:
            additional_questions = self._generate_questions_via_llm(
                jd, resume, remaining_questions
            )
            questions.extend(additional_questions[:remaining_questions])
        
        return questions[:self.config.num_questions]
    
    def _is_valid_question(self, question: str) -> bool:
        """
        Check if a string is a valid interview question.
        
        Args:
            question: Question text to validate
            
        Returns:
            True if valid question, False otherwise
        """
        # Check if it's a proper question
        if not question or len(question) < 10:
            return False
        
        # Check if too long (might be full JD)
        if len(question) > 1000:
            return False
        
        # Check if contains question indicators
        question_indicators = [
            '?',  # Question mark
            'what', 'how', 'why', 'when', 'where', 'who',
            'tell', 'explain', 'describe', 'discuss', 'elaborate',
            'can you', 'could you', 'would you', 'will you'
        ]
        
        question_lower = question.lower().strip()
        return any(
            indicator in question_lower or question_lower.startswith(indicator)
            for indicator in question_indicators
        )
    
    def _generate_questions_via_llm(self, jd: str, resume: str, num_questions: int) -> List[str]:
        
        # Add question style to prompt
        style_instruction = ""
        if self.config.question_style == "behavioral_only":
            style_instruction = "Generate ONLY behavioral questions using the STAR method (Situation, Task, Action, Result). Start questions with phrases like 'Tell me about a time when...', 'Describe a situation where...', etc."
        elif self.config.question_style == "technical_only":
            style_instruction = "Generate ONLY technical questions about programming concepts, tools, and problem-solving."
        else:  # mixed
            style_instruction = f"Generate a mix of technical and behavioral questions. Aim for {num_questions//2} technical and {num_questions//2} behavioral questions."
        
        prompt = f"""
        You are an AI interviewer named AIPPro. Your task is to generate exactly {num_questions} relevant interview questions for a candidate based on the following job description and candidate resume. 
        
        {style_instruction}
        
        Ensure the questions are specific, tailored to the job role and the candidate's experience, and encourage detailed responses. Return only the questions as a numbered list.

        **Job Description**:
        {jd}

        **Candidate Resume**:
        {resume}
        """
        
        try:
            response = self.llm.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                max_tokens=LLM_MAX_TOKENS_QUESTIONS
            )
            self.logger.debug(f"{self.config.llm_provider} response received for questions")
            
            response_text = response.content
            
            # Validate response
            is_valid, error_msg = validate_llm_response(response_text, "questions")
            if not is_valid:
                self.logger.warning(f"Invalid questions from LLM: {error_msg}")
                return []
            
            # Parse questions
            questions = []
            for line in response_text.split("\n"):
                line = line.strip()
                # Remove numbering if present
                line = self._remove_numbering(line)
                if line and self._is_valid_question(line):
                    questions.append(line)
            
            return questions
            
        except Exception as e:
            self.logger.error(f"Error generating questions via LLM: {e}", exc_info=True)
            return []
    
    def _remove_numbering(self, text: str) -> str:
        """Remove numbering from beginning of text (e.g., '1.', '1)', 'Q1:')."""
        import re
        # Remove patterns like "1.", "1)", "Q1:", etc.
        patterns = [
            r'^\d+\.\s*',  # 1. 
            r'^\d+\)\s*',  # 1)
            r'^Q\d+:\s*',  # Q1:
            r'^Question\s*\d+:\s*',  # Question 1:
        ]
        
        for pattern in patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        return text.strip()
    
    def generate_follow_up(self, question: str, response: str, jd: str, resume: str) -> str:
        """
        Generate a follow-up question based on candidate's response.
        
        Args:
            question: Original question
            response: Candidate's response
            jd: Job description
            resume: Resume content
            
        Returns:
            Follow-up question
        """
        prompt = f"""
        You are AIPPro, an AI interviewer. You asked the candidate: "{question}"
        The candidate responded: "{response}"
        Based on the job description and resume below, provide a concise follow-up question to clarify or deepen the candidate's response. Ensure the question is specific, relevant, and encourages a detailed answer. Return only the follow-up question.

        **Job Description**:
        {jd}

        **Candidate Resume**:
        {resume}
        """
        
        try:
            self.logger.debug("Generating follow-up question")
            response = self.llm.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                max_tokens=LLM_MAX_TOKENS_FOLLOWUP
            )
            
            follow_up = response.content
            self.logger.debug(f"Generated follow-up: {follow_up[:50]}...")
            return follow_up
            
        except Exception as e:
            self.logger.error(f"Error generating follow-up: {e}")
            # Fallback follow-up question
            return "Could you please provide more specific details about your approach?"
    
    def grade_response(self, question: str, candidate_response: str, 
                  all_responses: str, jd: str, resume: str) -> int:
        
        # Check if it's a behavioral question
        behavioral_indicators = ["tell me about a time", "describe a situation", 
                            "give me an example", "have you ever"]
        is_behavioral = any(indicator in question.lower() for indicator in behavioral_indicators)
        
        grading_criteria = ""
        if is_behavioral:
            grading_criteria = """
            For this behavioral question, evaluate if the response includes:
            - Situation: Clear context and background
            - Task: What needed to be done
            - Action: Specific steps taken
            - Result: Outcome and learnings
            """
        
        prompt = f"""
        You are AIPPro, an AI interviewer. You asked the candidate: "{question}"
        The candidate's initial response: "{candidate_response}"
        All responses including follow-ups: "{all_responses}"
        
        {grading_criteria}
        
        Based on the job description and resume below, evaluate all responses for relevance, clarity, and alignment with the job requirements. Assign a numerical grade from 0 to 10.
        Return only the numerical grade (e.g., 8).

        **Job Description**:
        {jd}

        **Candidate Resume**:
        {resume}
        """
        
        try:
            self.logger.debug("Grading candidate response")
            response = self.llm.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                max_tokens=LLM_MAX_TOKENS_GRADE
            )
            
            grade_text = response.content
            
            # Validate grade
            is_valid, error_msg = validate_llm_response(grade_text, "grade")
            if is_valid:
                grade_float = float(grade_text.strip())
                grade = round(grade_float)  # Round to nearest integer
                self.logger.info(f"Response graded: {grade_float}/10 (rounded to {grade})")
                return grade
            else:
                self.logger.warning(f"Invalid grade format: {error_msg}, using default")
                return self.config.default_grade
                
        except Exception as e:
            self.logger.error(f"Error grading response: {e}")
            return self.config.default_grade
    
    def calculate_average_grade(self, grades: List[int]) -> float:
        """
        Calculate average grade from list of grades.
        
        Args:
            grades: List of integer grades
            
        Returns:
            Average grade rounded to 2 decimal places
        """
        if not grades:
            return 0.0
        
        average = sum(grades) / len(grades)
        return round(average, 2)
    
    def generate_overall_comment(self, question_response_pairs: List[Dict[str, Any]], 
                           grades: List[int], jd: str, resume: str) -> str:
        """
        Generate overall performance comment for candidate.
        
        Args:
            question_response_pairs: List of dictionaries with question, response, and follow_ups
            grades: List of grades for each question
            jd: Job description
            resume: Resume content
            
        Returns:
            Overall performance comment
        """
        self.logger.debug("Generating overall performance comment")
        
        # Build summary
        summary = ""
        for i, qr_pair in enumerate(question_response_pairs, 1):
            summary += f"Question {i}: {qr_pair['question']}\n"
            summary += f"Response: {qr_pair['response']}\n"
            
            # Include all follow-ups
            if qr_pair['follow_ups']:
                for j, (follow_up, follow_up_response) in enumerate(qr_pair['follow_ups'], 1):
                    summary += f"Follow-up {j}: {follow_up}\n"
                    summary += f"Follow-up Response {j}: {follow_up_response}\n"
            
            summary += f"Grade: {grades[i-1]}/10\n\n"
        
        prompt = f"""
        You are AIPPro, an AI interviewer. Based on the following interview summary, provide a concise comment (2-3 sentences) on the candidate's overall performance. Highlight strengths and areas for improvement, keeping the tone professional and constructive.

        **Interview Summary**:
        {summary}

        **Job Description**:
        {jd}

        **Candidate Resume**:
        {resume}
        """
        
        try:
            response = self.llm.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                max_tokens=LLM_MAX_TOKENS_COMMENT
            )
            
            comment = response.content
            self.logger.info("Generated overall performance comment")
            return comment
            
        except Exception as e:
            self.logger.error(f"Error generating comment: {e}")
            # Fallback comment
            avg_grade = self.calculate_average_grade(grades)
            if avg_grade >= 8:
                return "The candidate demonstrated strong technical knowledge and communication skills. Consider for next round."
            elif avg_grade >= 6:
                return "The candidate showed moderate understanding of the requirements. Some areas need improvement."
            else:
                return "The candidate needs significant improvement in technical skills and domain knowledge."
    
    def store_questions_in_db(self, job_title: str, questions: List[str]) -> bool:
        """
        Store interview questions in database for future use.
        
        Args:
            job_title: Job title for categorization
            questions: List of questions to store
            
        Returns:
            True if successful, False otherwise
        """
        if not self.questions_collection or not questions:
            return False
        
        try:
            success = add_standard_questions(
                self.questions_collection,
                job_title,
                questions
            )
            if success:
                self.logger.info(f"Stored {len(questions)} questions in database")
            return success
        except Exception as e:
            self.logger.error(f"Failed to store questions: {e}")
            return False
    
    def store_candidate_response_in_db(self, question: str, response: str, 
                                     grade: int, candidate_id: str) -> bool:
        """
        Store candidate response in database.
        
        Args:
            question: Question asked
            response: Candidate's response
            grade: Grade assigned
            candidate_id: Unique candidate identifier
            
        Returns:
            True if successful, False otherwise
        """
        if not self.responses_collection:
            return False
        
        try:
            success = store_candidate_response(
                self.responses_collection,
                question,
                response,
                grade,
                candidate_id
            )
            if success:
                self.logger.debug(f"Stored response with grade {grade}")
            return success
        except Exception as e:
            self.logger.error(f"Failed to store response: {e}")
            return False
    
    def find_similar_high_quality_responses(self, response: str, min_grade: int = 8, 
                                          n: int = 3) -> Tuple[List[str], List[Dict]]:
        """
        Find similar high-quality responses from database.
        
        Args:
            response: Response to compare
            min_grade: Minimum grade threshold
            n: Number of similar responses to find
            
        Returns:
            Tuple of (responses, metadata)
        """
        if not self.responses_collection:
            return [], []
        
        try:
            responses, metadata = find_similar_responses(
                self.responses_collection,
                response,
                min_grade=min_grade,
                n=n
            )
            
            if responses:
                self.logger.info(f"Found {len(responses)} similar high-quality responses")
            
            return responses, metadata
        except Exception as e:
            self.logger.error(f"Error finding similar responses: {e}")
            return [], []
    
    def find_similar_candidates_in_db(self, combined_responses: str, n: int = 3) -> List[str]:
        """
        Find candidates with similar response patterns.
        
        Args:
            combined_responses: Combined text of all responses
            n: Number of similar candidates to find
            
        Returns:
            List of candidate IDs
        """
        if not self.responses_collection:
            return []
        
        try:
            candidates = find_similar_candidates(
                self.responses_collection,
                combined_responses,
                n=n
            )
            
            if candidates:
                self.logger.info(f"Found {len(candidates)} similar candidates")
            
            return candidates
        except Exception as e:
            self.logger.error(f"Error finding similar candidates: {e}")
            return []
    
    def store_job_description(self, job_title: str, jd_content: str) -> bool:
        """
        Store job description in database for context.
        
        Args:
            job_title: Title of the job
            jd_content: Full job description content
            
        Returns:
            True if successful, False otherwise
        """
        if not self.questions_collection:
            return False
        
        try:
            # Create unique ID for JD
            jd_id = f"jd_{job_title.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}"
            
            self.questions_collection.upsert(
                documents=[jd_content],
                ids=[jd_id],
                metadatas=[{"job_title": job_title, "type": "job_description"}]
            )
            
            self.logger.info(f"Job description stored with ID: {jd_id}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to store job description: {e}")
            return False
