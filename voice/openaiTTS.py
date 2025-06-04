# voice/openaiTTS.py

import os
import pygame
import time
import logging
import warnings
import random
from pathlib import Path
from typing import Optional, Dict, List
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration from environment - using generic TTS_ prefix
TTS_MODEL = os.getenv("TTS_MODEL", os.getenv("OPENAI_TTS_MODEL", "gpt-4o-mini-tts"))
TTS_TEMP_FILE = os.getenv("TTS_TEMP_FILE", "temp_tts.mp3")
TTS_DEFAULT_SPEED = float(os.getenv("TTS_DEFAULT_SPEED", os.getenv("OPENAI_TTS_DEFAULT_SPEED", "1.0")))

# Available voices
OPENAI_VOICES = ["alloy", "ash", "ballad", "coral", "echo", "fable", "nova", "onyx", "sage", "shimmer"]

# Multi-voice configuration - read speeds from environment
TTS_LEAD_SPEED = float(os.getenv("TTS_LEAD_SPEED", "1.0"))
TTS_TECHNICAL_SPEED = float(os.getenv("TTS_TECHNICAL_SPEED", "1.1"))
TTS_SENIOR_SPEED = float(os.getenv("TTS_SENIOR_SPEED", "0.9"))
TTS_HR_SPEED = float(os.getenv("TTS_HR_SPEED", "1.0"))
TTS_STRICT_SPEED = float(os.getenv("TTS_STRICT_SPEED", "0.85"))

# Instruction presets for different emotions/tones
EMOTION_INSTRUCTIONS = {
    "neutral": "Speak in a clear, professional tone.",
    "friendly": "Speak in a warm, friendly, and welcoming tone.",
    "serious": "Speak in a serious, formal, and authoritative tone.", 
    "strict": "Speak in a stern, strict, and evaluative tone.",
    "calm": "Speak in a calm, measured, and thoughtful tone.",
    "enthusiastic": "Speak in an enthusiastic, energetic, and excited tone.",
    "concerned": "Speak in a concerned, thoughtful tone with slight worry.",
    "professional": "Speak in a professional, business-like tone."
}

# Interview mode to emotion mapping
INTERVIEW_MODE_EMOTIONS = {
    "friendly": ["friendly", "enthusiastic", "calm"],
    "normal": ["professional", "neutral", "calm"],
    "challenging": ["serious", "professional", "strict"],
    "intimidating": ["strict", "serious", "concerned"]
}

# Suppress warnings
logging.getLogger('openai').setLevel(logging.ERROR)
warnings.filterwarnings("ignore", category=RuntimeWarning)


class OpenAITTSVoice:
    """OpenAI TTS Voice wrapper for single voice mode"""
    
    def __init__(self, model=None, speed=None):
        """
        Initialize OpenAI TTS Voice wrapper
        
        Args:
            model: TTS model to use (default: gpt-4o-mini-tts)
            speed: Speech speed (0.25-4.0, default: 1.0)
        """
        self.model = model or TTS_MODEL
        self.speed = speed or TTS_DEFAULT_SPEED
        self.temp_audio_file = TTS_TEMP_FILE
        self.current_voice = None
        
        # Initialize OpenAI client
        try:
            from openai import OpenAI
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY not found in environment variables")
            self.client = OpenAI(api_key=api_key)
        except ImportError:
            raise ImportError("OpenAI library not installed. Run: pip install openai")
        except Exception as e:
            raise Exception(f"Failed to initialize OpenAI client: {e}")
        
        # Initialize pygame mixer if not already initialized
        if not pygame.mixer.get_init():
            pygame.mixer.init()
    
    def _select_random_voice(self) -> str:
        """Select a random voice from available options"""
        return random.choice(OPENAI_VOICES)
    
    def speak(self, text: str, instruction: Optional[str] = None):
        """
        Convert text to speech and play it
        
        Args:
            text: Text to convert to speech
            instruction: Optional instruction for speech style
        """
        if not text or not text.strip():
            return
        
        try:
            # Select a random voice for this utterance
            voice = self._select_random_voice()
            
            # Create TTS with streaming
            with self.client.audio.speech.with_streaming_response.create(
                model=self.model,
                voice=voice,
                input=text,
                instructions=instruction or "Speak naturally.",
                speed=self.speed
            ) as response:
                response.stream_to_file(self.temp_audio_file)
            
            # Play the audio file
            pygame.mixer.music.load(self.temp_audio_file)
            pygame.mixer.music.play()
            
            # Wait for the audio to finish playing
            while pygame.mixer.music.get_busy():
                time.sleep(0.05)
            
            # Unload and remove the temporary file
            pygame.mixer.music.unload()
            if os.path.exists(self.temp_audio_file):
                os.remove(self.temp_audio_file)
                
        except Exception as e:
            logging.error(f"OpenAI TTS error: {e}")
            # Fallback - just print the text
            print(f"[TTS Failed] {text}")
    
    def speak_with_emotion(self, text: str, emotion: str = "neutral"):
        """
        Speak with specific emotion
        
        Args:
            text: Text to speak
            emotion: Emotion type
        """
        instruction = EMOTION_INSTRUCTIONS.get(emotion, EMOTION_INSTRUCTIONS["neutral"])
        self.speak(text, instruction)
    
    def set_speed(self, speed: float):
        """Change the speech speed (0.25-4.0)"""
        self.speed = max(0.25, min(4.0, speed))


class MultiVoiceOpenAITTS:
    """Multi-Voice OpenAI TTS for panel interview simulation"""
    
    def __init__(self):
        """Initialize Multi-Voice OpenAI TTS panel"""
        self.model = TTS_MODEL
        self.temp_audio_file = TTS_TEMP_FILE
        self.interview_mode = "normal"
        
        # Initialize OpenAI client
        try:
            from openai import OpenAI
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY not found in environment variables")
            self.client = OpenAI(api_key=api_key)
        except ImportError:
            raise ImportError("OpenAI library not installed. Run: pip install openai")
        except Exception as e:
            raise Exception(f"Failed to initialize OpenAI client: {e}")
        
        # Define interviewer personalities with instructions
        self.interviewers = {
            "lead": {
                "instruction": "You are the lead interviewer. Speak in a clear, professional, and authoritative tone.",
                "speed": TTS_LEAD_SPEED,
                "description": "Lead Interviewer"
            },
            "technical": {
                "instruction": "You are a technical interviewer. Speak with precision, clarity, and focus on details.",
                "speed": TTS_TECHNICAL_SPEED,
                "description": "Technical Interviewer"
            },
            "senior": {
                "instruction": "You are a senior interviewer with years of experience. Speak calmly, thoughtfully, and with wisdom.",
                "speed": TTS_SENIOR_SPEED,
                "description": "Senior Interviewer"
            },
            "hr": {
                "instruction": "You are an HR representative. Speak in a warm, friendly, and encouraging tone.",
                "speed": TTS_HR_SPEED,
                "description": "HR Representative"
            },
            "strict": {
                "instruction": "You are a strict evaluator. Speak in a stern, serious, and evaluative tone.",
                "speed": TTS_STRICT_SPEED,
                "description": "Strict Evaluator"
            }
        }
        
        # Initialize pygame mixer
        if not pygame.mixer.get_init():
            pygame.mixer.init()
    
    def _select_random_voice(self) -> str:
        """Select a random voice from available options"""
        return random.choice(OPENAI_VOICES)
    
    def select_speaker(self, text: str) -> str:
        """Select appropriate speaker based on context"""
        text_lower = text.lower()
        
        if "follow-up" in text_lower:
            return "technical"
        elif any(word in text_lower for word in ["question", "tell me", "explain", "describe"]):
            return random.choice(["lead", "technical", "senior"])
        elif any(word in text_lower for word in ["grade", "score", "performance", "overall"]):
            return "strict"
        elif any(word in text_lower for word in ["thank you", "welcome", "appreciate"]):
            return "hr"
        elif any(word in text_lower for word in ["clarify", "elaborate", "specific", "example"]):
            return random.choice(["technical", "senior"])
        else:
            return random.choice(list(self.interviewers.keys()))
    
    def speak(self, text: str, force_speaker: Optional[str] = None):
        """
        Convert text to speech with appropriate voice selection
        
        Args:
            text: Text to convert to speech
            force_speaker: Optional - force a specific speaker
        """
        if not text or not text.strip():
            return
        
        # Select speaker
        speaker = force_speaker or self.select_speaker(text)
        speaker_config = self.interviewers[speaker]
        
        # Occasionally announce speaker
        if random.random() < 0.2:  # 20% chance
            print(f"[{speaker_config['description']}]")
        
        try:
            # Select a random voice
            voice = self._select_random_voice()
            
            # Adjust instruction based on interview mode
            instruction = self._get_mode_adjusted_instruction(speaker_config["instruction"])
            
            # Create TTS with streaming
            with self.client.audio.speech.with_streaming_response.create(
                model=self.model,
                voice=voice,
                input=text,
                instructions=instruction,
                speed=speaker_config["speed"]
            ) as response:
                response.stream_to_file(self.temp_audio_file)
            
            # Play the audio
            pygame.mixer.music.load(self.temp_audio_file)
            pygame.mixer.music.play()
            
            while pygame.mixer.music.get_busy():
                time.sleep(0.05)
            
            pygame.mixer.music.unload()
            if os.path.exists(self.temp_audio_file):
                os.remove(self.temp_audio_file)
                
        except Exception as e:
            logging.error(f"OpenAI TTS error: {e}")
            print(f"[TTS Failed] {text}")
    
    def _get_mode_adjusted_instruction(self, base_instruction: str) -> str:
        """Adjust instruction based on interview mode"""
        mode_adjustments = {
            "friendly": " Be warm and encouraging.",
            "normal": "",
            "challenging": " Be more rigorous and probing.",
            "intimidating": " Be stern and intense."
        }
        
        adjustment = mode_adjustments.get(self.interview_mode, "")
        return base_instruction + adjustment
    
    def speak_with_emotion(self, text: str, emotion: str = "neutral"):
        """
        Speak with specific emotion
        
        Args:
            text: Text to speak
            emotion: Emotion type
        """
        # Map emotion to appropriate speaker
        emotion_speaker_map = {
            "neutral": "lead",
            "friendly": "hr",
            "serious": "technical",
            "strict": "strict",
            "calm": "senior"
        }
        
        speaker = emotion_speaker_map.get(emotion, "lead")
        self.speak(text, force_speaker=speaker)
    
    def panel_introduction(self):
        """Create a panel introduction with multiple voices"""
        intros = [
            ("lead", "Good afternoon. We are the interview panel for today's session."),
            ("strict", "We have reviewed your resume and have prepared several technical questions."),
            ("technical", "Please ensure your responses are specific and detailed."),
            ("senior", "We value precision and clarity in your answers."),
            ("lead", "Let's begin with the first question.")
        ]
        
        for speaker, text in intros:
            try:
                self.speak(text, force_speaker=speaker)
                time.sleep(0.5)  # Pause between speakers
            except Exception as e:
                logging.error(f"Error in panel introduction: {e}")
                continue
    
    def set_interview_mode(self, mode: str = "normal"):
        """
        Set interview mode to adjust overall tone
        
        Args:
            mode: Interview mode (friendly, normal, challenging, intimidating)
        """
        if mode in INTERVIEW_MODE_EMOTIONS:
            self.interview_mode = mode
            
            # Adjust speaker instructions based on mode
            if mode == "friendly":
                for config in self.interviewers.values():
                    config["speed"] = min(config["speed"] * 1.05, 2.0)
            elif mode == "challenging":
                for config in self.interviewers.values():
                    config["speed"] = config["speed"] * 1.1
            elif mode == "intimidating":
                for config in self.interviewers.values():
                    config["speed"] = config["speed"] * 0.9
        else:
            logging.warning(f"Invalid interview mode: {mode}")


# Test function
def test_openai_tts():
    """Test OpenAI TTS functionality"""
    print("Testing OpenAI TTS...")
    
    # Test single voice
    print("\nTesting single voice mode:")
    single_voice = OpenAITTSVoice()
    single_voice.speak("This is a test of the OpenAI text-to-speech system.")
    time.sleep(1)
    
    # Test emotions
    print("\nTesting emotions:")
    emotions = ["friendly", "serious", "professional"]
    for emotion in emotions:
        print(f"  Testing {emotion} emotion...")
        single_voice.speak_with_emotion(f"Speaking with {emotion} emotion.", emotion)
        time.sleep(1)
    
    # Test multi-voice
    print("\nTesting multi-voice panel:")
    multi_voice = MultiVoiceOpenAITTS()
    multi_voice.panel_introduction()
    
    print("OpenAI TTS test completed!")


if __name__ == "__main__":
    test_openai_tts()
