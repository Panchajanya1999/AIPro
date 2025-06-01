# tests/test_system/test_interview_engine.py

"""
Tests for InterviewEngine class that handles question generation, grading, and database operations.
"""

import pytest
from unittest.mock import MagicMock, patch, call
from typing import List

from system.interview_engine import InterviewEngine


class TestInterviewEngine:
    """Test suite for InterviewEngine class"""
    
    @pytest.fixture
    def interview_engine(self, mock_openai_client, mock_config, mock_logger):
        """Create InterviewEngine instance with mocked dependencies"""
        with patch('system.interview_engine.setup_chromadb') as mock_setup:
            # Mock ChromaDB collections
            mock_client = MagicMock()
            mock_questions_collection = MagicMock()
            mock_responses_collection = MagicMock()
            
            mock_setup.return_value = (mock_client, mock_questions_collection, mock_responses_collection)
            
            engine = InterviewEngine(mock_openai_client, mock_config, mock_logger)
            return engine
    
    # ===== Question Generation Tests =====
    
    def test_generate_interview_questions_success(self, interview_engine, sample_jd, sample_resume):
        """Test successful generation of interview questions"""
        # Mock database returning some questions
        interview_engine.questions_collection.query.return_value = {
            "documents": [["What is Python?", "Explain OOP concepts"]],
            "metadatas": [[{}, {}]]
        }
        
        # Mock LLM generating additional questions
        mock_response = MagicMock()
        mock_response.choices[0].message.content = "3. How do you handle errors in Python?"
        interview_engine.openai.chat.completions.create.return_value = mock_response
        
        questions = interview_engine.generate_interview_questions(sample_jd, sample_resume)
        
        assert len(questions) == 3
        assert "What is Python?" in questions
        assert "handle errors" in questions[2]
    
    def test_generate_interview_questions_empty_inputs(self, interview_engine):
        """Test handling of empty job description or resume"""
        assert interview_engine.generate_interview_questions("", "resume") == []
        assert interview_engine.generate_interview_questions("jd", "") == []
    
    def test_generate_questions_via_llm(self, interview_engine, sample_jd, sample_resume):
        """Test direct LLM question generation"""
        mock_response = MagicMock()
        mock_response.choices[0].message.content = """
        1. What is your experience with Python?
        2. How do you approach debugging?
        3. Explain list comprehensions.
        """
        interview_engine.openai.chat.completions.create.return_value = mock_response
        
        questions = interview_engine._generate_questions_via_llm(sample_jd, sample_resume, 3)
        
        assert len(questions) == 3
        assert all("?" in q for q in questions)
        interview_engine.openai.chat.completions.create.assert_called_once()
    
    def test_generate_questions_via_llm_error_handling(self, interview_engine):
        """Test error handling in LLM question generation"""
        interview_engine.openai.chat.completions.create.side_effect = Exception("API Error")
        
        questions = interview_engine._generate_questions_via_llm("jd", "resume", 3)
        
        assert questions == []
        assert interview_engine.logger.error.called
    
    # ===== Question Validation Tests =====
    
    def test_is_valid_question(self, interview_engine):
        """Test question validation logic"""
        valid_questions = [
            "What is your experience with Python?",
            "How do you handle exceptions?",
            "Can you explain the GIL in Python?",
            "Tell me about a challenging project.",
            "Why are you interested in this role?",
            "Describe your approach to testing.",
        ]
        
        invalid_questions = [
            "",  # Empty
            "Too short",  # Less than 10 chars
            "x" * 1001,  # Too long
            "This is just a statement without any question",
            "   ",  # Just whitespace
        ]
        
        for q in valid_questions:
            assert interview_engine._is_valid_question(q) is True, f"Expected '{q}' to be valid"
        
        for q in invalid_questions:
            assert interview_engine._is_valid_question(q) is False, f"Expected '{q}' to be invalid"
    
    def test_remove_numbering(self, interview_engine):
        """Test removal of question numbering"""
        test_cases = [
            ("1. What is Python?", "What is Python?"),
            ("2) How do you debug?", "How do you debug?"),
            ("Q1: Explain OOP", "Explain OOP"),
            ("Question 3: What are decorators?", "What are decorators?"),
            ("No numbering here", "No numbering here"),
        ]
        
        for input_text, expected in test_cases:
            assert interview_engine._remove_numbering(input_text) == expected
    
    # ===== Follow-up Question Tests =====
    
    def test_generate_follow_up_success(self, interview_engine, sample_jd, sample_resume):
        """Test successful follow-up question generation"""
        mock_response = MagicMock()
        mock_response.choices[0].message.content = "Can you provide a specific example?"
        interview_engine.openai.chat.completions.create.return_value = mock_response
        
        follow_up = interview_engine.generate_follow_up(
            "What is Python?",
            "Python is a programming language",
            sample_jd,
            sample_resume
        )
        
        assert "specific example" in follow_up
        assert len(follow_up) > 10
    
    def test_generate_follow_up_error(self, interview_engine):
        """Test fallback when follow-up generation fails"""
        interview_engine.openai.chat.completions.create.side_effect = Exception("API Error")
        
        follow_up = interview_engine.generate_follow_up("Q", "R", "JD", "Resume")
        
        assert follow_up == "Could you please provide more specific details about your approach?"
    
    # ===== Grading Tests =====
    
    def test_grade_response_success(self, interview_engine, sample_jd, sample_resume):
        """Test successful response grading"""
        mock_response = MagicMock()
        mock_response.choices[0].message.content = "8"
        interview_engine.openai.chat.completions.create.return_value = mock_response
        
        grade = interview_engine.grade_response(
            "What is Python?",
            "Python is a high-level, interpreted programming language...",
            "Can you give examples?",
            "Sure, it's used in web development, data science...",
            sample_jd,
            sample_resume
        )
        
        assert grade == 8
        assert isinstance(grade, int)
    
    def test_grade_response_invalid_format(self, interview_engine):
        """Test handling of invalid grade format from LLM"""
        mock_response = MagicMock()
        mock_response.choices[0].message.content = "Eight out of ten"  # Invalid format
        interview_engine.openai.chat.completions.create.return_value = mock_response
        
        grade = interview_engine.grade_response("Q", "R", "F", "FR", "JD", "Resume")
        
        assert grade == interview_engine.config.default_grade  # Should use default
    
    def test_grade_response_out_of_range(self, interview_engine):
        """Test handling of out-of-range grades"""
        test_cases = ["-1", "11", "100", "0.5"]
        
        for invalid_grade in test_cases:
            mock_response = MagicMock()
            mock_response.choices[0].message.content = invalid_grade
            interview_engine.openai.chat.completions.create.return_value = mock_response
            
            grade = interview_engine.grade_response("Q", "R", "F", "FR", "JD", "Resume")
            assert grade == interview_engine.config.default_grade
    
    def test_calculate_average_grade(self, interview_engine):
        """Test average grade calculation"""
        test_cases = [
            ([8, 7, 9], 8.0),
            ([10], 10.0),
            ([5, 5, 5, 5], 5.0),
            ([0, 10], 5.0),
            ([], 0.0),  # Empty list
        ]
        
        for grades, expected_avg in test_cases:
            assert interview_engine.calculate_average_grade(grades) == expected_avg
    
    # ===== Overall Comment Tests =====
    
    def test_generate_overall_comment_success(self, interview_engine, sample_jd, sample_resume):
        """Test successful overall comment generation"""
        question_response_pairs = [
            ("What is Python?", "It's a programming language", "Examples?", "Web, data science", ),
            ("OOP concepts?", "Classes, objects, inheritance", "Explain more?", "Encapsulation too"),
        ]
        grades = [8, 7]
        
        mock_response = MagicMock()
        mock_response.choices[0].message.content = "Strong technical knowledge with good communication."
        interview_engine.openai.chat.completions.create.return_value = mock_response
        
        comment = interview_engine.generate_overall_comment(
            question_response_pairs, grades, sample_jd, sample_resume
        )
        
        assert "technical knowledge" in comment
        assert len(comment) > 20
    
    def test_generate_overall_comment_fallback(self, interview_engine):
        """Test fallback comments when API fails"""
        interview_engine.openai.chat.completions.create.side_effect = Exception("API Error")
        
        # Test different grade ranges
        test_cases = [
            ([9, 8, 9], "strong technical knowledge"),  # High grades
            ([6, 7, 6], "moderate understanding"),      # Medium grades  
            ([3, 4, 3], "significant improvement"),     # Low grades
        ]
        
        for grades, expected_phrase in test_cases:
            comment = interview_engine.generate_overall_comment([], grades, "JD", "Resume")
            assert expected_phrase in comment.lower()
    
    # ===== Database Operation Tests =====
    
    def test_store_questions_in_db_success(self, interview_engine):
        """Test successful storage of questions in database"""
        interview_engine.questions_collection.add.return_value = None
        
        result = interview_engine.store_questions_in_db(
            "Python Developer",
            ["Question 1?", "Question 2?"]
        )
        
        assert result is True
        interview_engine.questions_collection.add.assert_called_once()
    
    def test_store_questions_in_db_no_collection(self, interview_engine):
        """Test handling when database collection is not available"""
        interview_engine.questions_collection = None
        
        result = interview_engine.store_questions_in_db("Job", ["Q1", "Q2"])
        
        assert result is False
    
    def test_store_candidate_response_in_db_success(self, interview_engine):
        """Test successful storage of candidate response"""
        interview_engine.responses_collection.add.return_value = None
        
        result = interview_engine.store_candidate_response_in_db(
            "What is Python?",
            "It's a programming language",
            8,
            "candidate123"
        )
        
        assert result is True
        interview_engine.responses_collection.add.assert_called_once()
    
    def test_find_similar_high_quality_responses(self, interview_engine):
        """Test finding similar high-quality responses"""
        interview_engine.responses_collection.query.return_value = {
            "documents": [["Similar response 1", "Similar response 2"]],
            "metadatas": [[{"grade": 9}, {"grade": 8}]]
        }
        
        responses, metadata = interview_engine.find_similar_high_quality_responses(
            "Test response", min_grade=8, n=2
        )
        
        assert len(responses) == 2
        assert len(metadata) == 2
        assert metadata[0]["grade"] >= 8
    
    def test_find_similar_candidates_in_db(self, interview_engine):
        """Test finding similar candidates"""
        interview_engine.responses_collection.query.return_value = {
            "documents": [[]],
            "metadatas": [[
                {"candidate_id": "cand1"},
                {"candidate_id": "cand2"},
                {"candidate_id": "cand1"},  # Duplicate
            ]]
        }
        
        candidates = interview_engine.find_similar_candidates_in_db("Combined responses", n=3)
        
        assert len(candidates) == 2  # Duplicates removed
        assert "cand1" in candidates
        assert "cand2" in candidates
    
    def test_store_job_description(self, interview_engine):
        """Test storing job description in database"""
        interview_engine.questions_collection.upsert.return_value = None
        
        result = interview_engine.store_job_description("Python Developer", "JD content here")
        
        assert result is True
        interview_engine.questions_collection.upsert.assert_called_once()
        
        # Check the call arguments
        call_args = interview_engine.questions_collection.upsert.call_args
        assert "Python Developer" in call_args.kwargs["metadatas"][0]["job_title"]
