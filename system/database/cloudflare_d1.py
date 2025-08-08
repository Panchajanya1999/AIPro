"""
Cloudflare D1 database integration for user authentication.
"""

import asyncio
import hashlib
import hmac
import json
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

import aiohttp
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
import logging

logger = logging.getLogger(__name__)


class CloudflareD1Client:
    """Cloudflare D1 database client for user authentication."""

    def __init__(self):
        self.account_id = os.getenv('CLOUDFLARE_ACCOUNT_ID')
        self.api_token = os.getenv('CLOUDFLARE_API_TOKEN')
        self.database_id = os.getenv('CLOUDFLARE_D1_DATABASE_ID')

        if not all([self.account_id, self.api_token, self.database_id]):
            raise ValueError("Missing Cloudflare D1 configuration")

        self.base_url = f"https://api.cloudflare.com/client/v4/accounts/{self.account_id}/d1/database/{self.database_id}"
        self.headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json"
        }

    async def execute_query(self, sql: str, params: Optional[List[Any]] = None) -> Dict[str, Any]:
        """
        Execute a SQL query on Cloudflare D1.
        
        Args:
            sql: SQL query string
            params: Optional parameters for prepared statements
            
        Returns:
            Query result dictionary
        """
        query_data = {"sql": sql}
        if params:
            query_data["params"] = params

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/query",
                    headers=self.headers,
                    json=query_data
                ) as response:
                    result = await response.json()

                    if not result.get("success", False):
                        errors = result.get("errors", [])
                        logger.error(f"D1 query failed: {errors}")
                        raise Exception(f"D1 query failed: {errors}")

                    return result
        except Exception as e:
            logger.error(f"Failed to execute D1 query: {e}")
            raise

    def hash_password(self, password: str) -> str:
        """Hash password using SHA-256."""
        return hashlib.sha256(password.encode()).hexdigest()

    def verify_password(self, password: str, password_hash: str) -> bool:
        """Verify password against hash."""
        return hmac.compare_digest(self.hash_password(password), password_hash)

    async def create_user(self, email: str, password: str, full_name: str) -> Optional[Dict[str, Any]]:
        """
        Create a new user.
        
        Args:
            email: User email
            password: Plain text password
            full_name: User's full name
            
        Returns:
            User data if successful, None otherwise
        """
        try:
            password_hash = self.hash_password(password)

            sql = """
                INSERT INTO users (email, password_hash, full_name, created_at, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                RETURNING id, email, full_name, created_at, is_active
            """

            result = await self.execute_query(sql, [email, password_hash, full_name])

            if result["result"] and result["result"][0]["results"]:
                user_data = result["result"][0]["results"][0]
                logger.info(f"User created successfully: {email}")
                return user_data

            return None

        except Exception as e:
            logger.error(f"Failed to create user {email}: {e}")
            return None

    async def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """
        Get user by email.
        
        Args:
            email: User email
            
        Returns:
            User data if found, None otherwise
        """
        try:
            sql = "SELECT id, email, password_hash, full_name, created_at, updated_at, is_active FROM users WHERE email = ?"

            result = await self.execute_query(sql, [email])

            if result["result"] and result["result"][0]["results"]:
                return result["result"][0]["results"][0]

            return None

        except Exception as e:
            logger.error(f"Failed to get user {email}: {e}")
            return None

    async def authenticate_user(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Authenticate user with email and password.
        
        Args:
            email: User email
            password: Plain text password
            
        Returns:
            User data (without password_hash) if authenticated, None otherwise
        """
        try:
            user = await self.get_user_by_email(email)

            if not user:
                logger.warning(f"User not found: {email}")
                return None

            if not user.get("is_active", False):
                logger.warning(f"User inactive: {email}")
                return None

            if not self.verify_password(password, user["password_hash"]):
                logger.warning(f"Invalid password for user: {email}")
                return None

            # Remove password_hash from response
            user_safe = {k: v for k, v in user.items() if k != "password_hash"}
            logger.info(f"User authenticated successfully: {email}")
            return user_safe

        except Exception as e:
            logger.error(f"Authentication failed for {email}: {e}")
            return None

    async def update_user_activity(self, user_id: int) -> bool:
        """
        Update user's last activity timestamp.
        
        Args:
            user_id: User ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            sql = "UPDATE users SET updated_at = CURRENT_TIMESTAMP WHERE id = ?"
            result = await self.execute_query(sql, [user_id])
            return result.get("success", False)
        except Exception as e:
            logger.error(f"Failed to update user activity for {user_id}: {e}")
            return False

    async def check_email_exists(self, email: str) -> bool:
        """
        Check if email already exists in database.
        
        Args:
            email: Email to check
            
        Returns:
            True if email exists, False otherwise
        """
        try:
            user = await self.get_user_by_email(email)
            return user is not None
        except Exception as e:
            logger.error(f"Failed to check email existence {email}: {e}")
            return False


# Singleton instance
_d1_client = None

def get_d1_client() -> CloudflareD1Client:
    """Get singleton D1 client instance."""
    global _d1_client
    if _d1_client is None:
        _d1_client = CloudflareD1Client()
    return _d1_client
