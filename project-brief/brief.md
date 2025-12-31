# HVAC California Lead Scraper - Google Maps

## Project Overview
Build a Python scraper using Playwright to extract HVAC contractor leads from Google Maps for California. The output must match our existing data structure from HomeAdvisor scraping.

## Target
- **Geographic scope:** California only
- **Search queries:** "HVAC contractor", "air conditioning repair", "heating and cooling" + city names
- **Expected output:** 2,500-5,000 unique contractor leads

---

## Required Output Schema
The scraped data must match this exact column structure:

| Column | Source | Notes |
|--------|--------|-------|
| name | Google Maps | Business name |
| url | Google Maps | Direct link to the business listing |
| source_url | Generated | The search query URL used |
| extraction_method | Static | "google_maps_playwright" |
| page_number | Generated | Page number in search results |
| phone | Google Maps | Primary phone number |
| email | Google Maps | If available (rare) |
| website | Google Maps | Business website if listed |
| address | Google Maps | Street address |
| city | Google Maps | City name |
| state | Static | "CA" |
| zip_code | Google Maps | ZIP code parsed from address |
| rating | Google Maps | Star rating (1-5) |
| reviews_count | Google Maps | Number of reviews |
| years_in_business | Google Maps | If available |
| services | Google Maps | Service categories if listed |
| description | Google Maps | Business description if available |
| license_number | N/A | Set to NaN |
| insurance | N/A | Set to NaN |
| background_checked | N/A | Set to NaN |

---

## Technical Requirements

### Dependencies
```
playwright
pandas
openpyxl
```

### Anti-Detection Measures
- Random delays: 3-8 seconds between actions
- Human-like scrolling (scroll down slowly to load more results)
- Randomized viewport sizes
- Optional: rotate user agents

### Error Handling
- Retry failed requests (max 3 attempts)
- Log errors to separate file
- Continue on individual business failures
- Save progress incrementally (every 50 records)

---

## California Cities - Priority List (Phase 1)
Start with these 20 cities for proof of concept:

1. Los Angeles
2. San Diego
3. San Jose
4. San Francisco
5. Fresno
6. Sacramento
7. Long Beach
8. Oakland
9. Bakersfield
10. Anaheim
11. Santa Ana
12. Riverside
13. Stockton
14. Irvine
15. Chula Vista
16. Fremont
17. San Bernardino
18. Modesto
19. Fontana
20. Santa Clarita

---

## TODO Checklist

### Phase 1: Setup
- [ ] Initialize project structure
- [ ] Install dependencies (playwright, pandas, openpyxl)
- [ ] Create config file for cities list and search queries
- [ ] Set up logging

### Phase 2: Core Scraper
- [ ] Build Google Maps search function
- [ ] Implement scrolling to load all results
- [ ] Extract business card data (name, phone, rating, etc.)
- [ ] Click into each listing for full details (website, address, etc.)
- [ ] Parse address into components (street, city, state, zip)

### Phase 3: Data Processing
- [ ] Map extracted data to required schema
- [ ] Implement deduplication (by phone number)
- [ ] Export to Excel (.xlsx) format
- [ ] Add incremental save functionality

### Phase 4: Testing
- [ ] Test on 2 cities first (San Francisco, San Jose)
- [ ] Validate output matches expected schema
- [ ] Check for missing/malformed data
- [ ] Verify deduplication works

### Phase 5: Scale
- [ ] Run on all 20 priority cities
- [ ] Expand to full California city list if needed
- [ ] Merge with existing HomeAdvisor data

---

## File Structure
```
hvac-scraper/
├── main.py              # Entry point
├── scraper.py           # Core scraping logic
├── config.py            # Cities list, search queries, settings
├── utils.py             # Helper functions (parsing, dedup)
├── requirements.txt     # Dependencies
├── output/
│   └── hvac_leads_california.xlsx
└── logs/
    └── scraper.log
```

---

## How to Run
```bash
# Install dependencies
pip install playwright pandas openpyxl
playwright install chromium

# Run scraper
python main.py
```

---

## Notes
- Google Maps doesn't provide license, insurance, or background check info - these will be NaN
- Email is rarely available on Google Maps listings
- Save progress frequently in case of interruptions
- Start with headed browser (headless=False) for debugging, switch to headless for production