# main.py - Simplified version using modular components

import logging
import os
import sys

import pygame
import whisper
from dotenv import load_dotenv

# Configuration
from config import config

# System components
from system.interview.interview_session import InterviewSession
from system.llm_providers.llm_provider import get_llm_client

# Utilities
from utils import cleanup_audio_files, quiet_whisper, setup_logging
from utils.memory.memory_utils import MemoryManager
from utils.resources.resource_manager import interview_resources

# Load environment variables
load_dotenv()

# Setup logging with level from environment
log_level_str = os.getenv("LOG_LEVEL", "INFO").upper()
log_level = getattr(logging, log_level_str, logging.INFO)
logger = setup_logging(log_level)

# Memory management configuration
MEMORY_THRESHOLD_MB = int(os.getenv("MEMORY_THRESHOLD_MB", "500"))


def initialize_system():
    """Initialize system components."""
    # Validate configuration
    if not config.validate():
        raise ValueError("Invalid configuration. Please check the settings.")

    # Initialize LLM client
    logger.info(f"Initializing LLM provider: {config.llm_provider}")
    llm_client = get_llm_client(logger=logger)

    # Initialize Whisper
    logger.info("Loading Whisper model...")
    with quiet_whisper():
        whisper_model = whisper.load_model(config.whisper_model)

    # Initialize pygame
    pygame.mixer.init()

    return llm_client, whisper_model


def main():
    """Main interview execution function."""
    # Clean up old files
    cleanup_audio_files(max_age_hours=1)

    # Initialize components
    llm_client, whisper_model = initialize_system()

    # Create memory manager
    memory_manager = MemoryManager(threshold_mb=MEMORY_THRESHOLD_MB)

    # Run interview with resource management
    with interview_resources() as resource_manager:
        try:
            # Create interview session
            session = InterviewSession(
                config=config,
                llm_client=llm_client,
                whisper_model=whisper_model,
                logger=logger,
            )

            # Check system health
            health_status = session.check_system_health()
            if not health_status["overall"]:
                logger.warning("System health check failed, but continuing...")

            # Load documents
            if not session.load_documents("resources/jd.txt", "resources/resume.pdf"):
                logger.error("Failed to load documents")
                return 1

            # Prepare interview
            if not session.prepare_interview():
                logger.error("Failed to prepare interview")
                return 1

            # Conduct interview
            logger.info("Starting interview...")
            if not session.conduct_interview(resource_manager, memory_manager):
                logger.error("Interview was interrupted or failed")
                return 1

            # Finalize and get results
            logger.info("Finalizing interview...")
            results = session.finalize_interview()

            if results["success"]:
                # Display results
                print("\n" + "=" * 50)
                print("INTERVIEW COMPLETED SUCCESSFULLY")
                print("=" * 50)
                print(f"Candidate: {results['candidate_name']}")
                print(f"Average Grade: {results['average_grade']}/10")
                print(
                    f"Average Response Time: {results['average_response_time']} seconds"
                )
                print(f"Session Duration: {results['session_duration']} seconds")
                print(f"Data saved to: {results['saved_paths']['candidate_dir']}")

                if results["similar_candidates"]:
                    print(
                        f"Similar candidates found: {len(results['similar_candidates'])}"
                    )

                print("=" * 50)
                return 0
            else:
                logger.error(f"Interview finalization failed: {results.get('error')}")
                return 1

        except KeyboardInterrupt:
            logger.info("Interview interrupted by user")
            return 130  # Standard Unix exit code for SIGINT
        except Exception as e:
            logger.error(f"Unexpected error: {e}", exc_info=True)
            return 1
        finally:
            # Cleanup
            if "session" in locals():
                session.cleanup()


if __name__ == "__main__":
    exit_code = 0
    try:
        logger.info("=" * 50)
        logger.info("Starting AIPPro Interview System")
        logger.info(
            f"Configuration: {config.num_questions} questions, "
            f"{'multi-voice' if config.multi_voice_enabled else 'single-voice'} mode"
        )
        logger.info("=" * 50)

        exit_code = main()

        if exit_code == 0:
            logger.info("Interview completed successfully")
        else:
            logger.warning(f"Interview ended with code: {exit_code}")

    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        exit_code = 1
    finally:
        # Final cleanup
        cleanup_audio_files(max_age_hours=1)
        pygame.mixer.quit()
        logger.info("AIPPro Interview System shutdown complete")
        sys.exit(exit_code)
