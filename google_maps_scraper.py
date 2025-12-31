"""
Core Google Maps scraper with hybrid extraction strategy.
Implements search, scroll, and intelligent data extraction based on ratings.
"""
import logging
from typing import List, Optional
from playwright.async_api import Page, ElementHandle, TimeoutError as PlaywrightTimeoutError

import config
from models import Business
from utils import async_random_delay, format_search_query, retry
from parsers import extract_preview_card_data, extract_full_details, parse_rating


class GoogleMapsScraper:
    """Scrapes HVAC business data from Google Maps with hybrid extraction."""

    def __init__(self, page: Page, rating_threshold: float = 4.0):
        """
        Initialize scraper.

        Args:
            page: Playwright page instance
            rating_threshold: Rating threshold for full details extraction (4+ stars)
        """
        self.page = page
        self.rating_threshold = rating_threshold
        self.search_count = 0

    @retry(max_attempts=3, delays=[5, 15, 30], exceptions=(PlaywrightTimeoutError, Exception))
    async def search(self, query: str, city: str) -> List[Business]:
        """
        Execute search on Google Maps and extract all business listings.

        Args:
            query: Search query (e.g., "HVAC contractor")
            city: City name

        Returns:
            List of Business objects
        """
        search_query = format_search_query(query, city)
        logging.info(f"Searching: {search_query}")

        businesses = []

        try:
            # Navigate to Google Maps
            await self.page.goto("https://www.google.com/maps", wait_until="load")
            await async_random_delay(2, 3)

            # Execute search
            await self._execute_search(search_query)

            # Wait for results to load
            await self.page.wait_for_selector(config.SELECTORS["business_card"], timeout=10000)
            await async_random_delay(2, 3)

            # Scroll to load all results
            await self._scroll_to_load_all_results()

            # Get all business cards
            cards = await self.page.query_selector_all(config.SELECTORS["business_card"])
            logging.info(f"Found {len(cards)} business listings")

            # Extract data from each card
            for index, card in enumerate(cards, start=1):
                business = await self._extract_business(
                    card=card,
                    source_url=self.page.url,
                    page_number=index
                )

                if business:
                    businesses.append(business)
                    logging.info(
                        f"  [{index}/{len(cards)}] Extracted: {business.name} "
                        f"(rating: {business.rating}, method: {business.extraction_method})"
                    )

                # Delay between extractions
                await async_random_delay(
                    config.SCRAPER_SETTINGS["delay_min"],
                    config.SCRAPER_SETTINGS["delay_max"]
                )

            logging.info(f"Completed search: {search_query} - Extracted {len(businesses)} businesses")

            # Increment search count for break management
            self.search_count += 1
            await self._maybe_take_break()

        except Exception as e:
            logging.error(f"Error during search '{search_query}': {e}")
            raise

        return businesses

    async def _execute_search(self, search_query: str):
        """
        Fill search box and execute search.

        Args:
            search_query: Formatted search query
        """
        try:
            # Find and fill search box
            search_box = await self.page.wait_for_selector(
                config.SELECTORS["search_box"],
                timeout=10000
            )

            # Clear any existing text
            await search_box.click()
            await self.page.keyboard.press("Control+A")
            await self.page.keyboard.press("Backspace")
            await async_random_delay(0.5, 1)

            # Type search query
            await search_box.fill(search_query)
            await async_random_delay(0.5, 1)

            # Press Enter to search
            await self.page.keyboard.press("Enter")

        except Exception as e:
            logging.error(f"Error executing search: {e}")
            raise

    async def _scroll_to_load_all_results(self):
        """
        Scroll results panel to trigger lazy loading until all results are loaded.
        """
        try:
            results_panel = await self.page.query_selector(config.SELECTORS["results_feed"])

            if not results_panel:
                logging.warning("Could not find results feed to scroll")
                return

            logging.info("Scrolling to load all results...")
            last_height = 0
            scroll_attempts = 0
            max_scroll_attempts = 20  # Prevent infinite loops

            while scroll_attempts < max_scroll_attempts:
                # Get current scroll height
                current_height = await results_panel.evaluate("el => el.scrollHeight")

                # Scroll to bottom
                await results_panel.evaluate("el => el.scrollTop = el.scrollHeight")

                # Wait for potential new results to load
                await async_random_delay(
                    config.SCRAPER_SETTINGS["scroll_delay_min"],
                    config.SCRAPER_SETTINGS["scroll_delay_max"]
                )

                # Check if height changed (new results loaded)
                new_height = await results_panel.evaluate("el => el.scrollHeight")

                if new_height == last_height:
                    # No new results loaded, check again after a brief pause
                    await async_random_delay(1, 2)
                    final_height = await results_panel.evaluate("el => el.scrollHeight")

                    if final_height == new_height:
                        logging.info(f"Finished loading results after {scroll_attempts} scrolls")
                        break

                last_height = new_height
                scroll_attempts += 1

            if scroll_attempts >= max_scroll_attempts:
                logging.warning(f"Reached max scroll attempts ({max_scroll_attempts})")

        except Exception as e:
            logging.error(f"Error scrolling results: {e}")

    async def _extract_business(
        self,
        card: ElementHandle,
        source_url: str,
        page_number: int
    ) -> Optional[Business]:
        """
        Extract business data using hybrid strategy (preview or full details based on rating).

        Args:
            card: Business card element
            source_url: Search URL
            page_number: Position in results

        Returns:
            Business object or None
        """
        try:
            # First, get preview data to check rating
            preview_business = await extract_preview_card_data(
                card=card,
                page=self.page,
                source_url=source_url,
                page_number=page_number
            )

            if not preview_business:
                return None

            # Determine extraction method based on rating
            extraction_method = self._determine_extraction_method(preview_business.rating)

            if extraction_method == "full":
                # High-rated business: click for full details
                logging.debug(f"  {preview_business.name}: Rating {preview_business.rating} >= {self.rating_threshold}, getting full details")
                full_business = await self._click_and_extract_full_details(
                    card=card,
                    source_url=source_url,
                    page_number=page_number
                )

                # If full extraction fails, fall back to preview data
                return full_business if full_business else preview_business
            else:
                # Lower-rated or no rating: use preview data only
                logging.debug(f"  {preview_business.name}: Using preview data only")
                return preview_business

        except Exception as e:
            logging.error(f"Error extracting business at position {page_number}: {e}")
            return None

    def _determine_extraction_method(self, rating: Optional[float]) -> str:
        """
        Determine whether to extract full details or use preview data.

        Args:
            rating: Business rating

        Returns:
            "full" for full details, "preview" for preview only
        """
        if rating is None:
            return "preview"

        return "full" if rating >= self.rating_threshold else "preview"

    async def _click_and_extract_full_details(
        self,
        card: ElementHandle,
        source_url: str,
        page_number: int
    ) -> Optional[Business]:
        """
        Click into business listing and extract full details.

        Args:
            card: Business card element
            source_url: Search URL
            page_number: Position in results

        Returns:
            Business object with full details or None
        """
        try:
            # Click on the card
            await card.click()
            await async_random_delay(2, 3)

            # Extract full details from detail panel
            business = await extract_full_details(
                page=self.page,
                source_url=source_url,
                page_number=page_number
            )

            # Navigate back to results
            await self.page.go_back()
            await async_random_delay(1, 2)

            # Wait for results feed to be visible again
            await self.page.wait_for_selector(config.SELECTORS["results_feed"], timeout=5000)

            return business

        except Exception as e:
            logging.error(f"Error clicking and extracting full details: {e}")

            # Try to go back to results if we got stuck
            try:
                await self.page.go_back()
                await async_random_delay(1, 2)
            except:
                pass

            return None

    async def _maybe_take_break(self):
        """
        Take a random break every N searches for more human-like behavior.
        """
        break_interval = config.SCRAPER_SETTINGS["break_interval"]

        if self.search_count % break_interval == 0:
            break_duration = await async_random_delay(
                config.SCRAPER_SETTINGS["break_duration_min"],
                config.SCRAPER_SETTINGS["break_duration_max"]
            )
            logging.info(f"Taking a break after {self.search_count} searches (duration: {break_duration:.1f}s)")
