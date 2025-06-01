# tests/test_system/test_tts_handler.py

"""
Tests for TTSHandler class that manages text-to-speech operations.
"""

import pytest
from unittest.mock import MagicMock, patch, call
import time

from system.tts_handler import TTSHandler, InterviewMode


class TestTTSHandler:
    """Test suite for TTSHandler class"""
    
    @pytest.fixture
    def tts_handler(self, mock_config, mock_logger):
        """Create TTSHandler instance with mocked dependencies"""
        with patch('voice.edgeTTS.EdgeTTSVoice') as mock_single, \
             patch('voice.multiedgeTTS.MultiVoiceEdgeTTS') as mock_multi:
            
            mock_single_instance = MagicMock()
            mock_multi_instance = MagicMock()
            
            mock_single.return_value = mock_single_instance
            mock_multi.return_value = mock_multi_instance
            
            handler = TTSHandler(mock_config, mock_logger)
            
            # Store mock instances for testing
            handler._mock_single = mock_single_instance
            handler._mock_multi = mock_multi_instance
            
            return handler
    
    @pytest.fixture
    def tts_handler_multi_voice(self, mock_config, mock_logger):
        """Create TTSHandler with multi-voice enabled"""
        mock_config.multi_voice_enabled = True
        return self.tts_handler(mock_config, mock_logger)
    
    # ===== Initialization Tests =====
    
    def test_init_single_voice_mode(self, mock_config, mock_logger):
        """Test initialization in single voice mode"""
        mock_config.multi_voice_enabled = False
        
        with patch('voice.edgeTTS.EdgeTTSVoice') as mock_voice:
            handler = TTSHandler(mock_config, mock_logger)
            
            assert handler.single_voice is not None
            assert handler.multi_voice is None
            mock_voice.assert_called_once_with(
                voice=mock_config.default_voice,
                rate=mock_config.voice_rate,
                volume=mock_config.voice_volume
            )
    
    def test_init_multi_voice_mode(self, mock_config, mock_logger):
        """Test initialization in multi-voice mode"""
        mock_config.multi_voice_enabled = True
        
        with patch('voice.multiedgeTTS.MultiVoiceEdgeTTS') as mock_multi:
            handler = TTSHandler(mock_config, mock_logger)
            
            assert handler.single_voice is None
            assert handler.multi_voice is not None
            mock_multi.return_value.set_interview_mode.assert_called_with(mock_config.interview_mode)
    
    def test_init_fallback_on_error(self, mock_config, mock_logger):
        """Test fallback to single voice when multi-voice fails"""
        mock_config.multi_voice_enabled = True
        
        with patch('voice.multiedgeTTS.MultiVoiceEdgeTTS', side_effect=Exception("Init error")), \
             patch('voice.edgeTTS.EdgeTTSVoice') as mock_single:
            
            handler = TTSHandler(mock_config, mock_logger)
            
            assert handler.single_voice is not None
            assert handler.config.multi_voice_enabled is False
    
    # ===== Basic Speech Tests =====
    
    def test_speak_single_voice(self, tts_handler):
        """Test speaking with single voice"""
        result = tts_handler.speak("Hello, this is a test.")
        
        assert result is True
        tts_handler._mock_single.speak.assert_called_once_with("Hello, this is a test.")
    
    def test_speak_multi_voice(self, tts_handler_multi_voice):
        """Test speaking with multi-voice panel"""
        result = tts_handler_multi_voice.speak("What is your experience?")
        
        assert result is True
        tts_handler_multi_voice._mock_multi.speak.assert_called_once()
    
    def test_speak_empty_text(self, tts_handler):
        """Test handling of empty text"""
        assert tts_handler.speak("") is False
        assert tts_handler.speak("   ") is False
        assert tts_handler.speak(None) is False
    
    def test_speak_with_emotion(self, tts_handler_multi_voice):
        """Test speaking with specific emotion"""
        tts_handler_multi_voice.speak("Great job!", emotion="friendly")
        
        tts_handler_multi_voice._mock_multi.speak_with_emotion.assert_called_with(
            "Great job!", "friendly"
        )
    
    def test_speak_with_force_speaker(self, tts_handler_multi_voice):
        """Test forcing specific speaker"""
        tts_handler_multi_voice.speak("Question from HR", force_speaker="hr")
        
        tts_handler_multi_voice._mock_multi.speak.assert_called_with(
            "Question from HR", force_speaker="hr"
        )
    
    # ===== Error Handling Tests =====
    
    def test_speak_error_fallback(self, tts_handler, capture_stdout):
        """Test fallback when TTS fails"""
        tts_handler._mock_single.speak.side_effect = Exception("TTS Error")
        
        # Mock the fallback initialization
        with patch.object(tts_handler, '_fallback_to_single_voice'):
            result = tts_handler.speak("Test message")
            
            assert result is False
            assert "[TTS Failed] Test message" in capture_stdout.getvalue()
    
    def test_fallback_speak_success(self, tts_handler):
        """Test successful fallback speech"""
        # First attempt fails
        tts_handler._mock_single.speak.side_effect = [Exception("Error"), None]
        
        with patch.object(tts_handler, '_fallback_to_single_voice'):
            # Reset side effect for second attempt
            tts_handler._mock_single.speak.side_effect = None
            result = tts_handler._fallback_speak("Fallback test")
            
            assert result is True
    
    # ===== Panel Introduction Tests =====
    
    def test_panel_introduction_multi_voice(self, tts_handler_multi_voice):
        """Test panel introduction in multi-voice mode"""
        tts_handler_multi_voice.panel_introduction()
        
        tts_handler_multi_voice._mock_multi.panel_introduction.assert_called_once()
    
    def test_panel_introduction_single_voice(self, tts_handler):
        """Test panel introduction in single voice mode (should skip)"""
        tts_handler.panel_introduction()
        
        # Should not crash and should log info
        assert tts_handler.logger.info.called
    
    def test_panel_introduction_custom(self, tts_handler_multi_voice):
        """Test custom panel introduction"""
        custom_intros = [
            {"speaker": "lead", "text": "Welcome to the interview"},
            {"speaker": "technical", "text": "We'll test your skills"},
        ]
        
        with patch('time.sleep'):  # Mock sleep to speed up test
            tts_handler_multi_voice.panel_introduction(custom_intros)
        
        assert tts_handler_multi_voice._mock_multi.speak.call_count == 2
    
    def test_panel_introduction_error_fallback(self, tts_handler_multi_voice):
        """Test fallback when panel introduction fails"""
        tts_handler_multi_voice._mock_multi.panel_introduction.side_effect = Exception("Error")
        
        tts_handler_multi_voice.panel_introduction()
        
        # Should fall back to single voice welcome
        assert tts_handler_multi_voice.is_speaking is False
    
    # ===== Interview Mode Tests =====
    
    def test_set_interview_mode_valid(self, tts_handler_multi_voice):
        """Test setting valid interview modes"""
        valid_modes = ["friendly", "normal", "challenging", "intimidating"]
        
        for mode in valid_modes:
            tts_handler_multi_voice.set_interview_mode(mode)
            tts_handler_multi_voice._mock_multi.set_interview_mode.assert_called_with(mode)
            assert tts_handler_multi_voice.config.interview_mode == mode
    
    def test_set_interview_mode_invalid(self, tts_handler_multi_voice):
        """Test handling of invalid interview mode"""
        tts_handler_multi_voice.set_interview_mode("invalid_mode")
        
        assert tts_handler_multi_voice.logger.warning.called
    
    def test_set_interview_mode_no_multi_voice(self, tts_handler):
        """Test setting interview mode without multi-voice"""
        tts_handler.set_interview_mode("challenging")
        
        assert tts_handler.logger.warning.called
    
    # ===== Grade Announcement Tests =====
    
    def test_announce_grade_excellent(self, tts_handler):
        """Test grade announcement for excellent performance"""
        with patch.object(tts_handler, 'speak_with_emotion') as mock_speak:
            tts_handler.announce_grade(9, 10)
            
            mock_speak.assert_called_once()
            args = mock_speak.call_args[0]
            assert "Excellent!" in args[0]
            assert "9 out of 10" in args[0]
            assert mock_speak.call_args[1]['emotion'] == "friendly"
    
    def test_announce_grade_ranges(self, tts_handler):
        """Test different grade ranges"""
        test_cases = [
            (9, "Excellent", "friendly"),
            (7, "Good", "neutral"),
            (5, "Satisfactory", "serious"),
            (3, "Needs improvement", "strict"),
        ]
        
        for grade, expected_prefix, expected_emotion in test_cases:
            with patch.object(tts_handler, 'speak_with_emotion') as mock_speak:
                tts_handler.announce_grade(grade)
                
                args = mock_speak.call_args[0]
                assert expected_prefix in args[0]
                assert mock_speak.call_args[1]['emotion'] == expected_emotion
    
    # ===== Voice Settings Tests =====
    
    def test_change_voice_settings(self, tts_handler):
        """Test changing voice settings"""
        tts_handler.change_voice_settings(
            voice="en-US-AriaNeural",
            rate="+20%",
            volume="+10%"
        )
        
        tts_handler._mock_single.set_voice.assert_called_with("en-US-AriaNeural")
        tts_handler._mock_single.set_rate.assert_called_with("+20%")
        tts_handler._mock_single.set_volume.assert_called_with("+10%")
    
    def test_change_voice_settings_partial(self, tts_handler):
        """Test changing only some voice settings"""
        tts_handler.change_voice_settings(rate="+15%")
        
        tts_handler._mock_single.set_rate.assert_called_with("+15%")
        tts_handler._mock_single.set_voice.assert_not_called()
        tts_handler._mock_single.set_volume.assert_not_called()
    
    def test_get_available_voices(self, tts_handler):
        """Test getting list of available voices"""
        mock_voices = [
            {'Name': 'en-US-JennyNeural', 'Locale': 'en-US'},
            {'Name': 'en-GB-SoniaNeural', 'Locale': 'en-GB'},
            {'Name': 'fr-FR-DeniseNeural', 'Locale': 'fr-FR'},
        ]
        tts_handler._mock_single.list_voices.return_value = mock_voices
        
        voices = tts_handler.get_available_voices()
        
        assert len(voices) == 2  # Only English voices
        assert 'en-US-JennyNeural' in voices
        assert 'en-GB-SoniaNeural' in voices
        assert 'fr-FR-DeniseNeural' not in voices
    
    # ===== Question Speaking Tests =====
    
    def test_speak_question(self, tts_handler):
        """Test speaking a question with formatting"""
        with patch('time.sleep'), \
             patch.object(tts_handler, 'speak') as mock_speak:
            
            tts_handler.speak_question(1, "What is Python?")
            
            assert mock_speak.call_count == 2
            calls = mock_speak.call_args_list
            assert "Question 1." in calls[0][0][0]
            assert "What is Python?" in calls[1][0][0]
    
    def test_speak_follow_up(self, tts_handler_multi_voice):
        """Test speaking follow-up question"""
        with patch.object(tts_handler_multi_voice, 'speak_with_emotion') as mock_speak:
            tts_handler_multi_voice.speak_follow_up("Can you elaborate?")
            
            mock_speak.assert_called_with("Can you elaborate?", "serious")
    
    # ===== Test Voice Functionality =====
    
    def test_test_voices_single(self, tts_handler, capture_stdout):
        """Test voice testing in single voice mode"""
        with patch.object(tts_handler, 'speak'):
            tts_handler.test_voices()
            
            output = capture_stdout.getvalue()
            assert "Testing single voice:" in output
    
    def test_test_voices_multi(self, tts_handler_multi_voice, capture_stdout):
        """Test voice testing in multi-voice mode"""
        with patch.object(tts_handler_multi_voice, 'speak_with_emotion'), \
             patch('time.sleep'):
            
            tts_handler_multi_voice.test_voices()
            
            output = capture_stdout.getvalue()
            assert "Testing multi-voice panel:" in output
    
    # ===== Statistics Tests =====
    
    def test_get_statistics_single_voice(self, tts_handler):
        """Test getting statistics in single voice mode"""
        tts_handler.speech_count = 5
        
        stats = tts_handler.get_statistics()
        
        assert stats['mode'] == 'single-voice'
        assert stats['speech_count'] == 5
        assert stats['interview_mode'] is None
    
    def test_get_statistics_multi_voice(self, tts_handler_multi_voice):
        """Test getting statistics in multi-voice mode"""
        tts_handler_multi_voice.speech_count = 10
        tts_handler_multi_voice.config.interview_mode = "challenging"
        
        stats = tts_handler_multi_voice.get_statistics()
        
        assert stats['mode'] == 'multi-voice'
        assert stats['speech_count'] == 10
        assert stats['interview_mode'] == "challenging"
    
    # ===== Cleanup Tests =====
    
    def test_cleanup(self, tts_handler):
        """Test cleanup method"""
        tts_handler.is_speaking = True
        
        tts_handler.cleanup()
        
        assert tts_handler.is_speaking is False
        assert tts_handler.logger.debug.called
