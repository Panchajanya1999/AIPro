#!/usr/bin/env python3
"""
Setup script for AIPPro Backend Database

This script sets up the database for new deployments by:
1. Checking database connectivity
2. Creating tables via migrations or fresh install
3. Setting up initial data (organizations, sample questions)
4. Validating the setup

Usage:
    python setup_db.py                    # Full setup with validation
    python setup_db.py --auto-create-db   # Auto-create database if missing
    python setup_db.py --fresh            # Force fresh database creation
    python setup_db.py --migrate-only     # Only run migrations
    python setup_db.py --validate-only    # Only run validation
    python setup_db.py --help            # Show this help
"""

import argparse
import logging
import os
import subprocess
import sys
from pathlib import Path

# Add current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from db.config import db_config
from db.init_db import (
    initialize_database,
    validate_database_data,
    validate_database_structure,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("setup_db.log", mode="w")],
)
logger = logging.getLogger(__name__)


def run_postgres_setup():
    """Run the setup_postgres.sh script to create database"""
    setup_script = Path(__file__).parent / "db" / "setup_postgres.sh"

    if not setup_script.exists():
        logger.error(f"❌ Setup script not found: {setup_script}")
        return False

    # Make sure the script is executable
    os.chmod(setup_script, 0o755)

    logger.info("🔧 Running PostgreSQL setup script...")
    logger.info("This will create the database and user if they don't exist.")
    logger.info("You may be prompted for your sudo password.")

    try:
        # Run the setup script
        result = subprocess.run(
            [str(setup_script)],
            capture_output=True,
            text=True,
            env={
                **os.environ,
                "DB_NAME": db_config.name,
                "DB_USER": db_config.user,
                "DB_PASSWORD": db_config.password,
                "DB_HOST": db_config.host,
                "DB_PORT": str(db_config.port),
            },
        )

        if result.returncode == 0:
            logger.info("✅ PostgreSQL setup completed successfully")
            logger.info(result.stdout)
            return True
        else:
            logger.error("❌ PostgreSQL setup failed")
            logger.error(result.stderr)
            return False

    except Exception as e:
        logger.error(f"❌ Error running setup script: {e}")
        return False


def test_database_connection(auto_create=False):  # noqa: PT028
    """Test database connection before proceeding"""
    logger.info("Testing database connection...")

    if not db_config.validate():
        logger.error("❌ Database configuration validation failed")
        logger.error("Please check your environment variables:")
        logger.error("- DB_HOST")
        logger.error("- DB_PORT")
        logger.error("- DB_NAME")
        logger.error("- DB_USER")
        logger.error("- DB_PASSWORD")
        return False

    try:
        import psycopg2

        from db.database import DatabaseConnection

        db = DatabaseConnection(db_config)

        if not db.test_connection():
            logger.error("❌ Database connection test failed")
            return False

        logger.info("✅ Database connection successful")
        return True

    except psycopg2.OperationalError as e:
        error_msg = str(e).lower()

        # Check if database doesn't exist
        if "does not exist" in error_msg and db_config.name in error_msg:
            logger.warning(f"⚠️  Database '{db_config.name}' does not exist")

            # Auto-create if flag is set, otherwise prompt
            if auto_create:
                logger.info("🔄 Auto-creating database...")
                create_db = True
            else:
                # Ask user if they want to create it
                response = (
                    input("\nWould you like to create the database now? (yes/no): ")
                    .lower()
                    .strip()
                )
                create_db = response in ["yes", "y"]

            if create_db:
                if run_postgres_setup():
                    logger.info("🔄 Retrying database connection...")
                    # Retry the connection
                    try:
                        db = DatabaseConnection(db_config)
                        if db.test_connection():
                            logger.info("✅ Database connection successful after setup")
                            return True
                    except Exception as retry_e:
                        logger.error(
                            f"❌ Connection still failed after setup: {retry_e}"
                        )
                        return False
                else:
                    logger.error("❌ Database creation failed")
                    return False
            else:
                logger.info("Please create the database manually:")
                logger.info("   Run: ./db/setup_postgres.sh")
                logger.info(
                    f"   Or create database '{db_config.name}' with user '{db_config.user}'"
                )
                logger.info("   Or run: python setup_db.py --auto-create-db")
                return False

        # Check if it's an authentication error
        elif (
            "authentication failed" in error_msg
            or "password authentication failed" in error_msg
        ):
            logger.error("❌ Database authentication failed")
            logger.error("Please check your database credentials in .env file:")
            logger.error(f"- DB_USER={db_config.user}")
            logger.error("- DB_PASSWORD=<your_password>")
            return False

        # Check if PostgreSQL is not running
        elif "could not connect to server" in error_msg:
            logger.error("❌ Could not connect to PostgreSQL server")
            logger.error("Please ensure PostgreSQL is running:")
            logger.error("- On Linux: sudo systemctl start postgresql")
            logger.error("- On macOS: brew services start postgresql")
            logger.error(f"- Connection details: {db_config.host}:{db_config.port}")
            return False

        else:
            logger.error(f"❌ Database connection error: {e}")
            return False

    except Exception as e:
        logger.error(f"❌ Database connection error: {e}")
        return False


def setup_fresh_database():
    """Set up a completely fresh database"""
    logger.info("🔄 Setting up fresh database...")

    try:
        from db.database import DatabaseConnection

        db = DatabaseConnection(db_config)

        # Drop existing tables (if any)
        try:
            db.drop_tables()
            logger.info("Dropped existing tables")
        except Exception:
            pass  # Tables might not exist

        # Run full initialization
        if initialize_database():
            logger.info("✅ Fresh database setup completed successfully")
            return True
        else:
            logger.error("❌ Fresh database setup failed")
            return False

    except Exception as e:
        logger.error(f"❌ Fresh database setup error: {e}")
        return False


def setup_with_migrations():
    """Set up database using migrations (default behavior)"""
    logger.info("🔄 Setting up database with migrations...")

    if initialize_database():
        logger.info("✅ Database setup with migrations completed successfully")
        return True
    else:
        logger.error("❌ Database setup with migrations failed")
        return False


def run_validation_only():
    """Only run database validation"""
    logger.info("🔍 Running database validation...")

    structure_ok = validate_database_structure()
    data_ok = validate_database_data()

    if structure_ok and data_ok:
        logger.info("✅ Database validation passed")
        return True
    else:
        logger.error("❌ Database validation failed")
        return False


def main():
    """Main setup function"""
    parser = argparse.ArgumentParser(
        description="Setup AIPPro Backend Database",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    parser.add_argument(
        "--fresh",
        action="store_true",
        help="Force fresh database creation (drops existing tables)",
    )
    parser.add_argument(
        "--migrate-only", action="store_true", help="Only run database migrations"
    )
    parser.add_argument(
        "--validate-only", action="store_true", help="Only run database validation"
    )
    parser.add_argument(
        "--skip-connection-test",
        action="store_true",
        help="Skip initial database connection test",
    )
    parser.add_argument(
        "--auto-create-db",
        action="store_true",
        help="Automatically create database if it doesn't exist (no prompt)",
    )

    args = parser.parse_args()

    logger.info("🚀 Starting AIPPro Database Setup")
    logger.info("=" * 50)

    # Test database connection first (unless skipped)
    if not args.skip_connection_test and not test_database_connection(
        auto_create=args.auto_create_db
    ):
        logger.error("❌ Database setup aborted due to connection issues")
        return 1

    # Execute based on arguments
    success = False

    if args.validate_only:
        success = run_validation_only()
    elif args.fresh:
        success = setup_fresh_database()
    elif args.migrate_only:
        success = setup_with_migrations()
    else:
        # Default: full setup with migrations
        success = setup_with_migrations()

    # Final status
    logger.info("=" * 50)
    if success:
        logger.info("🎉 Database setup completed successfully!")
        logger.info("Your AIPPro backend is ready to use.")
        return 0
    else:
        logger.error("💥 Database setup failed!")
        logger.error("Please check the logs above for details.")
        logger.error("")
        logger.error("Common issues and solutions:")
        logger.error("1. Database doesn't exist:")
        logger.error("   - Run: python setup_db.py --auto-create-db")
        logger.error("   - Or manually: ./db/setup_postgres.sh")
        logger.error("2. PostgreSQL not running:")
        logger.error("   - Linux: sudo systemctl start postgresql")
        logger.error("   - macOS: brew services start postgresql")
        logger.error("3. Wrong credentials:")
        logger.error("   - Check your .env file")
        logger.error("   - Ensure DB_USER and DB_PASSWORD are correct")
        logger.error("4. Network issues:")
        logger.error("   - Check DB_HOST and DB_PORT in .env")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
