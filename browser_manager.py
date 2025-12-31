"""
Browser manager for Playwright with stealth mode and anti-detection.
Handles browser initialization, context creation, and human-like interactions.
"""
import asyncio
import random
import logging
from typing import Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from playwright_stealth import stealth_async

import config
from utils import async_random_delay


class BrowserManager:
    """Manages browser lifecycle and provides anti-detection utilities."""

    def __init__(self, headless: bool = False):
        """
        Initialize browser manager.

        Args:
            headless: Whether to run browser in headless mode
        """
        self.headless = headless
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None

    async def __aenter__(self):
        """Async context manager entry."""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()

    async def start(self):
        """Initialize Playwright and browser."""
        logging.info("Starting browser...")
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
            ]
        )
        logging.info(f"Browser started (headless={self.headless})")

    async def create_context(self) -> BrowserContext:
        """
        Create a new browser context with randomized settings for anti-detection.

        Returns:
            New browser context
        """
        viewport = self._random_viewport()
        user_agent = self._random_user_agent()

        self.context = await self.browser.new_context(
            viewport=viewport,
            user_agent=user_agent,
            locale="en-US",
            timezone_id="America/Los_Angeles",
            permissions=["geolocation"],
            geolocation=config.CA_GEOLOCATION,
        )

        logging.info(f"Created browser context with viewport {viewport['width']}x{viewport['height']}")
        return self.context

    async def new_page(self) -> Page:
        """
        Create a new page with stealth mode enabled.

        Returns:
            New page with anti-detection measures
        """
        if not self.context:
            await self.create_context()

        page = await self.context.new_page()

        # Apply stealth mode
        # NOTE: playwright-stealth has compatibility issues with playwright 1.57.0
        # Causes page loading to fail - needs alternative solution before production
        # await stealth_async(page)

        # Set default timeout
        page.set_default_timeout(config.SCRAPER_SETTINGS["timeout"])

        logging.info("Created new stealth page")
        return page

    async def close(self):
        """Clean up browser resources."""
        logging.info("Closing browser...")

        if self.context:
            await self.context.close()

        if self.browser:
            await self.browser.close()

        if self.playwright:
            await self.playwright.stop()

        logging.info("Browser closed")

    @staticmethod
    def _random_viewport() -> dict:
        """Get a random viewport size from configured options."""
        return random.choice(config.VIEWPORTS)

    @staticmethod
    def _random_user_agent() -> str:
        """Get a random user agent from configured options."""
        return random.choice(config.USER_AGENTS)

    @staticmethod
    async def human_scroll(page: Page, selector: str, distance: int = None):
        """
        Scroll an element in a human-like manner (incremental, not instant).

        Args:
            page: Playwright page
            selector: CSS selector for scrollable element
            distance: Distance to scroll (if None, scroll to bottom)
        """
        element = await page.query_selector(selector)
        if not element:
            logging.warning(f"Could not find element to scroll: {selector}")
            return

        if distance is None:
            # Scroll to bottom
            distance = await element.evaluate("el => el.scrollHeight")

        # Scroll in small increments
        steps = random.randint(5, 8)
        step_distance = distance // steps

        for _ in range(steps):
            await element.evaluate(f"el => el.scrollTop += {step_distance}")
            await asyncio.sleep(random.uniform(0.1, 0.3))

    @staticmethod
    async def human_type(page: Page, selector: str, text: str):
        """
        Type text in a human-like manner with delays between keystrokes.

        Args:
            page: Playwright page
            selector: CSS selector for input element
            text: Text to type
        """
        element = await page.query_selector(selector)
        if not element:
            logging.warning(f"Could not find element to type into: {selector}")
            return

        await element.click()
        await asyncio.sleep(random.uniform(0.2, 0.5))

        for char in text:
            await element.type(char)
            await asyncio.sleep(random.uniform(0.05, 0.15))

    @staticmethod
    async def random_mouse_movement(page: Page):
        """
        Simulate random mouse movement for more human-like behavior.

        Args:
            page: Playwright page
        """
        viewport_size = page.viewport_size
        if not viewport_size:
            return

        # Move to a random position
        x = random.randint(100, viewport_size['width'] - 100)
        y = random.randint(100, viewport_size['height'] - 100)

        await page.mouse.move(x, y)
        await asyncio.sleep(random.uniform(0.1, 0.3))
