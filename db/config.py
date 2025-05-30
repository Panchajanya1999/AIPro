# db/config.py

import os
from typing import Optional
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass
class DatabaseConfig:
    """Database configuration settings"""
    
    # Database connection
    host: str = os.getenv("DB_HOST", "localhost")
    port: int = int(os.getenv("DB_PORT", "5432"))
    database: str = os.getenv("DB_NAME", "aippro")
    user: str = os.getenv("DB_USER", "aippro_user")
    password: str = os.getenv("DB_PASSWORD", "aippro_password")
    
    # Connection pool settings
    pool_min_size: int = int(os.getenv("DB_POOL_MIN_SIZE", "5"))
    pool_max_size: int = int(os.getenv("DB_POOL_MAX_SIZE", "20"))
    
    # Options
    echo: bool = os.getenv("DB_ECHO", "false").lower() == "true"
    
    @property
    def sync_url(self) -> str:
        """Get synchronous database URL"""
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
    
    @property
    def async_url(self) -> str:
        """Get asynchronous database URL"""
        return f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
    
    def validate(self) -> bool:
        """Validate database configuration"""
        errors = []
        
        if not self.user:
            errors.append("DB_USER is required")
        if not self.password:
            errors.append("DB_PASSWORD is required")
        if not self.database:
            errors.append("DB_NAME is required")
            
        if errors:
            print("Database configuration errors:")
            for error in errors:
                print(f"  - {error}")
            return False
            
        return True

# Singleton instance
db_config = DatabaseConfig()
