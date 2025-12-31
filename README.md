# HVAC California Lead Scraper - Google Maps

A Python scraper using Playwright to extract HVAC contractor leads from Google Maps for California cities.

## Features

- **Hybrid Extraction**: Full details for 4+ star businesses, preview-only for others
- **Checkpoint-Based Resume**: Automatically saves progress after each city
- **Anti-Detection**: Stealth mode, random delays, human-like scrolling
- **Deduplication**: By phone number to ensure unique leads
- **Incremental Saves**: Saves data every 50 records to prevent data loss

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Install Playwright browsers:
```bash
playwright install chromium
```

## Usage

### Full Run (20 Cities)

Run the main scraper:
```bash
python main.py
```

The scraper will:
- Search 20 California cities with 3 queries each (60 total searches)
- Extract 2,500-5,000 unique HVAC contractor leads
- Save progress after each city (resumable)
- Export to `output/hvac_leads_california.xlsx`

### Test Run (2 Cities)

Test with San Francisco and San Jose only:
```bash
python test_run.py
```

### Resume from Checkpoint

If interrupted, simply run again:
```bash
python main.py
```

The scraper will automatically resume from the last completed city.

## Configuration

Edit [config.py](config.py) to customize:

- **Cities**: Add/remove cities from `CITIES` list
- **Queries**: Modify `SEARCH_QUERIES` for different search terms
- **Delays**: Adjust `delay_min`/`delay_max` for scraping speed
- **Rating threshold**: Change `rating_threshold` (default: 4.0)
- **Headless mode**: Set `headless=True` for production runs

## Output Schema

The scraper outputs an Excel file with 20 columns:

| Column | Description |
|--------|-------------|
| name | Business name |
| url | Direct link to Google Maps listing |
| source_url | Search query URL |
| extraction_method | "google_maps_playwright_full" or "_preview" |
| page_number | Position in search results |
| phone | Phone number (primary deduplication key) |
| email | Email (rare on Google Maps) |
| website | Business website |
| address | Full address |
| city | City name |
| state | Always "CA" |
| zip_code | ZIP code parsed from address |
| rating | Star rating (1-5) |
| reviews_count | Number of reviews |
| years_in_business | Years in business (if available) |
| services | Service categories |
| description | Business description |
| license_number | Always NaN (not on Google Maps) |
| insurance | Always NaN (not on Google Maps) |
| background_checked | Always NaN (not on Google Maps) |

## File Structure

```
hvac-scraper/
├── main.py                    # Entry point
├── test_run.py                # Test with 2 cities
├── google_maps_scraper.py     # Core scraping logic
├── parsers.py                 # Data extraction
├── data_manager.py            # Deduplication & export
├── checkpoint_manager.py      # Resume functionality
├── browser_manager.py         # Browser automation
├── models.py                  # Data classes
├── config.py                  # Configuration
├── utils.py                   # Helper functions
├── requirements.txt           # Dependencies
├── output/                    # Scraped data
│   └── hvac_leads_california.xlsx
├── checkpoints/               # Resume state
│   └── progress.json
└── logs/                      # Log files
    ├── scraper.log
    └── errors.log
```

## How It Works

### Hybrid Extraction Strategy

1. **Preview cards** (fast): Extract basic info from search results
2. **Check rating**: If rating >= 4.0 stars, click for full details
3. **Full details** (comprehensive): Extract complete business info
4. **Fallback**: If full extraction fails, use preview data

**Benefits**: 60% faster while getting complete data for high-quality leads

### Checkpoint System

- Saves progress after each city (3 queries per checkpoint)
- State includes: city index, phone numbers (for deduplication)
- Automatic backup before overwriting
- On restart: loads phone numbers to prevent duplicates

### Anti-Detection

- Playwright stealth mode (hides automation markers)
- Random delays: 3-8 seconds between actions
- Human-like scrolling (incremental, not instant)
- Randomized viewports and user agents
- Random breaks every 10 searches (20-30 seconds)

## Expected Performance

- **Scraping speed**: ~3.2 seconds/business (average)
- **Businesses per search**: 80-120
- **Total businesses**: 4,800-7,200 raw
- **After deduplication**: 2,500-5,000 unique
- **Runtime**: 13-20 hours for full run

## Troubleshooting

### Bot Detection / Captcha

If you encounter captchas:
1. Increase delays in [config.py](config.py) (e.g., `delay_min=5, delay_max=12`)
2. Run with `headless=False` to manually solve captchas
3. Take longer breaks between searches

### Selector Not Found Errors

Google Maps may change their HTML structure:
1. Check [config.py](config.py) `SELECTORS` section
2. Inspect Google Maps in browser to find new selectors
3. Update selectors and retry

### Checkpoint Corruption

If checkpoint is corrupted:
1. Check `checkpoints/progress_backup.json`
2. Manually restore or delete both checkpoint files
3. Restart scraper (will start fresh)

### Missing Data Fields

Some fields are optional and may be NaN:
- `email` - rarely available on Google Maps
- `website` - some businesses don't have websites
- `years_in_business` - not always displayed
- `services`, `description` - only in full detail extraction

## Logs

- `logs/scraper.log` - All logs (INFO and above)
- `logs/errors.log` - Errors only
- Both files rotate at 10MB (keeps 5 backups)

## Development

### Debug Mode

Run with visible browser:
```python
# In config.py
SCRAPER_SETTINGS = {
    "headless": False,  # Shows browser
    ...
}
```

### Single City Test

Modify [test_run.py](test_run.py) to test a specific city:
```python
config.CITIES = ["Sacramento"]
```

## License

This scraper is for educational and authorized business use only. Respect Google's Terms of Service and rate limits.
