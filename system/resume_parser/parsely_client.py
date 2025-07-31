import logging
import os
import time
from typing import Any, Optional

import aiohttp
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class ParselyServiceError(Exception):
    """Base exception for Parsely service errors"""

    pass


class ParselyTimeoutError(ParselyServiceError):
    """Exception raised when Parsely service times out"""

    pass


class ParselyConnectionError(ParselyServiceError):
    """Exception raised when connection to Parsely service fails"""

    pass


class ParselyAPIError(ParselyServiceError):
    """Exception raised when Parsely API returns an error response"""

    pass


class ParselyClient:
    """Client for interacting with parsely.panchajanya.dev resume parsing API"""

    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: Optional[int] = None,
        retry_total: Optional[int] = None,
        retry_backoff_factor: Optional[float] = None,
        logger: Optional[logging.Logger] = None,
    ):
        # Use environment variables with sensible defaults
        self.base_url = base_url or os.getenv(
            "PARSELY_BASE_URL", "https://parsely.panchajanya.dev"
        )
        self.timeout = timeout or int(os.getenv("PARSELY_API_TIMEOUT", "120"))
        self.logger = logger or logging.getLogger(__name__)

        # TODO: Add API authentication when Parsely service implements it
        # self.api_key = os.getenv("PARSELY_API_KEY", "")

        # Configurable retry settings
        retry_total = retry_total or int(os.getenv("PARSELY_RETRY_TOTAL", "3"))
        retry_backoff_factor = retry_backoff_factor or float(
            os.getenv("PARSELY_RETRY_BACKOFF_FACTOR", "1.0")
        )

        # Setup session with retries
        self.session = requests.Session()
        retry_strategy = Retry(
            total=retry_total,
            backoff_factor=retry_backoff_factor,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def parse_resume(
        self, file_path: str, parser: str = "openai", dpi: int = 400
    ) -> dict[str, Any]:
        """
        Parse a resume file using the Parsely API

        Args:
            file_path: Path to the resume file
            parser: Parser to use (default: "openai")
            dpi: DPI for OCR processing (default: 400)

        Returns:
            Parsed resume data as dictionary
        """
        # Validate input parameters
        if not file_path or not os.path.exists(file_path):
            raise ValueError(f"Invalid file path: {file_path}")

        if not os.path.isfile(file_path):
            raise ValueError(f"Path is not a file: {file_path}")

        try:
            # Sanitize file path for logging (only show filename)
            safe_filename = os.path.basename(file_path)
            self.logger.info(f"Parsing resume: {safe_filename}")

            # Prepare the request
            url = f"{self.base_url}/api/v1/extract"

            with open(file_path, "rb") as f:
                files = {"file": f}
                data = {"parser": parser, "dpi": str(dpi)}

                # Make the request with configurable timeout
                response = self.session.post(
                    url, files=files, data=data, timeout=self.timeout
                )

            # Check response
            if response.status_code == 200:
                result = response.json()

                # Validate response structure
                if not isinstance(result, dict):
                    raise ParselyAPIError(
                        "Invalid response format: expected dictionary"
                    )

                # Check for required fields in response
                if "success" in result and not result["success"]:
                    error_msg = result.get("message", "Unknown error")
                    raise ParselyAPIError(f"Resume parsing failed: {error_msg}")

                # Validate that we have data
                if "data" not in result and "personal_info" not in result:
                    self.logger.warning("Response missing expected data fields")

                self.logger.info("Resume parsed successfully")
                return result
            else:
                self.logger.error(
                    f"Resume parsing failed with status {response.status_code}: {response.text}"
                )
                raise ParselyAPIError(f"Resume parsing failed: {response.status_code}")

        except requests.exceptions.Timeout:
            self.logger.error("Resume parsing timed out")
            raise ParselyTimeoutError(
                f"Resume parsing timed out after {self.timeout} seconds"
            ) from None
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Request error during resume parsing: {e}")
            raise ParselyConnectionError(
                f"Failed to connect to resume parser: {e}"
            ) from e
        except Exception as e:
            self.logger.error(f"Error parsing resume: {e}")
            raise

    async def parse_resume_async(
        self, file_path: str, parser: str = "openai", dpi: int = 400
    ) -> dict[str, Any]:
        """
        Parse a resume file using the Parsely API (async version)

        Args:
            file_path: Path to the resume file
            parser: Parser to use (default: "openai")
            dpi: DPI for OCR processing (default: 400)

        Returns:
            Parsed resume data as dictionary
        """
        # Validate input parameters
        if not file_path or not os.path.exists(file_path):
            raise ValueError(f"Invalid file path: {file_path}")

        if not os.path.isfile(file_path):
            raise ValueError(f"Path is not a file: {file_path}")

        try:
            # Sanitize file path for logging (only show filename)
            safe_filename = os.path.basename(file_path)
            self.logger.info(f"Parsing resume: {safe_filename}")

            # Prepare the request
            url = f"{self.base_url}/api/v1/extract"

            async with aiohttp.ClientSession() as session:
                with open(file_path, "rb") as f:
                    data = aiohttp.FormData()
                    data.add_field("file", f, filename=file_path.split("/")[-1])
                    data.add_field("parser", parser)
                    data.add_field("dpi", str(dpi))

                    # Make the request with configurable timeout
                    async with session.post(
                        url,
                        data=data,
                        timeout=aiohttp.ClientTimeout(total=self.timeout),
                    ) as response:
                        if response.status == 200:
                            result = await response.json()

                            # Validate response structure
                            if not isinstance(result, dict):
                                raise ParselyAPIError(
                                    "Invalid response format: expected dictionary"
                                )

                            # Check for required fields in response
                            if "success" in result and not result["success"]:
                                error_msg = result.get("message", "Unknown error")
                                raise ParselyAPIError(
                                    f"Resume parsing failed: {error_msg}"
                                )

                            # Validate that we have data
                            if "data" not in result and "personal_info" not in result:
                                self.logger.warning(
                                    "Response missing expected data fields"
                                )

                            self.logger.info("Resume parsed successfully")
                            return result
                        else:
                            error_text = await response.text()
                            self.logger.error(
                                f"Resume parsing failed with status {response.status}: {error_text}"
                            )
                            raise ParselyAPIError(
                                f"Resume parsing failed: {response.status}"
                            )

        except aiohttp.ClientTimeout:
            self.logger.error("Resume parsing timed out")
            raise ParselyTimeoutError(
                f"Resume parsing timed out after {self.timeout} seconds"
            ) from None
        except aiohttp.ClientError as e:
            self.logger.error(f"Request error during resume parsing: {e}")
            raise ParselyConnectionError(
                f"Failed to connect to resume parser: {e}"
            ) from e
        except Exception as e:
            self.logger.error(f"Error parsing resume: {e}")
            raise

    def extract_key_info(self, parsed_data: dict[str, Any]) -> dict[str, Any]:
        """
        Extract key information from parsed resume data

        Args:
            parsed_data: Full parsed resume data

        Returns:
            Dictionary with key information (name, email, etc.)
        """
        personal_info = parsed_data.get("personal_info", {})

        return {
            "name": personal_info.get("name", "Unknown"),
            "email": personal_info.get("email", ""),
            "phone": personal_info.get("phone", ""),
            "location": personal_info.get("location", ""),
            "linkedin": personal_info.get("linkedin", ""),
            "github": personal_info.get("github", ""),
            "summary": parsed_data.get("summary", ""),
            "skills": parsed_data.get("skills", {}),
        }
