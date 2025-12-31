"""
Main orchestration script for HVAC Google Maps scraper.
Coordinates all components and manages the scraping workflow with checkpoints.
"""
import asyncio
import logging
from datetime import datetime

import config
from models import CheckpointState, ScraperConfig
from utils import setup_logging
from browser_manager import BrowserManager
from google_maps_scraper import GoogleMapsScraper
from checkpoint_manager import CheckpointManager
from data_manager import DataManager


async def main():
    """Main scraping workflow with checkpoint support."""

    # Setup logging
    setup_logging()
    logging.info("=" * 80)
    logging.info("HVAC Google Maps Scraper - Starting")
    logging.info("=" * 80)

    # Initialize configuration
    scraper_config = ScraperConfig.from_settings(config.SCRAPER_SETTINGS)

    # Initialize managers
    checkpoint_manager = CheckpointManager()
    data_manager = DataManager()

    # Load checkpoint if exists
    checkpoint_state = checkpoint_manager.load_checkpoint()
    start_city_index = 0

    if checkpoint_state:
        # Resume from checkpoint
        start_city_index = checkpoint_state.get_next_city_index()
        data_manager.load_existing_phone_numbers(checkpoint_state.scraped_phone_numbers)
        logging.info(f"Resuming from city index {start_city_index} (city: {config.CITIES[start_city_index] if start_city_index < len(config.CITIES) else 'COMPLETED'})")
    else:
        # Starting fresh
        checkpoint_state = CheckpointState()
        logging.info("Starting fresh scraping session")

    # Check if already completed
    if start_city_index >= len(config.CITIES):
        logging.info("All cities have been scraped! Exporting final data...")
        data_manager.export_to_excel()
        checkpoint_manager.clear_checkpoint()
        print_summary(data_manager)
        return

    # Initialize browser
    async with BrowserManager(headless=scraper_config.headless) as browser_manager:
        page = await browser_manager.new_page()
        scraper = GoogleMapsScraper(page, rating_threshold=scraper_config.rating_threshold)

        # Main scraping loop: cities × queries
        try:
            for city_index in range(start_city_index, len(config.CITIES)):
                city = config.CITIES[city_index]
                logging.info(f"\n{'=' * 80}")
                logging.info(f"City {city_index + 1}/{len(config.CITIES)}: {city}")
                logging.info(f"{'=' * 80}")

                # Scrape all queries for this city
                for query_index, query in enumerate(config.SEARCH_QUERIES):
                    logging.info(f"\nQuery {query_index + 1}/{len(config.SEARCH_QUERIES)}: '{query}'")

                    try:
                        # Execute search and extract businesses
                        businesses = await scraper.search(query, city)

                        # Add businesses to data manager (with deduplication)
                        added_count = 0
                        for business in businesses:
                            if data_manager.add_business(business):
                                added_count += 1

                        logging.info(
                            f"Added {added_count}/{len(businesses)} unique businesses "
                            f"(total unique: {data_manager.get_unique_count()})"
                        )

                    except Exception as e:
                        logging.error(f"Failed to scrape '{query}' in {city}: {e}")
                        logging.info("Continuing to next query...")
                        continue

                # Save checkpoint after completing all queries for this city
                checkpoint_state.last_completed_city_index = city_index
                checkpoint_state.last_completed_query_index = len(config.SEARCH_QUERIES) - 1
                checkpoint_state.total_businesses_scraped = len(data_manager.businesses)
                checkpoint_state.unique_businesses = data_manager.get_unique_count()
                checkpoint_state.scraped_phone_numbers = data_manager.get_scraped_phone_numbers()
                checkpoint_state.current_output_file = str(config.OUTPUT_FILE)

                checkpoint_manager.save_checkpoint(checkpoint_state)
                logging.info(f"✓ Checkpoint saved after completing {city}")

                # Also save incremental data
                data_manager.save_incremental()

        except KeyboardInterrupt:
            logging.warning("\n\nScraping interrupted by user!")
            logging.info("Progress has been saved. Run again to resume.")
            data_manager.export_to_excel()
            return

        except Exception as e:
            logging.error(f"Critical error during scraping: {e}")
            logging.info("Saving progress before exit...")
            data_manager.export_to_excel()
            raise

    # Scraping completed successfully
    logging.info("\n" + "=" * 80)
    logging.info("ALL CITIES SCRAPED SUCCESSFULLY!")
    logging.info("=" * 80)

    # Final deduplication and export
    logging.info("\nPerforming final deduplication...")
    data_manager.deduplicate_final()

    logging.info("Exporting final data to Excel...")
    output_file = data_manager.export_to_excel()

    # Clear checkpoint
    checkpoint_manager.clear_checkpoint()

    # Print summary
    print_summary(data_manager)

    logging.info(f"\n✓ Scraping complete! Output saved to: {output_file}")


def print_summary(data_manager: DataManager):
    """
    Print summary statistics.

    Args:
        data_manager: DataManager instance
    """
    stats = data_manager.get_summary_stats()

    logging.info("\n" + "=" * 80)
    logging.info("SCRAPING SUMMARY")
    logging.info("=" * 80)
    logging.info(f"Total businesses scraped:    {stats['total_businesses']}")
    logging.info(f"Unique phone numbers:        {stats['unique_phone_numbers']}")
    logging.info(f"Businesses with website:     {stats['businesses_with_website']}")
    logging.info(f"Businesses with email:       {stats['businesses_with_email']}")
    logging.info(f"Businesses with rating:      {stats['businesses_with_rating']}")
    logging.info(f"High-rated (4+ stars):       {stats['high_rated_businesses']}")

    if stats['average_rating']:
        logging.info(f"Average rating:              {stats['average_rating']:.2f}")

    logging.info("=" * 80)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nScraping stopped by user.")
    except Exception as e:
        logging.error(f"Fatal error: {e}")
        raise
