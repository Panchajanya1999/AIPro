# db/init_db.py

"""
Database initialization script for AIPPro
Run this to set up the database tables and initial data
"""

import logging
import os
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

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


def validate_database_structure() -> bool:
    """Validate that all expected tables and constraints exist"""
    try:
        with get_session() as session:
            inspector = inspect(session.bind)
            tables = inspector.get_table_names()

            # Check for required tables
            required_tables = {
                "organizations",
                "candidates",
                "job_descriptions",
                "interview_sessions",
                "interview_questions",
                "candidate_responses",
                "response_grades",
                "session_results",
                "question_bank",
                "candidate_similarities",
            }

            missing_tables = required_tables - set(tables)
            if missing_tables:
                logger.error(f"Missing required tables: {missing_tables}")
                return False

            # Validate key constraints and columns
            try:
                # Test that we can create a basic query on each table
                for table in required_tables:
                    session.execute(text(f"SELECT 1 FROM {table} LIMIT 1"))

                logger.info("Database structure validation passed")
                return True

            except SQLAlchemyError as e:
                logger.error(f"Database structure validation failed: {e}")
                return False

    except SQLAlchemyError as e:
        logger.error(f"Could not validate database structure: {e}")
        return False


def validate_database_data() -> bool:
    """Validate that required seed data exists"""
    try:
        with get_session() as session:
            from db.crud import get_organization_by_name

            # Check if default organization exists
            org = get_organization_by_name(session, DEFAULT_ORG_NAME)
            if not org:
                logger.error("Default organization not found")
                return False

            logger.info("Database data validation passed")
            return True

    except SQLAlchemyError as e:
        logger.error(f"Database data validation failed: {e}")
        return False


def check_database_exists() -> bool:
    """Check if database has any tables"""
    try:
        with get_session() as session:
            inspector = inspect(session.bind)
            tables = inspector.get_table_names()
            return len(tables) > 0
    except SQLAlchemyError:
        return False


def run_migrations():
    """Run Alembic migrations"""
    try:
        # Path to alembic.ini
        alembic_cfg_path = Path(__file__).parent / "alembic.ini"
        alembic_cfg = Config(str(alembic_cfg_path))

        # Set the script location to migrations directory
        migrations_dir = Path(__file__).parent / "migrations"
        alembic_cfg.set_main_option("script_location", str(migrations_dir))

        # Set database URL from config
        alembic_cfg.set_main_option("sqlalchemy.url", db_config.sync_url)

        # Run upgrade to latest
        command.upgrade(alembic_cfg, "head")
        logger.info("Database migrations completed successfully")
        return True
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        return False


def create_fresh_database():
    """Create fresh database tables without migrations"""
    try:
        init_db(create_tables=True)
        logger.info("Fresh database tables created successfully")

        # Mark database as up-to-date with latest migration
        try:
            alembic_cfg_path = Path(__file__).parent / "alembic.ini"
            alembic_cfg = Config(str(alembic_cfg_path))
            migrations_dir = Path(__file__).parent / "migrations"
            alembic_cfg.set_main_option("script_location", str(migrations_dir))
            alembic_cfg.set_main_option("sqlalchemy.url", db_config.sync_url)

            # Stamp the database with the current revision
            command.stamp(alembic_cfg, "head")
            logger.info("Database stamped with current revision")
        except Exception as e:
            logger.warning(f"Could not stamp database with migration version: {e}")

        return True
    except SQLAlchemyError as e:
        logger.error(f"Failed to create tables: {e}")
        return False


def initialize_database():
    """Initialize database with tables and seed data"""
    logger.info("Starting database initialization...")

    try:
        # Validate configuration
        if not db_config.validate():
            logger.error("Invalid database configuration")
            return False

        # Check if database already exists
        db_exists = check_database_exists()

        if db_exists:
            logger.info("Existing database detected, running migrations...")
            if not run_migrations():
                logger.error("Migration failed, aborting initialization")
                return False
        else:
            logger.info("No existing database found, creating fresh database...")
            if not create_fresh_database():
                logger.error("Failed to create fresh database")
                return False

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

                logger.info(
                    f"Added {len(sample_questions)} sample questions to the bank"
                )

        # Validate database structure and data
        if not validate_database_structure():
            logger.error("Database structure validation failed")
            return False

        if not validate_database_data():
            logger.error("Database data validation failed")
            return False

        logger.info("Database initialization complete!")
        logger.info("All validations passed - database is ready for use")
        return True

    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        logger.error("This could be due to:")
        logger.error("1. Invalid database credentials or connection issues")
        logger.error("2. Database server not running")
        logger.error("3. Missing database or insufficient permissions")
        logger.error("4. Migration conflicts or schema issues")
        return False


if __name__ == "__main__":
    success = initialize_database()
    sys.exit(0 if success else 1)
