"""
Utility functions for the HVAC scraper.
Includes delays, retry logic, logging setup, and validation helpers.
"""
import asyncio
import random
import logging
import re
from functools import wraps
from typing import Optional, Callable, Any
from logging.handlers import RotatingFileHandler
from pathlib import Path

import config


def random_delay(min_sec: float = 3.0, max_sec: float = 8.0) -> float:
    """
    Generate a random delay with jitter for human-like behavior.

    Args:
        min_sec: Minimum delay in seconds
        max_sec: Maximum delay in seconds

    Returns:
        Random delay value in seconds
    """
    delay = random.uniform(min_sec, max_sec)
    jitter = random.uniform(-0.3, 0.3)
    return max(0, delay + jitter)


async def async_random_delay(min_sec: float = 3.0, max_sec: float = 8.0):
    """
    Async version of random_delay that actually sleeps.

    Args:
        min_sec: Minimum delay in seconds
        max_sec: Maximum delay in seconds
    """
    delay = random_delay(min_sec, max_sec)
    await asyncio.sleep(delay)


def retry(max_attempts: int = 3, delays: list = None, exceptions: tuple = (Exception,)):
    """
    Decorator for retrying async functions with exponential backoff.

    Args:
        max_attempts: Maximum number of retry attempts
        delays: List of delay durations for each retry (default: [5, 15, 30])
        exceptions: Tuple of exception types to catch

    Example:
        @retry(max_attempts=3, delays=[5, 15, 30], exceptions=(TimeoutError,))
        async def fetch_data():
            ...
    """
    if delays is None:
        delays = [5, 15, 30]

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            last_exception = None

            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        delay_time = delays[min(attempt, len(delays) - 1)]
                        logging.warning(
                            f"{func.__name__} failed (attempt {attempt + 1}/{max_attempts}): {e}. "
                            f"Retrying in {delay_time}s..."
                        )
                        await asyncio.sleep(delay_time)
                    else:
                        logging.error(
                            f"{func.__name__} failed after {max_attempts} attempts: {e}"
                        )

            raise last_exception

        return wrapper
    return decorator


def setup_logging(log_file: Path = config.LOG_FILE, error_log_file: Path = config.ERROR_LOG_FILE):
    """
    Set up logging with rotating file handlers for info and error logs.

    Args:
        log_file: Path to main log file
        error_log_file: Path to error-only log file
    """
    # Create formatters
    formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Root logger
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    # Clear existing handlers
    logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Main log file handler (INFO and above, rotating at 10MB)
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # Error log file handler (ERROR and above only)
    error_handler = RotatingFileHandler(
        error_log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    logger.addHandler(error_handler)

    logging.info("Logging initialized")


def normalize_phone(phone_text: Optional[str]) -> Optional[str]:
    """
    Normalize phone number to consistent format for deduplication.

    Args:
        phone_text: Raw phone number string

    Returns:
        Normalized phone number (digits only) or None
    """
    if not phone_text:
        return None

    # Extract digits only
    digits = re.sub(r'\D', '', phone_text)

    # US phone numbers should be 10 digits (or 11 with country code)
    if len(digits) == 11 and digits[0] == '1':
        digits = digits[1:]  # Remove country code

    if len(digits) == 10:
        return digits

    return None  # Invalid phone number


def extract_zip_code(address: Optional[str]) -> Optional[str]:
    """
    Extract ZIP code from address string.

    Args:
        address: Full address string

    Returns:
        5-digit ZIP code or None
    """
    if not address:
        return None

    # Look for 5-digit ZIP code (with optional 4-digit extension)
    match = re.search(r'\b(\d{5})(?:-\d{4})?\b', address)

    if match:
        return match.group(1)

    return None


def validate_business_data(business_dict: dict) -> bool:
    """
    Validate that critical business fields are present.

    Args:
        business_dict: Business data as dictionary

    Returns:
        True if valid, False otherwise
    """
    critical_fields = ['name', 'city']

    for field in critical_fields:
        if not business_dict.get(field):
            logging.warning(f"Business missing critical field: {field}")
            return False

    # Phone is highly desired but not absolutely required
    if not business_dict.get('phone'):
        logging.warning(f"Business '{business_dict.get('name')}' missing phone number")

    return True


def format_search_query(query: str, city: str) -> str:
    """
    Format search query for Google Maps.

    Args:
        query: Base search query (e.g., "HVAC contractor")
        city: City name

    Returns:
        Formatted search query
    """
    return f"{query}, {city}, CA"
