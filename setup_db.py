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
    python setup_db.py --fresh            # Force fresh database creation  
    python setup_db.py --migrate-only     # Only run migrations
    python setup_db.py --validate-only    # Only run validation
    python setup_db.py --help            # Show this help
"""

import argparse
import sys
import logging
from pathlib import Path

# Add current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from db.init_db import initialize_database, validate_database_structure, validate_database_data
from db.config import db_config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('setup_db.log', mode='w')
    ]
)
logger = logging.getLogger(__name__)


def test_database_connection():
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
        from db.database import DatabaseConnection
        db = DatabaseConnection(db_config)
        
        if not db.test_connection():
            logger.error("❌ Database connection test failed")
            return False
            
        logger.info("✅ Database connection successful")
        return True
        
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
        except:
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
        epilog=__doc__
    )
    
    parser.add_argument(
        '--fresh', 
        action='store_true', 
        help='Force fresh database creation (drops existing tables)'
    )
    parser.add_argument(
        '--migrate-only', 
        action='store_true',
        help='Only run database migrations'
    )
    parser.add_argument(
        '--validate-only',
        action='store_true', 
        help='Only run database validation'
    )
    parser.add_argument(
        '--skip-connection-test',
        action='store_true',
        help='Skip initial database connection test'
    )
    
    args = parser.parse_args()
    
    logger.info("🚀 Starting AIPPro Database Setup")
    logger.info("=" * 50)
    
    # Test database connection first (unless skipped)
    if not args.skip_connection_test:
        if not test_database_connection():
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
        logger.error("Common issues:")
        logger.error("1. Database server not running")
        logger.error("2. Incorrect database credentials")
        logger.error("3. Missing database or permissions")
        logger.error("4. Network connectivity issues")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)