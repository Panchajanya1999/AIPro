# db/init_db.py

"""
Database initialization script for AIPPro
Run this to set up the database tables and initial data
"""

import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from db import get_session, init_db
from db.config import db_config
from db.crud import add_to_question_bank, create_organization

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Organization configuration from environment
DEFAULT_ORG_NAME = os.getenv("DEFAULT_ORG_NAME", "Default Organization")
DEFAULT_ORG_DESCRIPTION = os.getenv(
    "DEFAULT_ORG_DESCRIPTION", "Default organization for AIPPro"
)
DEFAULT_ORG_MAX_QUESTIONS = int(os.getenv("DEFAULT_ORG_MAX_QUESTIONS", "20"))
DEFAULT_ORG_DEFAULT_QUESTIONS = int(os.getenv("DEFAULT_ORG_DEFAULT_QUESTIONS", "5"))


def initialize_database():
    """Initialize database with tables and seed data"""
    logger.info("Starting database initialization...")

    # Validate configuration
    if not db_config.validate():
        logger.error("Invalid database configuration")
        return False

    try:
        # Initialize database and create tables
        db = init_db(create_tables=True)
        logger.info("Database tables created successfully")

        # Create default organization
        with get_session() as session:
            # Check if default organization already exists
            from db.crud import get_organization_by_name

            org = get_organization_by_name(session, DEFAULT_ORG_NAME)
            if not org:
                org = create_organization(
                    session,
                    name=DEFAULT_ORG_NAME,
                    settings={
                        "description": DEFAULT_ORG_DESCRIPTION,
                        "interview_modes": ["standard", "technical", "behavioral"],
                        "max_questions": DEFAULT_ORG_MAX_QUESTIONS,
                        "default_question_count": DEFAULT_ORG_DEFAULT_QUESTIONS,
                    },
                )
                logger.info(f"Created default organization: {org.name}")
            else:
                logger.info(f"Using existing organization: {org.name}")

            # Add some sample questions to the bank
            sample_questions = [
                # Technical questions
                (
                    "Software Developer",
                    "Can you explain the difference between a list and a tuple in Python?",
                    "technical",
                    3,
                ),
                (
                    "Software Developer",
                    "What is your experience with microservices architecture?",
                    "technical",
                    5,
                ),
                (
                    "Software Developer",
                    "How do you ensure code quality in your projects?",
                    "technical",
                    4,
                ),
                # Behavioral questions
                (
                    "Any",
                    "Tell me about a time when you had to work under pressure.",
                    "behavioral",
                    4,
                ),
                (
                    "Any",
                    "How do you handle conflicts with team members?",
                    "behavioral",
                    5,
                ),
                (
                    "Any",
                    "Describe a challenging problem you solved recently.",
                    "behavioral",
                    5,
                ),
                # General questions
                ("Any", "Why are you interested in this position?", "general", 2),
                ("Any", "Where do you see yourself in 5 years?", "general", 3),
                (
                    "Any",
                    "What are your greatest strengths and weaknesses?",
                    "general",
                    3,
                ),
            ]

            for role, question, category, difficulty in sample_questions:
                add_to_question_bank(
                    session,
                    job_role=role,
                    question_text=question,
                    organization_id=org.id,
                    question_category=category,
                    difficulty_level=difficulty,
                )

            logger.info(f"Added {len(sample_questions)} sample questions to the bank")

        # Get final statistics
        stats = db.get_table_stats()
        logger.info("Database initialization complete!")
        logger.info(f"Table statistics: {stats}")

        return True

    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        return False


if __name__ == "__main__":
    success = initialize_database()
    sys.exit(0 if success else 1)
