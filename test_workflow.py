"""
Test Workflow - Demonstrates the scraping process flow
"""

print("""
================================================================================
FACEBOOK BUSINESS SCRAPER - WORKFLOW EXPLANATION
================================================================================

This scraper follows a 4-phase sequential workflow:

PHASE 1: DISCOVERING FACEBOOK PAGES
------------------------------------
- Reads search queries from file or command line
- Searches Google for each query
- Extracts Facebook page URLs from search results
- Removes duplicate URLs
Example: "restaurants Chicago" → finds 20 Facebook business pages

PHASE 2: SCRAPING FACEBOOK PAGES (Sequential Visit)
----------------------------------------------------
For each URL found in Phase 1:
  1. Visit the Facebook page URL
  2. Wait for page to load completely
  3. Scroll the page to load dynamic content
  4. Extract the full HTML content
  5. Move to NEXT URL and repeat
  
This happens ONE PAGE AT A TIME, sequentially:
  Page 1 → Visit → Scrape → Save
  Page 2 → Visit → Scrape → Save
  Page 3 → Visit → Scrape → Save
  ... and so on until all URLs are processed

PHASE 3: EXTRACTING BUSINESS DATA
----------------------------------
For each successfully scraped page HTML:
  - Extract business name
  - Extract phone numbers
  - Extract website URL
  - Extract business description
  - Extract other metadata

PHASE 4: EXPORTING TO EXCEL
----------------------------
- Takes all extracted business data
- Creates/updates Excel file
- Formats with headers and styling
- Saves to output/facebook_businesses.xlsx

================================================================================
USAGE EXAMPLES
================================================================================

# Basic usage (scrape and export to Excel)
python main.py --query "restaurants Chicago"

# Use multiple queries from file
python main.py --query-file config/queries.txt --output results.xlsx

# Headless mode with custom output
python main.py --headless --query "cafes NYC" --output data/cafes.xlsx

# With saved Chrome profile (avoids login/CAPTCHA)
python main.py --profile ./chrome_profile --query "hotels Miami"

# Setup profile first (login once, reuse forever)
python main.py --setup-profile --profile ./my_profile

# Advanced: CSV output, verbose logging
python main.py --format csv --verbose --log-file scraper.log

================================================================================
OUTPUT FILE
================================================================================

The Excel file will contain columns:
- Business Name
- Phone Numbers
- Website URL  
- Description
- Facebook URL
- Timestamp

Located at: output/facebook_businesses.xlsx (default)

================================================================================
""")

print("To run the scraper now, use:")
print("  python main.py --query \"your search term here\"")
print("\nOr test with a real query:")
print("  python main.py --query \"restaurants Chicago\" --max-results 5")
