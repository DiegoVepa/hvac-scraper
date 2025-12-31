"""
Data models for the HVAC scraper.
Defines Business, CheckpointState, and ScraperConfig dataclasses.
"""
from dataclasses import dataclass, field, asdict
from typing import Optional, List
from datetime import datetime
import pandas as pd


@dataclass
class Business:
    """Represents a single HVAC business with all required schema fields."""

    # Required fields
    name: str
    url: str
    source_url: str
    extraction_method: str
    page_number: int

    # Contact information
    phone: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None

    # Location
    address: Optional[str] = None
    city: Optional[str] = None
    state: str = "CA"
    zip_code: Optional[str] = None

    # Ratings and reviews
    rating: Optional[float] = None
    reviews_count: Optional[int] = None

    # Business details
    years_in_business: Optional[str] = None
    services: Optional[str] = None
    description: Optional[str] = None

    # Fields not available on Google Maps (always NaN)
    license_number: Optional[str] = None
    insurance: Optional[str] = None
    background_checked: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert Business to dictionary for DataFrame."""
        return asdict(self)

    def validate(self) -> bool:
        """Validate that critical fields are present."""
        if not self.name:
            return False
        if not self.phone:
            return False
        if not self.city:
            return False
        return True


@dataclass
class CheckpointState:
    """Represents the current state of scraping for resumability."""

    last_completed_city_index: int = -1
    last_completed_query_index: int = 2  # All 3 queries (0, 1, 2)
    total_businesses_scraped: int = 0
    unique_businesses: int = 0
    scraped_phone_numbers: List[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    current_output_file: str = ""

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> 'CheckpointState':
        """Create CheckpointState from dictionary."""
        return cls(**data)

    def get_next_city_index(self) -> int:
        """Get the index of the next city to scrape."""
        return self.last_completed_city_index + 1


@dataclass
class ScraperConfig:
    """Runtime configuration for the scraper."""

    headless: bool = False
    timeout: int = 10000
    delay_min: float = 3.0
    delay_max: float = 8.0
    max_retries: int = 3
    rating_threshold: float = 4.0
    incremental_save_batch: int = 50

    @classmethod
    def from_settings(cls, settings: dict) -> 'ScraperConfig':
        """Create ScraperConfig from settings dictionary."""
        return cls(
            headless=settings.get("headless", False),
            timeout=settings.get("timeout", 10000),
            delay_min=settings.get("delay_min", 3.0),
            delay_max=settings.get("delay_max", 8.0),
            max_retries=settings.get("max_retries", 3),
            rating_threshold=settings.get("rating_threshold", 4.0),
            incremental_save_batch=settings.get("incremental_save_batch", 50),
        )
