# system/interview_session.py

import logging
import os
import random
import time
from datetime import datetime
from typing import Any, Optional

from dotenv import load_dotenv

from system.audio.audio_handler import AudioHandler
from system.database.chromaDB import (
    find_similar_candidates,
    find_similar_responses,
    get_chromadb_stats,
    store_candidate_response,
)
from system.file_handling.file_handlers import FileHandler
from system.interview.interview_engine import InterviewEngine
from system.resume_parser.parsely_client import ParselyClient
from system.tts.tts_handler import TTSHandler
from system.utils.unique_identifier import (
    create_candidate_directory,
    generate_candidate_id,
    save_interview_data,
    save_interview_session,
)
from system.verification.liveness import check_liveness
from utils import ValidationError, quiet_chromadb, suppress_specific_warnings
from utils.memory.memory_utils import MemoryManager
from utils.resources.resource_manager import ResourceManager

# Load environment variables
load_dotenv()

# Email configuration from environment
DEFAULT_EMAIL_DOMAIN = os.getenv("DEFAULT_EMAIL_DOMAIN", "interview.local")
# Memory configuration
MEMORY_CHECK_INTERVAL = int(os.getenv("MEMORY_CHECK_INTERVAL", "3"))

# Database integration
try:
    from system.database.db_integration import DatabaseIntegration

    DB_AVAILABLE = True
except ImportError:
    DB_AVAILABLE = False
    logging.warning("Database integration not available")


class InterviewSession:
    """Orchestrates a complete interview session from start to finish."""

    def __init__(
        self, config, llm_client, whisper_model, logger: Optional[logging.Logger] = None
    ):
        """
        Initialize InterviewSession with all necessary components.

        Args:
            config: Application configuration
            llm_client: LLM provider client instance
            whisper_model: Pre-loaded Whisper model
            logger: Logger instance
        """
        self.config = config
        self.logger = logger or logging.getLogger(__name__)

        # Session state
        self.candidate_id = None
        self.candidate_name = None
        self.candidate_email = None
        self.candidate_dir = None
        self.job_title = None
        self.jd = None
        self.resume = None
        self.parsed_resume_data = None
        self.questions = []
        self.question_response_pairs = []
        self.grades = []
        self.response_times = []
        self.session_start_time = None
        self.session_end_time = None

        # Initialize handlers
        self.file_handler = FileHandler(logger)
        self.interview_engine = InterviewEngine(llm_client, config, logger)
        self.audio_handler = AudioHandler(config, whisper_model, logger)
        self.tts_handler = TTSHandler(config, logger)

        # Initialize database integration if available
        self.db_integration = None
        if DB_AVAILABLE:
            try:
                from db.models import ClientType

                client_type = ClientType.TERMINAL  # Default for terminal mode
                self.db_integration = DatabaseIntegration(client_type)
                self.logger.info("Database integration initialized")
            except Exception as e:
                self.logger.warning(f"Failed to initialize database: {e}")
                self.db_integration = None

        self.logger.info("InterviewSession initialized")

    def check_system_health(self) -> dict[str, Any]:
        """
        Perform system health checks before starting interview.

        Returns:
            Dictionary with health check results
        """
        health_status = {
            "database": False,
            "audio": False,
            "tts": False,
            "overall": False,
        }

        # Check database
        try:
            with suppress_specific_warnings():
                stats = get_chromadb_stats()
                self.logger.info(
                    f"Database status: {stats['standard_questions_count']} standard questions "
                    f"and {stats['candidate_responses_count']} candidate responses stored"
                )
                health_status["database"] = True
        except Exception as e:
            self.logger.warning(f"Database health check warning: {e}")

        # Check audio
        try:
            # First check for audio devices
            audio_devices = self.audio_handler.get_audio_devices()
            if audio_devices:
                self.logger.info(f"Found {len(audio_devices)} audio input devices")

                # Now test actual audio recording
                print("\n=== Audio Setup Test ===")
                if self.audio_handler.test_audio_setup():
                    health_status["audio"] = True
                else:
                    self.logger.warning(
                        "Audio test failed - microphone may not be working"
                    )
                    print("Warning: Audio test failed. Please check your microphone.")
            else:
                self.logger.warning("No audio input devices found")
        except Exception as e:
            self.logger.warning(f"Audio health check warning: {e}")

        # Check TTS
        try:
            tts_stats = self.tts_handler.get_statistics()
            health_status["tts"] = True
            self.logger.info(f"TTS mode: {tts_stats['mode']}")
        except Exception as e:
            self.logger.warning(f"TTS health check warning: {e}")

        # Overall health
        health_status["overall"] = all(
            [health_status["database"], health_status["audio"], health_status["tts"]]
        )

        return health_status

    def load_documents(self, jd_path: str, resume_path: str) -> bool:
        """
        Load job description and resume.

        Args:
            jd_path: Path to job description file
            resume_path: Path to resume file

        Returns:
            True if successful, False otherwise
        """
        try:
            # Load JD
            self.jd, self.job_title = self.file_handler.read_job_description(jd_path)
            self.logger.info(f"Loaded job description for: {self.job_title}")

            # Load resume
            self.resume, self.candidate_name = self.file_handler.read_resume(
                resume_path
            )
            self.logger.info(f"Loaded resume for: {self.candidate_name}")

            # Store JD in database for context
            self.interview_engine.store_job_description(self.job_title, self.jd)

            # Store resume path for later use in database session
            self._temp_resume_path = resume_path

            return True

        except ValidationError as e:
            self.logger.error(f"Document validation failed: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Error loading documents: {e}")
            return False

    def prepare_interview(self) -> bool:
        """
        Prepare for the interview by generating questions and setting up directories.

        Returns:
            True if successful, False otherwise
        """
        try:
            self.logger.info("Preparing for interview...")
            # Generate candidate ID
            self.candidate_id = generate_candidate_id()
            self.logger.info(f"Generated candidate ID: {self.candidate_id}")

            # Create candidate directory
            self.candidate_dir = create_candidate_directory(
                self.candidate_id, self.candidate_name
            )
            # Log only the directory name, not the full path
            safe_dir_name = os.path.basename(self.candidate_dir)
            self.logger.info(f"Created candidate directory: {safe_dir_name}")

            # Parse resume if we have the file path
            if hasattr(self, "_temp_resume_path"):
                try:
                    self.logger.info("Parsing resume details...")
                    parsely_client = ParselyClient(logger=self.logger)
                    self.parsed_resume_data = parsely_client.parse_resume(
                        self._temp_resume_path
                    )

                    # Extract email from parsed data
                    # Check if data is wrapped in a response object
                    if "data" in self.parsed_resume_data:
                        resume_data = self.parsed_resume_data["data"]
                    else:
                        resume_data = self.parsed_resume_data

                    personal_info = resume_data.get("personal_info", {})
                    self.candidate_email = personal_info.get("email", "")

                    # Update candidate name from parsed data if available
                    parsed_name = personal_info.get("name", "")
                    if parsed_name:
                        self.candidate_name = parsed_name
                        self.logger.info(
                            f"Updated candidate name from parsed resume: {self.candidate_name}"
                        )

                    # Save parsed resume data to candidate directory
                    parsed_resume_path = save_interview_data(
                        self.candidate_dir, "parsed_resume", self.parsed_resume_data
                    )
                    # Log only filename, not full path
                    safe_filename = os.path.basename(parsed_resume_path)
                    self.logger.info(
                        f"Saved parsed resume data: {safe_filename}"
                    )

                except Exception as e:
                    self.logger.warning(f"Failed to parse resume: {e}")
                    self.parsed_resume_data = None
                    self.candidate_email = ""

            # Start database session if available (now that we have candidate_id)
            if self.db_integration:
                try:
                    # Use parsed email or generate placeholder
                    if not self.candidate_email:
                        candidate_email = f"{self.candidate_name.lower().replace(' ', '.')}@{DEFAULT_EMAIL_DOMAIN}"
                    else:
                        candidate_email = self.candidate_email

                    session_id = self.db_integration.start_interview_session(
                        candidate_name=self.candidate_name,
                        candidate_email=candidate_email,
                        job_title=self.job_title,
                        jd_content=self.jd,
                        resume_text=self.resume,
                        resume_path=getattr(self, "_temp_resume_path", None),
                        session_mode=self.config.interview_mode,
                        config={
                            "num_questions": self.config.num_questions,
                            "whisper_model": self.config.whisper_model,
                            "llm_model": self.config.llm_model,
                        },
                        candidate_unique_id=self.candidate_id,
                    )
                    self.logger.info(f"Database session started: {session_id}")
                except Exception as e:
                    self.logger.error(f"Failed to start database session: {e}")

            # Generate questions
            self.logger.info(
                f"Generating {self.config.num_questions} interview questions..."
            )
            self.questions = self.interview_engine.generate_interview_questions(
                self.jd, self.resume
            )

            # Save questions to database if available
            if self.db_integration:
                for i, question in enumerate(self.questions, 1):
                    try:
                        self.db_integration.save_question(i, question, "standard")
                    except Exception as e:
                        self.logger.error(
                            f"Failed to save question {i} to database: {e}"
                        )

            if len(self.questions) < self.config.num_questions:
                self.logger.warning(
                    f"Only {len(self.questions)} questions generated "
                    f"instead of {self.config.num_questions}"
                )

            return len(self.questions) > 0

        except Exception as e:
            self.logger.error(f"Error preparing interview: {e}")
            return False

    def verify_candidate_liveness(self) -> bool:
        """
        Performs a liveness check on the candidate.

        Returns:
            True if the liveness check is passed, False otherwise.
        """
        self.logger.info("Starting liveness verification...")
        # Use headless mode for non-interactive sessions
        headless = getattr(
            self.config, "headless", False
        )  # Default to False for UI mode
        camera_index = getattr(self.config, "camera_index", 0)
        liveness_timeout = getattr(self.config, "liveness_timeout", 30)

        passed = check_liveness(
            timeout=liveness_timeout, camera_index=camera_index, headless=headless
        )

        if self.db_integration and hasattr(self.db_integration, "session_id"):
            try:
                self.db_integration.update_liveness_check_status(passed)
                self.logger.info(
                    f"Liveness check result for session {self.db_integration.session_id} updated to {passed}."
                )
            except Exception as e:
                self.logger.error(
                    f"Failed to update liveness check status in the database: {e}"
                )

        if not passed:
            self.logger.warning("Liveness check failed.")
            return False

        self.logger.info("Liveness check passed.")
        return True

    def conduct_interview(
        self, resource_manager: ResourceManager, memory_manager: MemoryManager
    ) -> bool:
        """
        Conduct the main interview process.

        Args:
            resource_manager: Resource manager for temp files
            memory_manager: Memory manager for resource monitoring

        Returns:
            True if successful, False otherwise
        """
        try:
            self.session_start_time = datetime.now()

            # Panel introduction
            if self.config.multi_voice_enabled:
                print("\n=== Interview Panel Introduction ===")
                self.tts_handler.panel_introduction()
                time.sleep(1)

            # Ask each question
            for i, question in enumerate(self.questions, 1):
                success = self._conduct_question_round(
                    i, question, resource_manager, memory_manager
                )
                if not success:
                    self.logger.error(f"Failed to complete question {i}")

                # Memory check
                if i % MEMORY_CHECK_INTERVAL == 0 and memory_manager.check_memory():
                    self.logger.info(
                        "High memory usage detected, performing cleanup..."
                    )
                    memory_manager.cleanup()

            self.session_end_time = datetime.now()
            return True

        except KeyboardInterrupt:
            self.logger.info("Interview interrupted by user")
            return False
        except Exception as e:
            self.logger.error(f"Error during interview: {e}")
            return False

    def _conduct_question_round(
        self,
        question_num: int,
        question: str,
        resource_manager: ResourceManager,
        memory_manager: MemoryManager,
    ) -> bool:
        """
        Conduct a single question round including follow-up.

        Args:
            question_num: Question number
            question: Question text
            resource_manager: Resource manager
            memory_manager: Memory manager

        Returns:
            True if successful, False otherwise
        """
        try:
            # Ask main question
            self.logger.info(f"\nQuestion {question_num}: {question}")
            self.tts_handler.speak_question(question_num, question)

            # Record and transcribe response
            start_time = time.time()
            audio_file = self.audio_handler.record_audio(resource_manager)
            response_time = time.time() - start_time
            self.response_times.append(round(response_time, 2))

            candidate_response = self.audio_handler.transcribe_audio(audio_file)
            self.logger.info(f"Candidate Response: {candidate_response}")

            # Save audio
            save_interview_data(self.candidate_dir, "audio", audio_file)

            # Save response to database
            response_id = None
            if self.db_integration:
                try:
                    response_id = self.db_integration.save_response(
                        question_num,
                        candidate_response,
                        audio_file,
                        response_time,
                        is_follow_up=False,
                    )
                except Exception as e:
                    self.logger.error(f"Failed to save response to database: {e}")

            # Grade the initial response first
            initial_grade = self.interview_engine.grade_response(
                question, candidate_response, candidate_response, self.jd, self.resume
            )
            self.logger.info(f"Initial response grade: {initial_grade}/10")

            # Initialize storage structures
            individual_grades = {"parent": initial_grade, "follow_ups": []}
            follow_up_pairs = []

            # Determine number of follow-ups based on initial grade
            if self.config.adaptive_follow_ups:
                if initial_grade >= self.config.grade_threshold_reduce_followups:
                    num_follow_ups = self.config.min_follow_ups
                    self.logger.info(
                        f"High-quality response (grade {initial_grade}), using minimum follow-ups: {num_follow_ups}"
                    )
                elif initial_grade <= self.config.grade_threshold_increase_followups:
                    num_follow_ups = self.config.max_follow_ups
                    self.logger.info(
                        f"Low-quality response (grade {initial_grade}), using maximum follow-ups: {num_follow_ups}"
                    )
                else:
                    num_follow_ups = random.randint(
                        self.config.min_follow_ups, self.config.max_follow_ups
                    )
                    self.logger.info(
                        f"Average response (grade {initial_grade}), using random follow-ups: {num_follow_ups}"
                    )
            else:
                # Non-adaptive mode - use random
                num_follow_ups = random.randint(
                    self.config.min_follow_ups, self.config.max_follow_ups
                )
                self.logger.info(
                    f"Non-adaptive mode: Will ask {num_follow_ups} follow-up questions"
                )

            # Ask multiple follow-ups
            for follow_up_num in range(num_follow_ups):
                # Generate follow-up based on accumulated context
                context = candidate_response
                for prev_follow_up, prev_response in follow_up_pairs:
                    context += (
                        f"\nFollow-up: {prev_follow_up}\nResponse: {prev_response}"
                    )

                follow_up = self.interview_engine.generate_follow_up(
                    question, context, self.jd, self.resume
                )

                print(f"Follow-up Question {follow_up_num + 1}: {follow_up}")
                self.tts_handler.speak_follow_up(follow_up)

                # Record follow-up response
                follow_up_audio = self.audio_handler.record_audio(resource_manager)
                follow_up_response = self.audio_handler.transcribe_audio(
                    follow_up_audio
                )
                self.logger.info(
                    f"Follow-up Response {follow_up_num + 1}: {follow_up_response}"
                )

                # Grade each follow-up individually
                follow_up_grade = self.interview_engine.grade_response(
                    follow_up,
                    follow_up_response,
                    follow_up_response,
                    self.jd,
                    self.resume,
                )
                self.logger.info(
                    f"Follow-up {follow_up_num + 1} grade: {follow_up_grade}/10"
                )

                # Store follow-up grade
                individual_grades["follow_ups"].append(
                    {
                        "question": follow_up,
                        "response": follow_up_response,
                        "grade": follow_up_grade,
                    }
                )

                # Save follow-up audio
                save_interview_data(self.candidate_dir, "audio", follow_up_audio)

                # Save follow-up to database
                if self.db_integration:
                    try:
                        follow_up_response_id = self.db_integration.save_response(
                            question_num,
                            follow_up_response,
                            follow_up_audio,
                            is_follow_up=True,
                        )
                        # Save the individual follow-up grade
                        if follow_up_response_id:
                            self.db_integration.save_grade(
                                follow_up_response_id, follow_up_grade
                            )
                    except Exception as e:
                        self.logger.error(
                            f"Failed to save follow-up response to database: {e}"
                        )

                # Store this follow-up pair
                follow_up_pairs.append((follow_up, follow_up_response))

            # Calculate final averaged grade
            all_grades = [initial_grade] + [
                fg["grade"] for fg in individual_grades["follow_ups"]
            ]
            final_grade = sum(all_grades) / len(all_grades)
            final_grade = round(final_grade, 2)

            self.logger.info(
                f"Final averaged grade for question {question_num}: {final_grade}/10"
            )
            self.grades.append(final_grade)

            # Save initial grade and final grade to database
            if self.db_integration and response_id:
                try:
                    # Update the main response grade to the final averaged grade
                    self.db_integration.save_grade(response_id, final_grade)
                except Exception as e:
                    self.logger.error(f"Failed to save final grade to database: {e}")

            # Store in database with individual grades
            self._store_responses_in_db(
                question,
                candidate_response,
                follow_up_pairs,
                final_grade,
                individual_grades,
            )

            # Store detailed grading info for metadata
            self.question_response_pairs.append(
                {
                    "question": question,
                    "response": candidate_response,
                    "follow_ups": follow_up_pairs,
                    "grades": individual_grades,  # Add detailed grades
                    "final_grade": final_grade,  # Add final averaged grade
                }
            )

            return True

        except KeyboardInterrupt:
            self.logger.info("Question round interrupted by user")
            return False
        except Exception as e:
            self.logger.error(f"Error in question round: {e}")
            return False

    def _store_responses_in_db(
        self,
        question: str,
        response: str,
        follow_up_pairs: list[tuple[str, str]],
        final_grade: int,
        individual_grades: dict,
    ):
        """Store responses in database with individual grades."""
        try:
            # Store main response with its initial grade and metadata
            self.interview_engine.store_candidate_response_in_db(
                question,
                response,
                individual_grades["parent"],  # Use initial grade, not final
                self.candidate_id,
                is_follow_up=False,
            )
            self.logger.info(
                f"Stored main response with initial grade: {individual_grades['parent']}/10"
            )

            # Store all follow-up responses with their individual grades
            for i, (follow_up, follow_up_response) in enumerate(follow_up_pairs):
                follow_up_grade = individual_grades["follow_ups"][i]["grade"]
                self.interview_engine.store_candidate_response_in_db(
                    follow_up,
                    follow_up_response,
                    follow_up_grade,
                    self.candidate_id,
                    is_follow_up=True,
                )
            self.logger.info(
                f"Stored {len(follow_up_pairs)} follow-up responses with individual grades"
            )

        except Exception as e:
            self.logger.warning(f"Failed to store responses: {e}")

    def finalize_interview(self) -> dict[str, Any]:
        """
        Finalize the interview with grading and saving.

        Returns:
            Dictionary with final results
        """
        try:
            # Log the current state for debugging
            self.logger.info(
                f"Finalizing interview with {len(self.question_response_pairs)} Q&A pairs"
            )
            self.logger.info(f"Number of grades: {len(self.grades)}")

            # Check if interview has any content
            if not self.question_response_pairs:
                self.logger.warning(
                    "No question-response pairs found during finalization!"
                )
                # Return early with error
                return {
                    "success": False,
                    "error": "No interview data found. The interview may not have been conducted.",
                }

            # Calculate results
            average_grade = self.interview_engine.calculate_average_grade(self.grades)
            average_response_time = (
                sum(self.response_times) / len(self.response_times)
                if self.response_times
                else 0
            )

            # Generate overall comment
            candidate_comment = self.interview_engine.generate_overall_comment(
                self.question_response_pairs, self.grades, self.jd, self.resume
            )

            # Save session data
            extra_metadata = {
                "response_times": self.response_times,
                "average_response_time": round(average_response_time, 2),
                "candidate_email": self.candidate_email,
                "parsed_resume_data": self.parsed_resume_data,
            }

            saved_paths = save_interview_session(
                self.candidate_id,
                self.candidate_name,
                self.job_title,
                self.question_response_pairs,
                self.grades,
                average_grade,
                candidate_comment,
                extra_metadata=extra_metadata,
            )

            # Store questions for future use - need to extract just the questions
            questions_list = []
            for qr_pair in self.question_response_pairs:
                questions_list.append(qr_pair["question"])

            self.interview_engine.store_questions_in_db(self.job_title, questions_list)

            # Add questions to database question bank
            if self.db_integration:
                try:
                    count = self.db_integration.add_questions_to_bank(
                        self.job_title,
                        questions_list,  # Changed from [q[0] for q in self.question_response_pairs]
                    )
                    self.logger.info(f"Added {count} questions to database bank")
                except Exception as e:
                    self.logger.error(f"Failed to add questions to database bank: {e}")

            # Find similar candidates
            similar_candidates = self._find_similar_candidates()

            # Save session result to database
            if self.db_integration:
                try:
                    self.db_integration.save_session_result(
                        average_grade=average_grade,
                        ai_feedback=candidate_comment,
                        strengths=[],  # Could extract from comment
                        improvements=[],  # Could extract from comment
                    )
                    self.logger.info("Session result saved to database")
                except Exception as e:
                    self.logger.error(f"Failed to save session result to database: {e}")

            # Deliver final message
            final_message = (
                f"Thank you {self.candidate_name} for participating in the interview. "
                f"Your overall score is {average_grade} out of 10. {candidate_comment}"
            )

            print(f"\n{final_message}")
            self.tts_handler.speak_with_emotion(
                final_message, "serious" if average_grade < 7 else "neutral"
            )

            # Calculate session duration
            if self.session_start_time and self.session_end_time:
                if isinstance(self.session_start_time, datetime) and isinstance(
                    self.session_end_time, datetime
                ):
                    duration = (
                        self.session_end_time - self.session_start_time
                    ).total_seconds()
                else:
                    duration = self.session_end_time - self.session_start_time
            else:
                duration = 0

            return {
                "success": True,
                "candidate_id": self.candidate_id,
                "candidate_name": self.candidate_name,
                "average_grade": average_grade,
                "average_response_time": round(average_response_time, 2),
                "session_duration": round(duration, 2),
                "saved_paths": saved_paths,
                "similar_candidates": similar_candidates,
                "total_questions": len(self.questions),
                "question_response_pairs": self.question_response_pairs,
                "overall_comment": candidate_comment,
            }

        except Exception as e:
            self.logger.error(f"Error finalizing interview: {e}")
            return {"success": False, "error": str(e)}

    def _find_similar_candidates(self) -> list[str]:
        """Find candidates with similar response patterns."""
        try:
            combined_responses = " ".join(
                [qr_pair["response"] for qr_pair in self.question_response_pairs]
            )

            candidates = self.interview_engine.find_similar_candidates_in_db(
                combined_responses, n=3
            )

            if candidates:
                print(
                    f"Found {len(candidates)} candidates with similar response patterns"
                )

            return candidates

        except Exception as e:
            self.logger.error(f"Error finding similar candidates: {e}")
            return []

    def get_session_summary(self) -> dict[str, Any]:
        """
        Get summary of current session state.

        Returns:
            Dictionary with session summary
        """
        return {
            "candidate_id": self.candidate_id,
            "candidate_name": self.candidate_name,
            "job_title": self.job_title,
            "questions_asked": len(self.question_response_pairs),
            "total_questions": len(self.questions),
            "current_average_grade": (
                self.interview_engine.calculate_average_grade(self.grades)
                if self.grades
                else 0
            ),
            "session_active": self.session_start_time is not None,
            "tts_mode": self.tts_handler.get_statistics()["mode"],
        }

    def cleanup(self):
        """Clean up session resources."""
        self.audio_handler.cleanup()
        self.tts_handler.cleanup()

        # End database session if available
        if self.db_integration:
            try:
                self.db_integration.end_session("completed")
            except Exception as e:
                self.logger.error(f"Failed to end database session: {e}")

        self.logger.info("InterviewSession cleanup completed")
