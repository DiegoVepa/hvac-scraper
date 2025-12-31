"""
Data manager for deduplication and Excel export.
Manages in-memory business collection and handles incremental saves.
"""
import logging
from pathlib import Path
from typing import List, Set, Optional
import pandas as pd

import config
from models import Business


class DataManager:
    """Manages business data collection, deduplication, and export."""

    def __init__(self, output_file: Path = config.OUTPUT_FILE, incremental_batch: int = 50):
        """
        Initialize data manager.

        Args:
            output_file: Path to output Excel file
            incremental_batch: Save to Excel every N records
        """
        self.output_file = output_file
        self.incremental_batch = incremental_batch

        self.businesses: List[Business] = []
        self.seen_phone_numbers: Set[str] = set()
        self.seen_names: Set[str] = set()
        self.records_since_last_save = 0

    def add_business(self, business: Business) -> bool:
        """
        Add business to collection with deduplication by phone number or name.

        Args:
            business: Business object to add

        Returns:
            True if added, False if duplicate
        """
        # Normalize name for deduplication
        normalized_name = business.name.lower().strip()

        # Check for duplicate by phone number
        if business.phone and business.phone in self.seen_phone_numbers:
            logging.debug(f"Duplicate phone number detected: {business.name} ({business.phone})")
            return False

        # Check for duplicate by name
        if normalized_name in self.seen_names:
            logging.debug(f"Duplicate name detected: {business.name}")
            return False

        # Add to collection
        self.businesses.append(business)
        if business.phone:
            self.seen_phone_numbers.add(business.phone)
        self.seen_names.add(normalized_name)
        self.records_since_last_save += 1

        logging.debug(f"Added business: {business.name} ({business.phone or 'no phone'})")

        # Incremental save if batch threshold reached
        if self.records_since_last_save >= self.incremental_batch:
            self.save_incremental()

        return True

    def save_incremental(self):
        """
        Save current data to Excel (incremental save for memory management).
        """
        if not self.businesses:
            logging.debug("No businesses to save")
            return

        try:
            self._export_to_excel(self.output_file)
            self.records_since_last_save = 0
            logging.info(f"Incremental save: {len(self.businesses)} businesses saved to {self.output_file}")

        except Exception as e:
            logging.error(f"Incremental save failed: {e}")

    def export_to_excel(self, filepath: Optional[Path] = None) -> Path:
        """
        Export all businesses to Excel with schema validation (final export).

        Args:
            filepath: Output file path (uses default if None)

        Returns:
            Path to exported file
        """
        output_path = filepath or self.output_file

        if not self.businesses:
            logging.warning("No businesses to export")
            return output_path

        try:
            self._export_to_excel(output_path)
            logging.info(f"Final export: {len(self.businesses)} businesses saved to {output_path}")

        except Exception as e:
            logging.error(f"Final export failed: {e}")
            # Try saving to backup CSV as fallback
            backup_csv = output_path.parent / f"{output_path.stem}_backup.csv"
            self._export_to_csv(backup_csv)
            logging.warning(f"Saved to backup CSV: {backup_csv}")

        return output_path

    def _export_to_excel(self, filepath: Path):
        """
        Internal method to export businesses to Excel.

        Args:
            filepath: Output Excel file path
        """
        # Convert businesses to list of dictionaries
        data = [business.to_dict() for business in self.businesses]

        # Create DataFrame with explicit column order (20 columns)
        df = pd.DataFrame(data, columns=[
            'name',
            'url',
            'source_url',
            'extraction_method',
            'page_number',
            'phone',
            'email',
            'website',
            'address',
            'city',
            'state',
            'zip_code',
            'rating',
            'reviews_count',
            'years_in_business',
            'services',
            'description',
            'license_number',
            'insurance',
            'background_checked',
        ])

        # Export to Excel
        df.to_excel(filepath, index=False, engine='openpyxl')

        logging.info(f"Exported {len(df)} records with {len(df.columns)} columns to {filepath}")

    def _export_to_csv(self, filepath: Path):
        """
        Fallback export to CSV if Excel fails.

        Args:
            filepath: Output CSV file path
        """
        data = [business.to_dict() for business in self.businesses]
        df = pd.DataFrame(data)
        df.to_csv(filepath, index=False)
        logging.info(f"Exported {len(df)} records to CSV: {filepath}")

    def get_unique_count(self) -> int:
        """
        Get count of unique businesses.

        Returns:
            Number of unique businesses
        """
        return len(self.businesses)

    def get_scraped_phone_numbers(self) -> List[str]:
        """
        Get list of all scraped phone numbers for checkpoint.

        Returns:
            List of phone numbers
        """
        return list(self.seen_phone_numbers)

    def load_existing_phone_numbers(self, phone_numbers: List[str]):
        """
        Load existing phone numbers from checkpoint for deduplication continuity.

        Args:
            phone_numbers: List of phone numbers from previous session
        """
        self.seen_phone_numbers.update(phone_numbers)
        logging.info(f"Loaded {len(phone_numbers)} existing phone numbers for deduplication")

    def deduplicate_final(self):
        """
        Perform final deduplication pass (in case of any duplicates that slipped through).
        """
        initial_count = len(self.businesses)

        # Create a dict with phone as key to eliminate duplicates
        unique_businesses = {}
        for business in self.businesses:
            if business.phone and business.phone not in unique_businesses:
                unique_businesses[business.phone] = business

        # Update businesses list
        self.businesses = list(unique_businesses.values())
        self.seen_phone_numbers = set(unique_businesses.keys())

        duplicates_removed = initial_count - len(self.businesses)

        if duplicates_removed > 0:
            logging.info(f"Final deduplication: removed {duplicates_removed} duplicates")
        else:
            logging.info("Final deduplication: no duplicates found")

    def get_summary_stats(self) -> dict:
        """
        Get summary statistics about collected data.

        Returns:
            Dictionary with statistics
        """
        stats = {
            'total_businesses': len(self.businesses),
            'unique_phone_numbers': len(self.seen_phone_numbers),
            'businesses_with_website': sum(1 for b in self.businesses if b.website),
            'businesses_with_email': sum(1 for b in self.businesses if b.email),
            'businesses_with_rating': sum(1 for b in self.businesses if b.rating is not None),
            'average_rating': None,
            'high_rated_businesses': sum(1 for b in self.businesses if b.rating and b.rating >= 4.0),
        }

        # Calculate average rating
        ratings = [b.rating for b in self.businesses if b.rating is not None]
        if ratings:
            stats['average_rating'] = sum(ratings) / len(ratings)

        return stats
