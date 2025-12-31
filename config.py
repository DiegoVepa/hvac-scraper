"""
Configuration settings for the HVAC scraper.
Contains cities, search queries, scraper settings, and file paths.
"""
import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).parent

# Priority cities for Phase 1 (20 cities)
CITIES = [
    "Los Angeles",
    "San Diego",
    "San Jose",
    "San Francisco",
    "Fresno",
    "Sacramento",
    "Long Beach",
    "Oakland",
    "Bakersfield",
    "Anaheim",
    "Santa Ana",
    "Riverside",
    "Stockton",
    "Irvine",
    "Chula Vista",
    "Fremont",
    "San Bernardino",
    "Modesto",
    "Fontana",
    "Santa Clarita",
]

# Search queries (3 variants for comprehensive coverage)
SEARCH_QUERIES = [
    "HVAC contractor",
    "air conditioning repair",
    "heating and cooling",
]

# Scraper settings
SCRAPER_SETTINGS = {
    # Delays (in seconds)
    "delay_min": 3,
    "delay_max": 8,
    "scroll_delay_min": 1,
    "scroll_delay_max": 2,
    "break_interval": 10,  # Take break every N searches
    "break_duration_min": 20,
    "break_duration_max": 30,

    # Retry settings
    "max_retries": 3,
    "retry_delays": [5, 15, 30],  # Exponential backoff delays

    # Extraction settings
    "rating_threshold": 4.0,  # Click into listing if rating >= this value
    "incremental_save_batch": 50,  # Save to Excel every N records

    # Browser settings
    "headless": False,  # Set to True for production, False for debugging
    "timeout": 10000,  # Timeout in milliseconds
}

# Randomized viewports
VIEWPORTS = [
    {"width": 1920, "height": 1080},
    {"width": 1366, "height": 768},
    {"width": 1536, "height": 864},
    {"width": 1440, "height": 900},
]

# Randomized user agents
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
]

# File paths
OUTPUT_DIR = BASE_DIR / "output"
LOGS_DIR = BASE_DIR / "logs"
CHECKPOINTS_DIR = BASE_DIR / "checkpoints"

OUTPUT_FILE = OUTPUT_DIR / "hvac_leads_california.xlsx"
LOG_FILE = LOGS_DIR / "scraper.log"
ERROR_LOG_FILE = LOGS_DIR / "errors.log"
CHECKPOINT_FILE = CHECKPOINTS_DIR / "progress.json"

# Create directories if they don't exist
OUTPUT_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)
CHECKPOINTS_DIR.mkdir(exist_ok=True)

# Google Maps selectors (may need updates if Google changes their UI)
SELECTORS = {
    "search_box": "input#searchboxinput",
    "results_feed": '[role="feed"]',
    "business_card": ".hfpxzc",
    "name": ".qBF1Pd",
    "rating": ".MW4etd",
    "reviews": ".UY7F9",
    "phone_button": 'button[data-item-id*="phone"]',
    "address_button": 'button[data-item-id*="address"]',
    "website_link": 'a[data-item-id*="authority"]',
    "detail_panel": '[role="main"]',
    "services": ".LTs0Rc",
    "description": ".PYvSYb",
}

# California geolocation (for browser context)
CA_GEOLOCATION = {
    "latitude": 36.7783,  # Center of California
    "longitude": -119.4179,
}
