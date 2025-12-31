"""
Test run script for HVAC scraper.
Tests on 2 cities (San Francisco and San Jose) for validation.
"""
import asyncio
import logging

import config
from models import ScraperConfig
from utils import setup_logging
from browser_manager import BrowserManager
from google_maps_scraper import GoogleMapsScraper
from data_manager import DataManager


async def test_run():
    """Test run on 2 cities for validation."""

    # Setup logging
    setup_logging()
    logging.info("=" * 80)
    logging.info("HVAC Google Maps Scraper - TEST RUN (2 Cities)")
    logging.info("=" * 80)

    # Test configuration: only 2 cities
    test_cities = ["San Francisco", "San Jose"]
    logging.info(f"Testing with cities: {test_cities}")
    logging.info(f"Queries: {config.SEARCH_QUERIES}")

    # Initialize configuration (use visible browser for testing)
    test_settings = config.SCRAPER_SETTINGS.copy()
    test_settings["headless"] = False  # Show browser for debugging
    scraper_config = ScraperConfig.from_settings(test_settings)

    # Initialize data manager
    test_output = config.OUTPUT_DIR / "hvac_leads_test.xlsx"
    data_manager = DataManager(output_file=test_output)

    # Initialize browser
    async with BrowserManager(headless=scraper_config.headless) as browser_manager:
        page = await browser_manager.new_page()
        scraper = GoogleMapsScraper(page, rating_threshold=scraper_config.rating_threshold)

        # Scrape test cities
        for city_index, city in enumerate(test_cities):
            logging.info(f"\n{'=' * 80}")
            logging.info(f"City {city_index + 1}/{len(test_cities)}: {city}")
            logging.info(f"{'=' * 80}")

            for query_index, query in enumerate(config.SEARCH_QUERIES):
                logging.info(f"\nQuery {query_index + 1}/{len(config.SEARCH_QUERIES)}: '{query}'")

                try:
                    # Execute search
                    businesses = await scraper.search(query, city)

                    # Add businesses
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
                    continue

    # Export results
    logging.info("\n" + "=" * 80)
    logging.info("TEST RUN COMPLETED")
    logging.info("=" * 80)

    data_manager.deduplicate_final()
    data_manager.export_to_excel()

    # Print summary
    stats = data_manager.get_summary_stats()
    logging.info(f"\nTotal businesses scraped:    {stats['total_businesses']}")
    logging.info(f"Unique phone numbers:        {stats['unique_phone_numbers']}")
    logging.info(f"Businesses with website:     {stats['businesses_with_website']}")
    logging.info(f"Businesses with rating:      {stats['businesses_with_rating']}")
    logging.info(f"High-rated (4+ stars):       {stats['high_rated_businesses']}")

    if stats['average_rating']:
        logging.info(f"Average rating:              {stats['average_rating']:.2f}")

    logging.info(f"\n✓ Test output saved to: {test_output}")
    logging.info("\nExpected results: 200-300 unique businesses")
    logging.info("If successful, run 'python main.py' for full scraping")


if __name__ == "__main__":
    try:
        asyncio.run(test_run())
    except KeyboardInterrupt:
        print("\n\nTest stopped by user.")
    except Exception as e:
        logging.error(f"Fatal error: {e}")
        raise
