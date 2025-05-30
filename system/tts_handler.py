# system/tts_handler.py

import logging
import time
from typing import Optional, List, Dict, Literal
from enum import Enum

from voice.edgeTTS import EdgeTTSVoice
from voice.multiedgeTTS import MultiVoiceEdgeTTS
from utils import quiet_edge_tts


class InterviewMode(Enum):
    """Enum for interview modes."""
    FRIENDLY = "friendly"
    NORMAL = "normal"
    CHALLENGING = "challenging"
    INTIMIDATING = "intimidating"


class TTSHandler:
    """Handles text-to-speech operations with support for single and multi-voice modes."""
    
    def __init__(self, config, logger: Optional[logging.Logger] = None):
        """
        Initialize TTSHandler with configuration.
        
        Args:
            config: Application configuration
            logger: Logger instance for logging operations
        """
        self.config = config
        self.logger = logger or logging.getLogger(__name__)
        
        # Voice instances
        self.single_voice = None
        self.multi_voice = None
        
        # Track speaking state
        self.is_speaking = False
        self.speech_count = 0
        
        # Initialize voices based on config
        self._initialize_voices()
    
    def _initialize_voices(self):
        """Initialize voice instances based on configuration."""
        try:
            if not self.config.multi_voice_enabled:
                self.logger.info("Initializing single voice TTS")
                self.single_voice = EdgeTTSVoice(
                    voice=self.config.default_voice,
                    rate=self.config.voice_rate,
                    volume=self.config.voice_volume
                )
                self.logger.info(f"Single voice initialized: {self.config.default_voice}")
            else:
                self.logger.info("Initializing multi-voice TTS panel")
                self.multi_voice = MultiVoiceEdgeTTS()
                self.multi_voice.set_interview_mode(self.config.interview_mode)
                self.logger.info(f"Multi-voice panel initialized in {self.config.interview_mode} mode")
        except Exception as e:
            self.logger.error(f"Error initializing TTS voices: {e}")
            # Fallback to single voice if multi-voice fails
            self._fallback_to_single_voice()
    
    def _fallback_to_single_voice(self):
        """Fallback to single voice mode if multi-voice initialization fails."""
        try:
            self.logger.warning("Falling back to single voice mode")
            self.multi_voice = None
            self.single_voice = EdgeTTSVoice(
                voice=self.config.default_voice,
                rate=self.config.voice_rate,
                volume=self.config.voice_volume
            )
            self.config.multi_voice_enabled = False
        except Exception as e:
            self.logger.error(f"Failed to initialize fallback voice: {e}")
            raise
    
    def speak(self, text: str, emotion: Optional[str] = None, 
              force_speaker: Optional[str] = None) -> bool:
        """
        Convert text to speech using appropriate voice.
        
        Args:
            text: Text to speak
            emotion: Optional emotion for multi-voice mode
            force_speaker: Optional specific speaker for multi-voice mode
            
        Returns:
            True if speech was successful, False otherwise
        """
        if not text or not text.strip():
            self.logger.warning("Empty text provided to speak method")
            return False
        
        self.is_speaking = True
        self.speech_count += 1
        
        try:
            with quiet_edge_tts():
                if self.config.multi_voice_enabled and self.multi_voice:
                    self._speak_multi_voice(text, emotion, force_speaker)
                else:
                    self._speak_single_voice(text)
            
            self.logger.debug(f"Successfully spoke text ({len(text)} chars)")
            return True
            
        except Exception as e:
            self.logger.error(f"TTS error: {e}")
            # Try fallback
            return self._fallback_speak(text)
        finally:
            self.is_speaking = False
    
    def _speak_single_voice(self, text: str):
        """Speak using single voice TTS."""
        self.logger.debug(f"Speaking with single voice: {text[:50]}...")
        self.single_voice.speak(text)
    
    def _speak_multi_voice(self, text: str, emotion: Optional[str] = None, 
                          force_speaker: Optional[str] = None):
        """Speak using multi-voice TTS panel."""
        self.logger.debug(f"Speaking with multi-voice panel: {text[:50]}...")
        
        if emotion:
            self.multi_voice.speak_with_emotion(text, emotion)
        elif force_speaker:
            self.multi_voice.speak(text, force_speaker=force_speaker)
        else:
            self.multi_voice.speak(text)
    
    def _fallback_speak(self, text: str) -> bool:
        """Fallback speech method if primary TTS fails."""
        try:
            self.logger.warning("Using fallback TTS method")
            # Try to reinitialize and speak
            self._fallback_to_single_voice()
            if self.single_voice:
                self.single_voice.speak(text)
                return True
        except Exception as e:
            self.logger.error(f"Fallback TTS also failed: {e}")
        
        # Last resort - just print the text
        print(f"\n[TTS Failed] {text}\n")
        return False
    
    def panel_introduction(self, custom_intros: Optional[List[Dict[str, str]]] = None):
        """
        Deliver panel introduction with multiple voices.
        
        Args:
            custom_intros: Optional list of custom introductions
                          Format: [{"speaker": "lead", "text": "..."}, ...]
        """
        if not self.config.multi_voice_enabled or not self.multi_voice:
            self.logger.info("Panel introduction not available in single voice mode")
            return
        
        try:
            print("\n=== Interview Panel Introduction ===")
            
            if custom_intros:
                # Use custom introductions
                for intro in custom_intros:
                    speaker = intro.get("speaker", "lead")
                    text = intro.get("text", "")
                    if text:
                        self.multi_voice.speak(text, force_speaker=speaker)
                        time.sleep(0.5)
            else:
                # Use default panel introduction
                self.multi_voice.panel_introduction()
            
            self.logger.info("Panel introduction completed")
            
        except Exception as e:
            self.logger.error(f"Error during panel introduction: {e}")
            # Fallback to single voice introduction
            self.speak("Welcome to the interview. Let's begin with the first question.")
    
    def set_interview_mode(self, mode: str):
        """
        Change interview mode for multi-voice panel.
        
        Args:
            mode: Interview mode (friendly, normal, challenging, intimidating)
        """
        if not self.multi_voice:
            self.logger.warning("Cannot set interview mode - multi-voice not initialized")
            return
        
        try:
            if mode in [m.value for m in InterviewMode]:
                self.multi_voice.set_interview_mode(mode)
                self.config.interview_mode = mode
                self.logger.info(f"Interview mode changed to: {mode}")
            else:
                self.logger.warning(f"Invalid interview mode: {mode}")
        except Exception as e:
            self.logger.error(f"Error setting interview mode: {e}")
    
    def speak_with_emotion(self, text: str, emotion: str = "neutral"):
        """
        Speak with specific emotion (multi-voice mode only).
        
        Args:
            text: Text to speak
            emotion: Emotion type (neutral, friendly, serious, strict, calm)
        """
        if self.config.multi_voice_enabled and self.multi_voice:
            self.speak(text, emotion=emotion)
        else:
            # In single voice mode, just speak normally
            self.speak(text)
    
    def announce_grade(self, grade: int, max_grade: int = 10):
        """
        Announce grade with appropriate emotion based on performance.
        
        Args:
            grade: The grade to announce
            max_grade: Maximum possible grade
        """
        percentage = (grade / max_grade) * 100
        
        if percentage >= 80:
            emotion = "friendly"
            prefix = "Excellent! "
        elif percentage >= 60:
            emotion = "neutral"
            prefix = "Good. "
        elif percentage >= 40:
            emotion = "serious"
            prefix = "Satisfactory. "
        else:
            emotion = "strict"
            prefix = "Needs improvement. "
        
        text = f"{prefix}Your grade for this response is {grade} out of {max_grade}."
        self.speak_with_emotion(text, emotion)
    
    def change_voice_settings(self, voice: Optional[str] = None, 
                            rate: Optional[str] = None, 
                            volume: Optional[str] = None):
        """
        Change voice settings for single voice mode.
        
        Args:
            voice: New voice name
            rate: New speech rate (e.g., "+10%")
            volume: New volume (e.g., "+5%")
        """
        if not self.single_voice:
            self.logger.warning("Cannot change voice settings - single voice not initialized")
            return
        
        try:
            if voice:
                self.single_voice.set_voice(voice)
                self.config.default_voice = voice
            if rate:
                self.single_voice.set_rate(rate)
                self.config.voice_rate = rate
            if volume:
                self.single_voice.set_volume(volume)
                self.config.voice_volume = volume
            
            self.logger.info("Voice settings updated")
        except Exception as e:
            self.logger.error(f"Error changing voice settings: {e}")
    
    def get_available_voices(self) -> List[str]:
        """
        Get list of available voices.
        
        Returns:
            List of available voice names
        """
        try:
            if self.single_voice:
                voices = self.single_voice.list_voices()
                return [v['Name'] for v in voices if 'en-' in v['Locale']]
            return []
        except Exception as e:
            self.logger.error(f"Error getting available voices: {e}")
            return []
    
    def speak_question(self, question_number: int, question_text: str):
        """
        Speak a question with appropriate formatting.
        
        Args:
            question_number: Question number
            question_text: The question text
        """
        # Add slight pause before question
        time.sleep(0.5)
        
        # Announce question number
        self.speak(f"Question {question_number}.")
        time.sleep(0.3)
        
        # Ask the question
        self.speak(question_text)
    
    def speak_follow_up(self, follow_up_text: str):
        """
        Speak a follow-up question with appropriate tone.
        
        Args:
            follow_up_text: The follow-up question text
        """
        # Use slightly different emotion for follow-ups
        if self.config.multi_voice_enabled:
            self.speak_with_emotion(follow_up_text, "serious")
        else:
            self.speak(follow_up_text)
    
    def test_voices(self):
        """Test TTS functionality with sample text."""
        test_text = "This is a test of the text-to-speech system."
        
        print("Testing TTS voices...")
        
        if self.config.multi_voice_enabled and self.multi_voice:
            print("Testing multi-voice panel:")
            emotions = ["neutral", "friendly", "serious", "strict"]
            for emotion in emotions:
                print(f"  Testing {emotion} voice...")
                self.speak_with_emotion(f"{test_text} Speaking with {emotion} emotion.", emotion)
                time.sleep(1)
        else:
            print("Testing single voice:")
            self.speak(test_text)
        
        print("TTS test completed")
    
    def get_statistics(self) -> Dict[str, any]:
        """
        Get TTS usage statistics.
        
        Returns:
            Dictionary with usage statistics
        """
        return {
            "mode": "multi-voice" if self.config.multi_voice_enabled else "single-voice",
            "speech_count": self.speech_count,
            "is_speaking": self.is_speaking,
            "interview_mode": self.config.interview_mode if self.config.multi_voice_enabled else None,
            "default_voice": self.config.default_voice
        }
    
    def cleanup(self):
        """Clean up TTS resources."""
        self.is_speaking = False
        self.logger.debug("TTSHandler cleanup completed")
