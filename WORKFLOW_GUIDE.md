# Facebook Business Scraper - Complete Workflow Guide

## Overview

This scraper extracts business information from Facebook pages through a **4-phase sequential process**. Each Facebook page is visited one by one, scraped, and the data is exported to Excel.

---

## How It Works (Sequential Flow)

### Phase 1: Discovering Facebook Pages 🔍

**What happens:**
- Loads search queries from file or command line
- Searches Google for Facebook business pages
- Extracts all Facebook URLs from results
- Removes duplicates

**Example:**
```
Query: "restaurants Chicago"
Results: 20 unique Facebook page URLs
```

---

### Phase 2: Scraping Pages (One by One) 🌐

**This is the core scraping phase - each page is visited sequentially:**

```
For each URL in results:
    1. Open Facebook page in browser
    2. Wait for page to fully load
    3. Scroll down to trigger lazy-loaded content
    4. Extract complete HTML
    5. Save snapshot (optional)
    6. Move to NEXT page
    7. Repeat until all pages done
```

**Sequential Processing:**
- ✅ Page 1 → Visit → Scrape → Save HTML → Close
- ✅ Page 2 → Visit → Scrape → Save HTML → Close
- ✅ Page 3 → Visit → Scrape → Save HTML → Close
- ✅ ... continues for all URLs

**Not parallel** - pages are scraped one at a time to avoid detection and rate limiting.

---

### Phase 3: Extracting Business Data 📊

**What happens:**
For each scraped HTML page:
- Extract business name
- Extract phone numbers (multiple formats supported)
- Extract website URL
- Extract business description
- Extract metadata (category, location, etc.)

**Example output per page:**
```python
{
    'name': 'Chicago Pizza House',
    'phones': ['+1-312-555-0100', '(312) 555-0100'],
    'website': 'https://chicagopizzahouse.com',
    'description': 'Best deep dish pizza in Chicago...',
    'url': 'https://facebook.com/chicagopizzahouse',
    'timestamp': '2025-10-17T10:30:00'
}
```

---

### Phase 4: Exporting to Excel 📑

**What happens:**
- Creates Excel file (`.xlsx`) or CSV
- Writes all business data as rows
- Applies formatting and styling
- Removes duplicates (optional)
- Saves to output directory

**Excel Structure:**
| Business Name | Phone Numbers | Website | Description | Facebook URL | Timestamp |
|--------------|---------------|---------|-------------|--------------|-----------|
| Chicago Pizza House | +1-312-555-0100 | chicagopizzahouse.com | Best deep dish... | facebook.com/... | 2025-10-17... |

**Default location:** `output/facebook_businesses.xlsx`

---

## Usage Examples

### Basic Usage

```bash
# Single query
python main.py --query "restaurants Chicago"

# Multiple queries from file
python main.py --query-file config/queries.txt
```

### Advanced Options

```bash
# Headless mode (no browser window)
python main.py --headless --query "cafes NYC"

# Custom output file
python main.py --query "hotels Miami" --output data/hotels.xlsx

# Limit results per query
python main.py --query "spas LA" --max-results 10

# CSV format instead of Excel
python main.py --query "gyms SF" --format csv
```

### Using Chrome Profile (Recommended)

**Setup once:**
```bash
python main.py --setup-profile --profile ./chrome_profile
# Browser opens → Login to Facebook → Press Enter
```

**Use forever:**
```bash
python main.py --profile ./chrome_profile --query "restaurants Chicago"
# No login needed, avoids CAPTCHA!
```

### Debugging

```bash
# Verbose logging
python main.py --verbose --query "test query"

# Save to log file
python main.py --log-file scraper.log --query "test query"

# Save HTML snapshots
python main.py --save-snapshots --query "test query"
```

---

## Command-Line Options

### Query Input
- `--query "text"` - Single search query
- `--query-file path` - File with queries (one per line)

### Output Settings
- `--output path` - Output file path (default: `output/facebook_businesses.xlsx`)
- `--format excel|csv` - Output format (default: `excel`)
- `--append` - Append to existing file
- `--no-duplicates` - Remove duplicates (enabled by default)
- `--no-style` - Disable Excel styling

### Scraping Settings
- `--max-results N` - Max results per query (default: 20)
- `--no-scroll` - Disable scrolling on Google
- `--scroll-facebook` - Scroll Facebook pages (enabled by default)

### Browser Settings
- `--headless` - Run browser in background
- `--browser chrome|edge` - Browser choice (default: chrome)
- `--profile path` - Chrome profile directory

### Other
- `--verbose` - Debug logging
- `--log-file path` - Save logs to file
- `--no-progress` - Disable progress bars
- `--save-snapshots` - Save HTML snapshots

---

## File Structure

```
fb-business-scrap/
├── main.py                          # Main entry point (run this)
├── config/
│   ├── queries.txt                  # Your search queries
│   └── settings.py                  # Configuration
├── output/
│   └── facebook_businesses.xlsx     # Results (created automatically)
├── logs/                            # Log files (optional)
├── snapshots/                       # HTML snapshots (optional)
└── src/
    ├── scraper/
    │   ├── browser_manager.py       # Browser control
    │   ├── google_search.py         # Google search
    │   └── facebook_scraper.py      # Facebook page scraping
    ├── extractors/
    │   ├── business_extractor.py    # Extract business data
    │   └── phone_extractor.py       # Extract phone numbers
    └── export/
        └── excel_exporter.py        # Export to Excel/CSV
```

---

## Sample Queries File

**config/queries.txt:**
```
restaurants Chicago
cafes New York
hotels Miami
spas Los Angeles
gyms San Francisco
```

Run with:
```bash
python main.py --query-file config/queries.txt
```

---

## Output Example

**Console Output:**
```
======================================================================
FACEBOOK BUSINESS INFO SCRAPER
======================================================================
Started: 2025-10-17 10:30:00

📋 Loaded 1 search queries

======================================================================
PHASE 1: DISCOVERING FACEBOOK PAGES
======================================================================
  Searching: restaurants Chicago
  Found 20 Facebook pages

✓ Discovery complete:
  Total URLs found: 20
  Unique URLs: 20

======================================================================
PHASE 2: SCRAPING FACEBOOK PAGES
======================================================================
  Will visit 20 Facebook pages sequentially...

  [1/20] Visiting: https://facebook.com/chicagopizza
    ✓ Successfully scraped
  [2/20] Visiting: https://facebook.com/deepdishking
    ✓ Successfully scraped
  ...

✓ Scraping complete:
  Pages visited: 20
  Successful: 18
  Failed: 2
  Success rate: 90.0%

======================================================================
PHASE 3: EXTRACTING BUSINESS DATA
======================================================================
  Processing 18 successfully scraped pages...

  [1/18] Extracting: https://facebook.com/chicagopizza
    ✓ Name: Chicago Pizza House, Phones: 2
  ...

✓ Extraction complete:
  Businesses extracted: 18
  Names found: 18
  Phones found: 15
  Websites found: 12

======================================================================
PHASE 4: EXPORTING TO EXCEL
======================================================================
  Output file: output\facebook_businesses.xlsx
  Format: excel
  Records to export: 18
  Creating Excel file...

✓ Export complete:
  📊 File: output\facebook_businesses.xlsx
  📝 Records: 18
  🗑️  Duplicates removed: 0
  💾 File size: 12,543 bytes

======================================================================
SCRAPING COMPLETE - SUMMARY
======================================================================
  Queries processed: 1
  Facebook URLs found: 20
  Pages scraped: 18
  Businesses extracted: 18
  Records exported: 18
  Output file: output\facebook_businesses.xlsx
======================================================================

Duration: 245.3 seconds
Finished: 2025-10-17 10:34:05
```

---

## Troubleshooting

### No pages found
- Check your search query is valid
- Try more specific queries
- Check internet connection

### Pages blocked/CAPTCHA
- Use `--profile` with saved Chrome profile
- Run `--setup-profile` first to login
- Avoid running too fast (reduce `--max-results`)

### Extraction failed
- Enable `--save-snapshots` to debug
- Check Facebook page HTML structure
- Some pages may have non-standard layouts

### Excel export failed
- Check output directory exists
- Close Excel file if already open
- Use `--format csv` as alternative

---

## Tips for Best Results

1. **Use Chrome Profile** - Login once, avoid repeated CAPTCHAs
2. **Reasonable limits** - Start with 10-20 results per query
3. **Specific queries** - "Italian restaurants Chicago downtown" > "restaurants"
4. **Monitor progress** - Use `--verbose` to see what's happening
5. **Save snapshots** - Use `--save-snapshots` for debugging

---

## Next Steps

1. **Test the scraper:**
   ```bash
   python test_workflow.py  # See workflow explanation
   python main.py --query "test query" --max-results 5
   ```

2. **Setup profile (recommended):**
   ```bash
   python main.py --setup-profile --profile ./chrome_profile
   ```

3. **Run real scraping:**
   ```bash
   python main.py --profile ./chrome_profile --query-file config/queries.txt
   ```

4. **Check results:**
   - Open `output/facebook_businesses.xlsx`
   - Review extracted data
   - Adjust queries as needed

---

## Support

For issues or questions:
- Check `logs/` directory for error logs
- Use `--verbose` for detailed output
- Use `--save-snapshots` to inspect HTML
- Review `docs/` folder for more guides

Happy scraping! 🚀
