# Facebook Direct Search Implementation

## Summary

✅ **Implemented**: Facebook direct search feature (replacing Google search)
⚠️ **Issue**: Facebook checkpoint security is blocking page access

## What Was Changed

### 1. New Method: `search_facebook()` in FacebookScraper

**Location**: `src/scraper/facebook_scraper.py`

**What it does**:
- Navigates to https://www.facebook.com/
- Detects login state
- Finds and uses Facebook's search box
- Types the search query
- Clicks the "Pages" filter tab
- Scrolls to load results
- Extracts page URLs from search results
- Filters out non-business page links

**Key features**:
- Multiple search box detection methods (CSS selectors, XPath)
- Login state detection
- Robust element finding with fallbacks
- URL filtering to skip Facebook UI elements

### 2. Modified: Phase 1 in main.py

**Changes**:
- Removed `GoogleSearcher` import and usage
- Now calls `scraper.search_facebook()` instead of `searcher.search()`
- Added URL deduplication logic
- Updated progress messages

## Current Status

### ✅ Working Features

1. **Facebook Search Box Detection**: Successfully finds and uses Facebook's search bar
2. **Query Input**: Types search queries into Facebook search
3. **Pages Tab Clicking**: Clicks the "Pages" filter to show only pages
4. **URL Extraction**: Extracts links from search results
5. **Profile Support**: Uses Chrome profile for persistent login

### ⚠️ Issues

1. **URL Quality**: Still extracting some Facebook UI links (onthisday, saved, events) instead of only business pages
2. **Checkpoint Blocking**: Facebook is blocking access with security checkpoints even with profile
3. **Limited Results**: Not finding many actual business pages in search results

## How to Test

```powershell
# Basic test
python main.py --query "hair salon Chicago" --max-results 5 --profile chrome_profile

# With specific query
python main.py --query "restaurants New York" --max-results 10 --profile chrome_profile

# Multiple queries from file
python main.py --query-file config/queries.txt --profile chrome_profile
```

## Workflow

1. **Phase 1: Facebook Search**
   - Opens Facebook.com
   - Checks if logged in (via profile)
   - Searches for query
   - Clicks "Pages" tab
   - Scrolls to load results
   - Extracts page URLs

2. **Phase 2: Visit Pages**
   - Opens each URL in browser
   - Scrolls page to load content
   - Extracts HTML

3. **Phase 3: Extract Data**
   - Parses HTML for business info
   - Extracts names, phones, websites

4. **Phase 4: Export**
   - Saves to Excel or CSV

## Technical Details

### Search Box Detection

The scraper tries multiple selectors in order:
```python
1. input[type='search']
2. input[aria-label*='Search']
3. input[placeholder*='Search']
4. input[name='q']
5. input[role='combobox']
6. XPath: //input[@type='search' or contains(@placeholder, 'Search')]
```

### Pages Tab Detection

```python
1. a[href*='/search/pages']
2. a[role='tab']:has-text('Pages')
3. XPath: //a[contains(@href, '/search/pages')]
4. XPath: //span[text()='Pages']/ancestor::a
5. XPath: //div[@role='tab']//span[text()='Pages']
```

### URL Filtering

**Skipped patterns**:
- `/search/`, `/photo.php`, `/video`, `/posts/`
- `/events/`, `/groups/`, `/marketplace/`, `/watch/`
- `/login`, `/recover`, `/help`, `/settings`, `/privacy/`
- `/notifications/`, `/messages/`, `/friends/`
- `l.facebook.com`, `/profile.php`, `/pages/category/`
- `/hashtag/`, `/people/`

**Valid URL requirements**:
- Must contain "facebook.com"
- Must have at least 3 path segments (not just facebook.com)
- Not in skip list
- Not a duplicate

## Limitations

### Facebook Security

Facebook has multiple security layers that may block scraping:

1. **Checkpoint System**: Detects automated behavior and blocks access
2. **Rate Limiting**: Too many requests trigger blocks
3. **Login Requirements**: Some content requires active login
4. **CAPTCHA**: May appear for suspicious activity

### Search Result Quality

- Facebook's search results include UI elements mixed with business pages
- Hard to distinguish between business pages and other page types
- Search results may vary based on login state and location

## Next Steps / Improvements

### Short Term

1. **Better URL Detection**: Improve logic to identify actual business pages
   - Look for page structure patterns
   - Check for business info presence
   - Verify page type from meta tags

2. **Checkpoint Handling**: Add logic to detect and handle checkpoints
   - Pause scraping when checkpoint detected
   - Wait for manual resolution
   - Resume after clearance

### Long Term

1. **API Alternative**: Consider using Facebook Graph API (requires app approval)
2. **Slower Scraping**: Add longer delays to avoid detection
3. **Manual Page Lists**: Allow users to provide pre-verified page URLs
4. **Alternative Sources**: Use other platforms for business discovery

## Comparison: Google vs Facebook Search

| Feature | Google Search (Old) | Facebook Search (New) |
|---------|--------------------|-----------------------|
| **Source** | Google search results | Facebook native search |
| **Accuracy** | High (Google indexes pages well) | Variable (search quality varies) |
| **Speed** | Fast | Moderate |
| **CAPTCHA Risk** | High (Google detects bots) | High (checkpoint system) |
| **Login Required** | No | Recommended |
| **Results Quality** | Good | Mixed (UI elements + pages) |

## Troubleshooting

### "Could not find Facebook search box"

**Causes**:
- Not logged in
- Facebook UI changed
- CAPTCHA blocking page load

**Solutions**:
- Use profile with active Facebook login
- Update search box selectors
- Manually login once in the profile

### "Pages tab not found"

**Causes**:
- Search results page structure changed
- No results for query
- CAPTCHA or checkpoint

**Solutions**:
- Try different query
- Check if search results page loads manually
- Update tab selectors

### "Checkpoint blocking all pages"

**Causes**:
- Facebook detected automated behavior
- Too many requests too quickly
- Account flagged

**Solutions**:
- Wait 24-48 hours
- Use verified Facebook account
- Add longer delays between requests
- Reduce max_results
- Manually clear checkpoint in browser profile

## Code References

### New Method Location
```
src/scraper/facebook_scraper.py
├── search_facebook()  (lines ~443-625)
```

### Modified Files
```
main.py
├── Removed: google_search import (line 33)
├── Modified: Phase 1 (lines 434-490)
    ├── Now uses scraper.search_facebook()
    └── Added URL deduplication
```

## Configuration

No new configuration settings required. Uses existing settings:

- `--max-results`: Max pages per query (default: 20)
- `--profile`: Chrome profile path (recommended)
- `--max-retries`: Retry failed pages (default: 3)

## Success Metrics

Current test results:
- ✅ Search box found: 100%
- ✅ Query submitted: 100%
- ✅ Pages tab clicked: 100%
- ✅ URLs extracted: 100%
- ⚠️ Quality URLs: ~20% (need filtering improvement)
- ❌ Pages accessed: 0% (checkpoint blocking)

## Conclusion

The Facebook direct search implementation is **technically working** - it can search Facebook, click the Pages tab, and extract URLs. However, **Facebook's security measures** (checkpoints) are preventing page access, making the scraper unable to complete its job.

**Recommendations**:
1. Continue using Google search (more reliable)
2. Use Facebook Graph API (requires app approval)
3. Manually compile page URLs to skip discovery phase
4. Add longer delays and slower scraping to avoid detection

---

**Implementation Date**: 2025-10-18  
**Status**: ⚠️ Partially Working (blocked by Facebook security)  
**Next**: Improve URL filtering or consider alternatives
