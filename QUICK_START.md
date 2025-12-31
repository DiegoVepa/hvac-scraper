# HVAC Scraper - Quick Start Guide

## 📍 Current Status
- ✅ Scraper is WORKING
- ✅ Test extracted 292+ businesses
- ⚠️  Stealth mode disabled (needs fix before production)
- ⚠️  Ratings/phones not extracting (optional fix)

---

## 🚀 Quick Commands

### Check Test Results
```bash
cd "/Users/diegovences/Desktop/Diego Vences/GitHub/Cursor/hvac-scraper"

# View data in Python
python3 -c "import pandas as pd; df = pd.read_excel('output/hvac_leads_test.xlsx'); print(f'Total: {len(df)}'); print(df[['name', 'url']].head(10))"

# Or open in Excel
open output/hvac_leads_test.xlsx
```

### Run Full Production Scraper (20 cities)
```bash
# ONLY run this after re-enabling stealth mode!
python3 main.py
```

### Run Test Again (2 cities)
```bash
python3 test_run.py
```

---

## ⚠️ BEFORE Running Production

### 1. Re-enable Stealth Mode
Edit `browser_manager.py` line 90:
```python
# Change from:
# await stealth_async(page)

# To:
await stealth_async(page)
```

Or try reinstalling playwright-stealth:
```bash
pip3 uninstall playwright-stealth
pip3 install playwright-stealth --force-reinstall
```

### 2. Test Stealth Mode Works
```bash
python3 test_run.py
# Watch for errors - browser should work without crashes
```

---

## 📊 What Gets Scraped

Currently extracting:
- ✅ Business names
- ✅ Google Maps URLs
- ✅ City/location
- ❌ Ratings (needs fix)
- ❌ Phone numbers (needs fix)
- ❌ Reviews count (needs fix)

---

## 📁 Key Files

- `main.py` - Full scraper (20 cities)
- `test_run.py` - Test scraper (2 cities)
- `output/hvac_leads_test.xlsx` - Test results
- `output/hvac_leads_california.xlsx` - Production results
- `SETUP_SUMMARY.md` - Full documentation

---

## 🐛 If Something Breaks

### Browser crashes on start:
```bash
# Stealth mode is likely the issue
# Edit browser_manager.py line 90 and comment it out:
# await stealth_async(page)
```

### No businesses extracted:
Check that `aria-label` extraction is working in `parsers.py:171`

### Can't find search box:
Navigation timeout - check `google_maps_scraper.py:49` uses `wait_until="load"`

---

## 📞 Emergency Debug

```bash
# Check what's in the output
ls -lh output/

# View recent logs
tail -50 logs/scraper.log

# Check if browser is running
ps aux | grep chromium

# Kill stuck browser
pkill -f chromium
```

---

**Ready to go!** Start with checking test results, then fix stealth mode, then run production.
