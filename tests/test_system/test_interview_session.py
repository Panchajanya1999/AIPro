# tests/test_system/test_interview_session.py

"""
Tests for InterviewSession class that orchestrates the complete interview process.
"""

import pytest
from unittest.mock import MagicMock, patch, call
from datetime import datetime
import os

from system.interview_session import InterviewSession
from utils.validation import ValidationError


class TestInterviewSession:
    """Test suite for InterviewSession class"""
    
    @pytest.fixture
    def interview_session(self, mock_config, mock_openai_client, mock_whisper_model, mock_logger):
        """Create InterviewSession instance with mocked dependencies"""
        with patch('system.interview_session.FileHandler'), \
             patch('system.interview_session.InterviewEngine'), \
             patch('system.interview_session.AudioHandler'), \
             patch('system.interview_session.TTSHandler'):
            
            session = InterviewSession(mock_config, mock_openai_client, mock_whisper_model, mock_logger)
            
            # Mock the handlers
            session.file_handler = MagicMock()
            session.interview_engine = MagicMock()
            session.audio_handler = MagicMock()
            session.tts_handler = MagicMock()
            
            return session
    
    # ===== System Health Check Tests =====
    
    def test_check_system_health_all_healthy(self, interview_session):
        """Test system health check when all components are healthy"""
        # Mock healthy responses
        with patch('system.interview_session.get_chromadb_stats') as mock_stats:
            mock_stats.return_value = {
                'standard_questions_count': 100,
                'candidate_responses_count': 50
            }
            
            interview_session.audio_handler.get_audio_devices.return_value = [
                {'name': 'Microphone'}
            ]
            interview_session.audio_handler.test_audio_setup.return_value = True
            interview_session.tts_handler.get_statistics.return_value = {'mode': 'single-voice'}
            
            health = interview_session.check_system_health()
            
            assert health['database'] is True
            assert health['audio'] is True
            assert health['tts'] is True
            assert health['overall'] is True
    
    def test_check_system_health_database_error(self, interview_session):
        """Test system health when database has issues"""
        with patch('system.interview_session.get_chromadb_stats', side_effect=Exception("DB Error")):
            interview_session.audio_handler.get_audio_devices.return_value = [{'name': 'Mic'}]
            interview_session.audio_handler.test_audio_setup.return_value = True
            
            health = interview_session.check_system_health()
            
            assert health['database'] is False
            assert health['overall'] is False
    
    def test_check_system_health_no_audio_devices(self, interview_session):
        """Test system health when no audio devices found"""
        with patch('system.interview_session.get_chromadb_stats'):
            interview_session.audio_handler.get_audio_devices.return_value = []
            
            health = interview_session.check_system_health()
            
            assert health['audio'] is False
            assert health['overall'] is False
    
    # ===== Document Loading Tests =====
    
    def test_load_documents_success(self, interview_session, sample_jd, sample_resume):
        """Test successful document loading"""
        interview_session.file_handler.read_job_description.return_value = (sample_jd, "Python Developer")
        interview_session.file_handler.read_resume.return_value = (sample_resume, "John Doe")
        interview_session.interview_engine.store_job_description.return_value = True
        
        result = interview_session.load_documents("jd.txt", "resume.pdf")
        
        assert result is True
        assert interview_session.job_title == "Python Developer"
        assert interview_session.candidate_name == "John Doe"
        assert interview_session.jd == sample_jd
        assert interview_session.resume == sample_resume
    
    def test_load_documents_validation_error(self, interview_session):
        """Test document loading with validation error"""
        interview_session.file_handler.read_job_description.side_effect = ValidationError("Invalid JD")
        
        result = interview_session.load_documents("jd.txt", "resume.pdf")
        
        assert result is False
        assert interview_session.logger.error.called
    
    @patch('system.interview_session.DB_AVAILABLE', True)
    def test_load_documents_with_database(self, interview_session, sample_jd, sample_resume):
        """Test document loading with database integration"""
        with patch('system.interview_session.DatabaseIntegration') as mock_db_class:
            mock_db = MagicMock()
            mock_db.start_interview_session.return_value = "session-123"
            mock_db_class.return_value = mock_db
            
            # Re-initialize with DB
            interview_session.db_integration = mock_db
            
            interview_session.file_handler.read_job_description.return_value = (sample_jd, "Python Dev")
            interview_session.file_handler.read_resume.return_value = (sample_resume, "John Doe")
            
            result = interview_session.load_documents("jd.txt", "resume.pdf")
            
            assert result is True
            mock_db.start_interview_session.assert_called_once()
    
    # ===== Interview Preparation Tests =====
    
    def test_prepare_interview_success(self, interview_session):
        """Test successful interview preparation"""
        with patch('system.interview_session.generate_candidate_id') as mock_gen_id, \
             patch('system.interview_session.create_candidate_directory') as mock_create_dir:
            
            mock_gen_id.return_value = "abc12345"
            mock_create_dir.return_value = "/path/to/candidate/dir"
            
            interview_session.candidate_name = "John Doe"
            interview_session.jd = "Job description"
            interview_session.resume = "Resume content"
            interview_session.config.num_questions = 3
            
            interview_session.interview_engine.generate_interview_questions.return_value = [
                "Question 1?", "Question 2?", "Question 3?"
            ]
            
            result = interview_session.prepare_interview()
            
            assert result is True
            assert interview_session.candidate_id == "abc12345"
            assert interview_session.candidate_dir == "/path/to/candidate/dir"
            assert len(interview_session.questions) == 3
    
    def test_prepare_interview_no_questions(self, interview_session):
        """Test preparation failure when no questions generated"""
        with patch('system.interview_session.generate_candidate_id'), \
             patch('system.interview_session.create_candidate_directory'):
            
            interview_session.interview_engine.generate_interview_questions.return_value = []
            
            result = interview_session.prepare_interview()
            
            assert result is False
    
    # ===== Interview Conduction Tests =====
    
    def test_conduct_interview_success(self, interview_session):
        """Test successful interview conduction"""
        interview_session.questions = ["Q1?", "Q2?"]
        interview_session.config.multi_voice_enabled = False
        
        mock_resource_manager = MagicMock()
        mock_memory_manager = MagicMock()
        mock_memory_manager.check_memory.return_value = False
        
        with patch.object(interview_session, '_conduct_question_round', return_value=True):
            result = interview_session.conduct_interview(mock_resource_manager, mock_memory_manager)
            
            assert result is True
            assert interview_session.session_start_time is not None
            assert interview_session.session_end_time is not None
    
    def test_conduct_interview_with_panel_intro(self, interview_session):
        """Test interview with multi-voice panel introduction"""
        interview_session.questions = ["Q1?"]
        interview_session.config.multi_voice_enabled = True
        
        mock_resource_manager = MagicMock()
        mock_memory_manager = MagicMock()
        mock_memory_manager.check_memory.return_value = False
        
        with patch.object(interview_session, '_conduct_question_round', return_value=True), \
             patch('time.sleep'):
            
            result = interview_session.conduct_interview(mock_resource_manager, mock_memory_manager)
            
            assert result is True
            interview_session.tts_handler.panel_introduction.assert_called_once()
    
    def test_conduct_interview_keyboard_interrupt(self, interview_session):
        """Test handling of keyboard interrupt during interview"""
        interview_session.questions = ["Q1?"]
        
        mock_resource_manager = MagicMock()
        mock_memory_manager = MagicMock()
        
        with patch.object(interview_session, '_conduct_question_round', 
                         side_effect=KeyboardInterrupt):
            
            result = interview_session.conduct_interview(mock_resource_manager, mock_memory_manager)
            
            assert result is False
            assert interview_session.logger.info.called
    
    # ===== Question Round Tests =====
    
    def test_conduct_question_round_success(self, interview_session):
        """Test successful question round"""
        mock_resource_manager = MagicMock()
        mock_memory_manager = MagicMock()
        
        # Mock audio recording and transcription
        interview_session.audio_handler.record_audio.return_value = "audio.wav"
        interview_session.audio_handler.transcribe_audio.side_effect = [
            "Main response", "Follow-up response"
        ]
        
        # Mock follow-up and grading
        interview_session.interview_engine.generate_follow_up.return_value = "Follow-up?"
        interview_session.interview_engine.grade_response.return_value = 8
        
        with patch('system.interview_session.save_interview_data'), \
             patch.object(interview_session, '_find_similar_responses', return_value=[]), \
             patch.object(interview_session, '_store_responses_in_db'):
            
            result = interview_session._conduct_question_round(
                1, "Test question?", mock_resource_manager, mock_memory_manager
            )
            
            assert result is True
            assert len(interview_session.grades) == 1
            assert interview_session.grades[0] == 8
            assert len(interview_session.response_times) == 1
    
    def test_conduct_question_round_with_similar_responses(self, interview_session):
        """Test question round with similar response finding"""
        mock_resource_manager = MagicMock()
        mock_memory_manager = MagicMock()
        
        interview_session.audio_handler.record_audio.return_value = "audio.wav"
        interview_session.audio_handler.transcribe_audio.return_value = "Response"
        interview_session.interview_engine.generate_follow_up.return_value = "Follow-up?"
        interview_session.interview_engine.grade_response.return_value = 7
        
        # Mock finding similar responses
        with patch.object(interview_session, '_find_similar_responses') as mock_find:
            mock_find.return_value = ["Similar response 1", "Similar response 2"]
            
            with patch('system.interview_session.save_interview_data'), \
                 patch.object(interview_session, '_store_responses_in_db'):
                
                result = interview_session._conduct_question_round(
                    1, "Question?", mock_resource_manager, mock_memory_manager
                )
                
                assert result is True
                mock_find.assert_called_once()
    
    # ===== Interview Finalization Tests =====
    
    def test_finalize_interview_success(self, interview_session):
        """Test successful interview finalization"""
        interview_session.candidate_id = "abc123"
        interview_session.candidate_name = "John Doe"
        interview_session.job_title = "Python Developer"
        interview_session.question_response_pairs = [
            ("Q1?", "R1", "F1?", "FR1"),
            ("Q2?", "R2", "F2?", "FR2"),
        ]
        interview_session.grades = [8, 7]
        interview_session.response_times = [45.5, 60.2]
        interview_session.session_start_time = datetime.now()
        interview_session.session_end_time = datetime.now()
        
        # Mock methods
        interview_session.interview_engine.calculate_average_grade.return_value = 7.5
        interview_session.interview_engine.generate_overall_comment.return_value = "Good performance"
        interview_session.interview_engine.store_questions_in_db.return_value = True
        
        with patch('system.interview_session.save_interview_session') as mock_save, \
             patch.object(interview_session, '_find_similar_candidates', return_value=["cand1", "cand2"]):
            
            mock_save.return_value = {
                "candidate_dir": "/path/to/dir",
                "metadata_path": "/path/to/metadata.json",
                "transcript_path": "/path/to/transcript.txt"
            }
            
            result = interview_session.finalize_interview()
            
            assert result['success'] is True
            assert result['average_grade'] == 7.5
            assert result['average_response_time'] == 52.85  # (45.5 + 60.2) / 2
            assert len(result['similar_candidates']) == 2
    
    def test_finalize_interview_error(self, interview_session):
        """Test error handling during finalization"""
        interview_session.grades = []
        
        with patch('system.interview_session.save_interview_session', 
                  side_effect=Exception("Save error")):
            
            result = interview_session.finalize_interview()
            
            assert result['success'] is False
            assert 'error' in result
    
    # ===== Database Integration Tests =====
    
    @patch('system.interview_session.DB_AVAILABLE', True)
    def test_finalize_with_database(self, interview_session):
        """Test finalization with database integration"""
        interview_session.db_integration = MagicMock()
        interview_session.grades = [8]
        interview_session.question_response_pairs = [("Q?", "R", "F?", "FR")]
        
        interview_session.interview_engine.calculate_average_grade.return_value = 8.0
        interview_session.interview_engine.generate_overall_comment.return_value = "Good"
        
        with patch('system.interview_session.save_interview_session'):
            interview_session.finalize_interview()
            
            interview_session.db_integration.save_session_result.assert_called_once()
            interview_session.db_integration.add_questions_to_bank.assert_called_once()
    
    # ===== Helper Method Tests =====
    
    def test_find_similar_responses(self, interview_session):
        """Test finding similar responses"""
        interview_session.interview_engine.find_similar_high_quality_responses.return_value = (
            ["Response 1", "Response 2"], [{"grade": 9}, {"grade": 8}]
        )
        
        responses = interview_session._find_similar_responses("Test response")
        
        assert len(responses) == 2
        assert "Response 1" in responses
    
    def test_find_similar_candidates(self, interview_session):
        """Test finding similar candidates"""
        interview_session.question_response_pairs = [
            ("Q1?", "R1", "F1?", "FR1"),
            ("Q2?", "R2", "F2?", "FR2"),
        ]
        
        interview_session.interview_engine.find_similar_candidates_in_db.return_value = [
            "candidate_456", "candidate_789"
        ]
        
        candidates = interview_session._find_similar_candidates()
        
        assert len(candidates) == 2
        assert "candidate_456" in candidates
    
    def test_store_responses_in_db(self, interview_session):
        """Test storing responses in database"""
        interview_session.candidate_id = "abc123"
        
        interview_session._store_responses_in_db(
            "Question?", "Response", "Follow-up?", "Follow-up response", 8
        )
        
        # Should call store twice (main response and follow-up)
        assert interview_session.interview_engine.store_candidate_response_in_db.call_count == 2
    
    # ===== Session Summary Tests =====
    
    def test_get_session_summary(self, interview_session):
        """Test getting session summary"""
        interview_session.candidate_id = "abc123"
        interview_session.candidate_name = "John Doe"
        interview_session.job_title = "Python Developer"
        interview_session.questions = ["Q1?", "Q2?", "Q3?"]
        interview_session.question_response_pairs = [("Q1?", "R1", "F1?", "FR1")]
        interview_session.grades = [8]
        interview_session.session_start_time = datetime.now()
        
        interview_session.interview_engine.calculate_average_grade.return_value = 8.0
        interview_session.tts_handler.get_statistics.return_value = {"mode": "single-voice"}
        
        summary = interview_session.get_session_summary()
        
        assert summary['candidate_id'] == "abc123"
        assert summary['questions_asked'] == 1
        assert summary['total_questions'] == 3
        assert summary['current_average_grade'] == 8.0
        assert summary['session_active'] is True
    
    # ===== Cleanup Tests =====
    
    def test_cleanup(self, interview_session):
        """Test session cleanup"""
        interview_session.db_integration = MagicMock()
        
        interview_session.cleanup()
        
        interview_session.audio_handler.cleanup.assert_called_once()
        interview_session.tts_handler.cleanup.assert_called_once()
        interview_session.db_integration.end_session.assert_called_with("completed")
    
    def test_cleanup_no_database(self, interview_session):
        """Test cleanup without database"""
        interview_session.db_integration = None
        
        interview_session.cleanup()  # Should not crash
        
        interview_session.audio_handler.cleanup.assert_called_once()
        interview_session.tts_handler.cleanup.assert_called_once()
