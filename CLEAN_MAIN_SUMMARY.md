# Clean Main.py - Facebook Direct Search Only

## What Changed

The `main.py` file had duplicate content (1406 lines total) with both:
1. **Working version** (lines 1-633): Facebook direct search workflow
2. **Old duplicate** (lines 634-1406): Google search workflow (not used)

## Fix Applied

✅ Removed all duplicate code (lines 634-1406)  
✅ Kept only the Facebook direct search workflow  
✅ File is now clean: 633 lines total

## Browser Initialization - web.facebook.com Only

### When Chrome Opens:
1. **Profile Setup Mode**: `driver.get("https://web.facebook.com/")`  
   - Line 338 in main.py

2. **Scraping Mode**: Browser doesn't navigate anywhere initially
   - `FacebookScraper.search_facebook()` navigates to `https://web.facebook.com/`
   - Line 459 in facebook_scraper.py

3. **All Result URLs**: Normalized to use `web.facebook.com`
   - Lines 705-707 in facebook_scraper.py
   - Converts `www.facebook.com` → `web.facebook.com`
   - Converts `m.facebook.com` → `web.facebook.com`

## Workflow

```
Browser Start (no URL)
    ↓
Navigate to https://web.facebook.com/
    ↓
Search for query
    ↓
Click "Pages" tab
    ↓
For each result:
    - Normalize URL to web.facebook.com
    - Navigate to https://web.facebook.com/pagename/about
    - Scrape data
    - Go back to https://web.facebook.com/search/...
    ↓
Export to Excel
```

## Guarantee

🔒 **The browser will ONLY open web.facebook.com URLs**
- Initial navigation: `web.facebook.com`
- Search results: `web.facebook.com/search/...`
- Business pages: `web.facebook.com/pagename`
- About pages: `web.facebook.com/pagename/about`

No other domains or subdomains will be visited.

## File Structure (Clean)

```
main.py (633 lines)
├── Imports & Setup (lines 1-45)
├── setup_logging() (46-88)
├── signal_handler() (90-106)
├── parse_arguments() (108-264)
├── load_queries() (266-303)
├── setup_facebook_profile() (305-378) → Opens web.facebook.com
├── run_scraper() (380-543) → Uses FacebookScraper.search_facebook()
├── print_summary() (545-570)
├── main() (572-630)
└── if __name__ == '__main__': main() (632-633)
```

## Test

Run and verify all URLs use `web.facebook.com`:

```powershell
python main.py --query "test" --max-results 3 --profile chrome_profile --verbose
```

Check logs - every URL should show:
```
INFO: Navigating to Facebook...
INFO: URL: https://web.facebook.com/somepage
INFO: Navigating directly to About page: https://web.facebook.com/somepage/about
```

✅ No `www.facebook.com`  
✅ No `m.facebook.com`  
✅ No `facebook.com`  
✅ Only `web.facebook.com`
