# db/database.py

import logging
from contextlib import contextmanager
from typing import Generator, Optional

from sqlalchemy import create_engine, pool
from sqlalchemy import create_engine, pool, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.engine import Engine

from .config import db_config
from .models import Base

logger = logging.getLogger(__name__)


class DatabaseConnection:
    """Manages database connections and sessions"""
    
    def __init__(self, config=None):
        """Initialize database connection
        
        Args:
            config: DatabaseConfig instance (uses default if None)
        """
        self.config = config or db_config
        self._engine: Optional[Engine] = None
        self._session_factory: Optional[sessionmaker] = None
        
    @property
    def engine(self) -> Engine:
        """Get or create database engine"""
        if self._engine is None:
            self._engine = create_engine(
                self.config.sync_url,
                echo=self.config.echo,
                pool_size=self.config.pool_min_size,
                max_overflow=self.config.pool_max_size - self.config.pool_min_size,
                pool_pre_ping=True,  # Verify connections before using
                pool_recycle=3600,   # Recycle connections after 1 hour
            )
            logger.info("Database engine created")
        return self._engine
    
    @property
    def session_factory(self) -> sessionmaker:
        """Get or create session factory"""
        if self._session_factory is None:
            self._session_factory = sessionmaker(
                bind=self.engine,
                autocommit=False,
                autoflush=False,
                expire_on_commit=False
            )
            logger.info("Session factory created")
        return self._session_factory
    
    def create_tables(self):
        """Create all database tables"""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database tables created successfully")
        except SQLAlchemyError as e:
            logger.error(f"Error creating tables: {e}")
            raise
    
    def drop_tables(self):
        """Drop all database tables (use with caution!)"""
        try:
            Base.metadata.drop_all(bind=self.engine)
            logger.warning("All database tables dropped")
        except SQLAlchemyError as e:
            logger.error(f"Error dropping tables: {e}")
            raise
    
    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """Get a database session with automatic cleanup
        
        Yields:
            Session: SQLAlchemy session
        """
        session = self.session_factory()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Session error: {e}")
            raise
        finally:
            session.close()
    
    def test_connection(self) -> bool:
        """Test database connection
        
        Returns:
            bool: True if connection successful
        """
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("SELECT 1"))
                result.fetchone()
            logger.info("Database connection test successful")
            return True
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False
    
    def get_table_stats(self) -> dict:
        """Get statistics about database tables
        
        Returns:
            dict: Table names and row counts
        """
        stats = {}
        try:
            with self.get_session() as session:
                for table in Base.metadata.tables.keys():
                    count = session.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
                    stats[table] = count
        except Exception as e:
            logger.error(f"Error getting table stats: {e}")
        return stats
    
    def close(self):
        """Close database connections"""
        if self._engine:
            self._engine.dispose()
            logger.info("Database connections closed")
            self._engine = None
            self._session_factory = None


# Global database instance
_db_connection: Optional[DatabaseConnection] = None


def get_db() -> DatabaseConnection:
    """Get global database connection instance
    
    Returns:
        DatabaseConnection: Global database instance
    """
    global _db_connection
    if _db_connection is None:
        _db_connection = DatabaseConnection()
    return _db_connection


def init_db(create_tables: bool = True) -> DatabaseConnection:
    """Initialize database
    
    Args:
        create_tables: Whether to create tables
        
    Returns:
        DatabaseConnection: Initialized database instance
    """
    db = get_db()
    
    # Validate configuration
    if not db.config.validate():
        raise ValueError("Invalid database configuration")
    
    # Test connection
    if not db.test_connection():
        raise ConnectionError("Failed to connect to database")
    
    # Create tables if requested
    if create_tables:
        db.create_tables()
    
    # Log table statistics
    stats = db.get_table_stats()
    logger.info(f"Database initialized. Tables: {stats}")
    
    return db


# Context manager for database sessions
@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Get database session using global connection
    
    Yields:
        Session: SQLAlchemy session
    """
    db = get_db()
    with db.get_session() as session:
        yield session
