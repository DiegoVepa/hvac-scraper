"""
Data parsing and extraction functions for Google Maps business listings.
Handles both preview cards and full detail pages.
"""
import re
import logging
from typing import Optional, Dict, Any
from playwright.async_api import Page, ElementHandle

from models import Business
from utils import normalize_phone, extract_zip_code
import config


def parse_rating(rating_text: Optional[str]) -> Optional[float]:
    """
    Extract rating as float from text like "4.5 stars" or "4.5".

    Args:
        rating_text: Raw rating text

    Returns:
        Rating as float or None
    """
    if not rating_text:
        return None

    # Extract first number (handles "4.5 stars", "4.5", etc.)
    match = re.search(r'(\d+\.?\d*)', rating_text)
    if match:
        try:
            return float(match.group(1))
        except ValueError:
            return None

    return None


def parse_reviews_count(reviews_text: Optional[str]) -> Optional[int]:
    """
    Extract review count from text like "(123 reviews)" or "123".

    Args:
        reviews_text: Raw reviews count text

    Returns:
        Review count as integer or None
    """
    if not reviews_text:
        return None

    # Remove commas and extract number
    cleaned = reviews_text.replace(',', '')
    match = re.search(r'(\d+)', cleaned)

    if match:
        try:
            return int(match.group(1))
        except ValueError:
            return None

    return None


def parse_address(address_text: Optional[str]) -> Dict[str, Optional[str]]:
    """
    Parse address into components: street, city, state, zip.

    Args:
        address_text: Full address string

    Returns:
        Dictionary with 'street', 'city', 'state', 'zip_code' keys
    """
    result = {
        'street': None,
        'city': None,
        'state': 'CA',
        'zip_code': None,
    }

    if not address_text:
        return result

    # Extract ZIP code first
    result['zip_code'] = extract_zip_code(address_text)

    # Try to parse typical format: "123 Main St, City, CA 12345"
    # Split by comma
    parts = [part.strip() for part in address_text.split(',')]

    if len(parts) >= 3:
        # Street is first part
        result['street'] = parts[0]

        # City is second part
        result['city'] = parts[1]

        # State and ZIP in third part
        state_zip_match = re.search(r'([A-Z]{2})\s*(\d{5})', parts[2])
        if state_zip_match:
            result['state'] = state_zip_match.group(1)
            if not result['zip_code']:
                result['zip_code'] = state_zip_match.group(2)

    elif len(parts) == 2:
        # Shorter format, try to extract what we can
        result['street'] = parts[0]
        # Second part might be "City, CA" or "City CA 12345"
        city_state = parts[1]
        # Try to extract city (everything before state abbreviation)
        city_match = re.match(r'(.+?)\s+[A-Z]{2}', city_state)
        if city_match:
            result['city'] = city_match.group(1).strip()

    elif len(parts) == 1:
        # Single part, just store as street
        result['street'] = parts[0]

    return result


async def extract_text_safe(element: ElementHandle, selector: str, attribute: Optional[str] = None) -> Optional[str]:
    """
    Safely extract text from an element with error handling.

    Args:
        element: Parent element to query within
        selector: CSS selector
        attribute: Optional attribute to get instead of text content

    Returns:
        Extracted text or None
    """
    try:
        child = await element.query_selector(selector)
        if not child:
            return None

        if attribute:
            return await child.get_attribute(attribute)
        else:
            text = await child.inner_text()
            return text.strip() if text else None

    except Exception as e:
        logging.debug(f"Error extracting text with selector '{selector}': {e}")
        return None


async def extract_preview_card_data(
    card: ElementHandle,
    page: Page,
    source_url: str,
    page_number: int
) -> Optional[Business]:
    """
    Extract business data from a preview card in search results (fast extraction).

    Args:
        card: Business card element
        page: Playwright page
        source_url: Search URL used
        page_number: Position in search results

    Returns:
        Business object or None if extraction fails
    """
    try:
        # Extract name (critical field) - from aria-label attribute
        name = await card.get_attribute("aria-label")
        if not name:
            # Fallback to trying the selector
            name = await extract_text_safe(card, config.SELECTORS["name"])

        if not name:
            logging.warning("Preview card missing name, skipping")
            return None

        # Extract URL from card link
        url = await card.get_attribute("href")
        if url and not url.startswith("http"):
            url = f"https://www.google.com{url}"

        # Extract rating
        rating_text = await extract_text_safe(card, config.SELECTORS["rating"])
        rating = parse_rating(rating_text)

        # Extract reviews count
        reviews_text = await extract_text_safe(card, config.SELECTORS["reviews"])
        reviews_count = parse_reviews_count(reviews_text)

        # Try to extract phone (not always visible in preview)
        phone_text = None
        phone_button = await card.query_selector(config.SELECTORS["phone_button"])
        if phone_button:
            phone_text = await phone_button.get_attribute("data-tooltip") or await phone_button.inner_text()
            phone_text = normalize_phone(phone_text)

        # Try to extract address (may be partial in preview)
        address_text = None
        address_button = await card.query_selector(config.SELECTORS["address_button"])
        if address_button:
            address_text = await address_button.get_attribute("data-tooltip") or await address_button.inner_text()

        # Parse address components
        address_parts = parse_address(address_text)

        # Create Business object
        business = Business(
            name=name,
            url=url or "",
            source_url=source_url,
            extraction_method="google_maps_playwright_preview",
            page_number=page_number,
            phone=phone_text,
            address=address_text,
            city=address_parts['city'],
            state=address_parts['state'],
            zip_code=address_parts['zip_code'],
            rating=rating,
            reviews_count=reviews_count,
        )

        return business

    except Exception as e:
        logging.error(f"Error extracting preview card data: {e}")
        return None


async def extract_full_details(
    page: Page,
    source_url: str,
    page_number: int
) -> Optional[Business]:
    """
    Extract complete business data from detail panel (thorough extraction).

    Args:
        page: Playwright page with detail panel open
        source_url: Search URL used
        page_number: Position in search results

    Returns:
        Business object or None if extraction fails
    """
    try:
        # Wait for detail panel to load
        await page.wait_for_selector(config.SELECTORS["detail_panel"], timeout=5000)

        # Extract name
        name_elem = await page.query_selector(config.SELECTORS["name"])
        name = await name_elem.inner_text() if name_elem else None

        if not name:
            logging.warning("Detail page missing name, skipping")
            return None

        # Get current URL
        url = page.url

        # Extract rating
        rating_elem = await page.query_selector(config.SELECTORS["rating"])
        rating_text = await rating_elem.inner_text() if rating_elem else None
        rating = parse_rating(rating_text)

        # Extract reviews count
        reviews_elem = await page.query_selector(config.SELECTORS["reviews"])
        reviews_text = await reviews_elem.inner_text() if reviews_elem else None
        reviews_count = parse_reviews_count(reviews_text)

        # Extract phone
        phone_text = None
        phone_button = await page.query_selector(config.SELECTORS["phone_button"])
        if phone_button:
            # Try clicking to reveal phone
            try:
                await phone_button.click()
                await page.wait_for_timeout(500)
                phone_text = await phone_button.inner_text()
            except:
                phone_text = await phone_button.get_attribute("data-tooltip")

            phone_text = normalize_phone(phone_text)

        # Extract website
        website = None
        website_link = await page.query_selector(config.SELECTORS["website_link"])
        if website_link:
            website = await website_link.get_attribute("href")

        # Extract address
        address_text = None
        address_button = await page.query_selector(config.SELECTORS["address_button"])
        if address_button:
            address_text = await address_button.get_attribute("aria-label") or await address_button.inner_text()

        # Parse address
        address_parts = parse_address(address_text)

        # Extract services (may be in categories)
        services_text = None
        services_elem = await page.query_selector(config.SELECTORS["services"])
        if services_elem:
            services_text = await services_elem.inner_text()

        # Extract description
        description = None
        description_elem = await page.query_selector(config.SELECTORS["description"])
        if description_elem:
            description = await description_elem.inner_text()

        # Create Business object
        business = Business(
            name=name,
            url=url,
            source_url=source_url,
            extraction_method="google_maps_playwright_full",
            page_number=page_number,
            phone=phone_text,
            website=website,
            address=address_text,
            city=address_parts['city'],
            state=address_parts['state'],
            zip_code=address_parts['zip_code'],
            rating=rating,
            reviews_count=reviews_count,
            services=services_text,
            description=description,
        )

        return business

    except Exception as e:
        logging.error(f"Error extracting full details: {e}")
        return None
