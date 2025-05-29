# config/config.py

import os
from dataclasses import dataclass
from typing import Optional

@dataclass
class InterviewConfig:
    """Centralized configuration for the interview system"""
    # Audio settings
    sample_rate: int = 16000
    temp_wav_file: str = "temp_recording.wav"
    
    # Interview settings
    num_questions: int = 2
    multi_voice_enabled: bool = True
    interview_mode: str = "normal"  # "friendly", "normal", "challenging", "intimidating"
    
    # Transcript setting
    transcript_file: str = "interview_transcript.txt"
    
    # Model settings
    openai_model: str = "gpt-4.1"
    whisper_model: str = "base"
    embedding_model: str = "all-MiniLM-L6-v2"
    
    # Voice settings
    default_voice: str = "en-US-JennyNeural"
    voice_rate: str = "+15%"
    voice_volume: str = "+0%"
    
    # File paths
    resources_dir: str = "resources"
    output_dir: str = "out"
    database_dir: str = "databases"
    
    # Grading settings
    min_grade: int = 0
    max_grade: int = 10
    default_grade: int = 5
    high_quality_threshold: int = 8
    
    # Timing settings
    response_window_min: int = 3  # minutes
    response_window_max: int = 5  # minutes
    panel_intro_delay: float = 1.0  # seconds
    
    # Database settings
    max_similar_responses: int = 3
    max_similar_candidates: int = 3
    
    @classmethod
    def from_env(cls) -> 'InterviewConfig':
        """Create config from environment variables"""
        config = cls()
        
        # Override with environment variables if they exist
        if num_q := os.getenv("AIPPRO_NUM_QUESTIONS"):
            config.num_questions = int(num_q)
        if multi := os.getenv("AIPPRO_MULTI_VOICE"):
            config.multi_voice_enabled = multi.lower() == "true"
        if mode := os.getenv("AIPPRO_INTERVIEW_MODE"):
            config.interview_mode = mode
        if model := os.getenv("AIPPRO_OPENAI_MODEL"):
            config.openai_model = model
            
        return config
    
    def validate(self) -> bool:
        """Validate configuration settings"""
        errors = []
        
        if self.num_questions < 1 or self.num_questions > 20:
            errors.append("num_questions must be between 1 and 20")
        
        if self.interview_mode not in ["friendly", "normal", "challenging", "intimidating"]:
            errors.append(f"Invalid interview_mode: {self.interview_mode}")
        
        if self.sample_rate not in [8000, 16000, 44100, 48000]:
            errors.append(f"Unusual sample_rate: {self.sample_rate}")
        
        if errors:
            print("Configuration errors:")
            for error in errors:
                print(f"  - {error}")
            return False
        
        return True

# Singleton instance
config = InterviewConfig.from_env()
