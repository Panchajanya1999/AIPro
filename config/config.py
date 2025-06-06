# config/config.py

import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv

# Load environment variables
load_dotenv()


@dataclass
class InterviewConfig:
    """Centralized configuration for the interview system"""

    # Audio settings
    sample_rate: int = int(os.getenv("AUDIO_SAMPLE_RATE", "16000"))
    temp_wav_file: str = os.getenv("AUDIO_TEMP_FILE", "temp_recording.wav")

    # Interview settings
    num_questions: int = int(os.getenv("AIPPRO_NUM_QUESTIONS", "2"))
    multi_voice_enabled: bool = (
        os.getenv("AIPPRO_MULTI_VOICE", "true").lower() == "true"
    )
    interview_mode: str = os.getenv(
        "AIPPRO_INTERVIEW_MODE", "normal"
    )  # "friendly", "normal", "challenging", "intimidating"
    question_style: str = os.getenv(
        "QUESTION_STYLE", "mixed"
    )  # "technical_only", "behavioral_only", "mixed"

    # Transcript setting
    transcript_file: str = os.getenv("TRANSCRIPT_FILE", "interview_transcript.txt")

    # Model settings
    llm_provider: str = os.getenv("LLM_PROVIDER", "openai")
    llm_model: str = os.getenv(
        "LLM_MODEL", os.getenv("AIPPRO_OPENAI_MODEL", "gpt-4")
    )  # Backward compatibility
    whisper_model: str = os.getenv("WHISPER_MODEL", "base")
    embedding_model: str = os.getenv("CHROMA_EMBEDDING_MODEL", "all-MiniLM-L6-v2")

    # LLM configuration
    llm_temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.7"))
    llm_timeout: int = int(os.getenv("LLM_TIMEOUT", "30"))

    # Voice settings
    default_voice: str = os.getenv("TTS_DEFAULT_VOICE", "en-US-JennyNeural")
    voice_rate: str = os.getenv("TTS_DEFAULT_RATE", "+15%")
    voice_volume: str = os.getenv("TTS_DEFAULT_VOLUME", "+0%")

    # File paths
    resources_dir: str = os.getenv("RESOURCES_DIR", "resources")
    output_dir: str = os.getenv("OUTPUT_DIR", "out")
    database_dir: str = os.getenv("DATABASE_DIR", "databases")

    # Grading settings
    min_grade: int = int(os.getenv("MIN_GRADE", "0"))
    max_grade: int = int(os.getenv("MAX_GRADE", "10"))
    default_grade: int = int(os.getenv("DEFAULT_GRADE", "5"))
    high_quality_threshold: int = int(os.getenv("HIGH_QUALITY_THRESHOLD", "8"))

    # Timing settings
    response_window_min: int = int(os.getenv("RESPONSE_WINDOW_MIN", "3"))  # minutes
    response_window_max: int = int(os.getenv("RESPONSE_WINDOW_MAX", "5"))  # minutes
    panel_intro_delay: float = float(os.getenv("PANEL_INTRO_DELAY", "1.0"))  # seconds

    # Follow-up questions settings
    min_follow_ups: int = int(os.getenv("MIN_FOLLOW_UPS", "1"))
    max_follow_ups: int = int(os.getenv("MAX_FOLLOW_UPS", "2"))
    # Adaptive follow-up settings
    adaptive_follow_ups: bool = (
        os.getenv("ADAPTIVE_FOLLOW_UPS", "true").lower() == "true"
    )
    grade_threshold_reduce_followups: int = int(
        os.getenv("GRADE_THRESHOLD_REDUCE_FOLLOWUPS", "8")
    )
    grade_threshold_increase_followups: int = int(
        os.getenv("GRADE_THRESHOLD_INCREASE_FOLLOWUPS", "5")
    )

    # Database settings
    max_similar_responses: int = int(os.getenv("MAX_SIMILAR_RESPONSES", "3"))
    max_similar_candidates: int = int(os.getenv("MAX_SIMILAR_CANDIDATES", "3"))

    @classmethod
    def from_env(cls) -> "InterviewConfig":
        """Create config from environment variables"""
        # Simply return a new instance since fields already load from env
        return cls()

    def validate(self) -> bool:
        """Validate configuration settings"""
        errors = []

        # Validate LLM provider
        valid_providers = ["openai", "groq", "anthropic", "ollama", "openrouter"]
        if self.llm_provider not in valid_providers:
            errors.append(
                f"Invalid llm_provider: {self.llm_provider}. Must be one of: {', '.join(valid_providers)}"
            )

        # Validate num_questions
        if self.num_questions < 1 or self.num_questions > 20:
            errors.append("num_questions must be between 1 and 20")

        # Validate interview_mode
        valid_modes = ["friendly", "normal", "challenging", "intimidating"]
        if self.interview_mode not in valid_modes:
            errors.append(
                f"Invalid interview_mode: {self.interview_mode}. Must be one of: {', '.join(valid_modes)}"
            )

        # Validate sample_rate
        common_rates = [8000, 16000, 22050, 44100, 48000]
        if self.sample_rate not in common_rates:
            errors.append(
                f"Unusual sample_rate: {self.sample_rate}. Common rates are: {', '.join(map(str, common_rates))}"
            )

        # Validate follow-up settings
        if self.min_follow_ups < 0:
            errors.append("min_follow_ups cannot be negative")
        if self.max_follow_ups < self.min_follow_ups:
            errors.append(
                "max_follow_ups must be greater than or equal to min_follow_ups"
            )
        if self.max_follow_ups > 5:
            errors.append(
                "max_follow_ups should not exceed 5 for reasonable interview duration"
            )

        # Validate adaptive follow-up settings
        if self.adaptive_follow_ups:
            if (
                self.grade_threshold_reduce_followups
                <= self.grade_threshold_increase_followups
            ):
                errors.append(
                    "grade_threshold_reduce_followups must be greater than grade_threshold_increase_followups"
                )
            if self.grade_threshold_reduce_followups > self.max_grade:
                errors.append(
                    f"grade_threshold_reduce_followups cannot exceed max_grade ({self.max_grade})"
                )
            if self.grade_threshold_increase_followups < self.min_grade:
                errors.append(
                    f"grade_threshold_increase_followups cannot be less than min_grade ({self.min_grade})"
                )
        if not self.adaptive_follow_ups and (
            self.grade_threshold_reduce_followups != 8
            or self.grade_threshold_increase_followups != 5
        ):
            errors.append(
                "If adaptive_follow_ups is false, grade_threshold_reduce_followups must be 8 and grade_threshold_increase_followups must be 5"
            )

        # Validate grade settings
        if self.min_grade < 0:
            errors.append("min_grade cannot be negative")
        if self.max_grade <= self.min_grade:
            errors.append("max_grade must be greater than min_grade")
        if not (self.min_grade <= self.default_grade <= self.max_grade):
            errors.append(
                f"default_grade ({self.default_grade}) must be between min_grade ({self.min_grade}) and max_grade ({self.max_grade})"
            )
        if not (self.min_grade <= self.high_quality_threshold <= self.max_grade):
            errors.append(
                f"high_quality_threshold ({self.high_quality_threshold}) must be between min_grade ({self.min_grade}) and max_grade ({self.max_grade})"
            )

        # Validate timing settings
        if self.response_window_min < 1:
            errors.append("response_window_min must be at least 1 minute")
        if self.response_window_max <= self.response_window_min:
            errors.append(
                "response_window_max must be greater than response_window_min"
            )
        if self.panel_intro_delay < 0:
            errors.append("panel_intro_delay cannot be negative")

        # Validate database settings
        if self.max_similar_responses < 1:
            errors.append("max_similar_responses must be at least 1")
        if self.max_similar_candidates < 1:
            errors.append("max_similar_candidates must be at least 1")

        # Validate models
        valid_whisper_models = ["tiny", "base", "small", "medium", "large"]
        if self.whisper_model not in valid_whisper_models:
            errors.append(
                f"Invalid whisper_model: {self.whisper_model}. Must be one of: {', '.join(valid_whisper_models)}"
            )

        # Validate paths exist or can be created
        for path_name, path_value in [
            ("resources_dir", self.resources_dir),
            ("output_dir", self.output_dir),
            ("database_dir", self.database_dir),
        ]:
            if not path_value:
                errors.append(f"{path_name} cannot be empty")

        if errors:
            print("Configuration errors:")
            for error in errors:
                print(f"  - {error}")
            return False

        return True

    def get_summary(self) -> dict:
        """Get a summary of current configuration"""
        return {
            "interview": {
                "questions": self.num_questions,
                "mode": self.interview_mode,
                "multi_voice": self.multi_voice_enabled,
            },
            "models": {
                "llm_provider": self.llm_provider,
                "llm_model": self.llm_model,
                "whisper": self.whisper_model,
                "embedding": self.embedding_model,
            },
            "audio": {"sample_rate": self.sample_rate, "temp_file": self.temp_wav_file},
            "grading": {
                "range": f"{self.min_grade}-{self.max_grade}",
                "default": self.default_grade,
                "high_quality": self.high_quality_threshold,
            },
            "directories": {
                "resources": self.resources_dir,
                "output": self.output_dir,
                "database": self.database_dir,
            },
        }


# Singleton instance
config = InterviewConfig.from_env()
