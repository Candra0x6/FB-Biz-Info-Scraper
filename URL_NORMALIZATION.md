# Facebook URL Normalization

## Issue
Facebook search results can return URLs with different subdomains:
- `https://www.facebook.com/pagename`
- `https://m.facebook.com/pagename` (mobile)
- `https://web.facebook.com/pagename` (desktop web)

The scraper needs to use consistent URLs to avoid:
- Session/cookie issues (logged in on one subdomain but not others)
- Rate limiting (different subdomains may have different limits)
- Detection issues (mixing subdomains looks suspicious)

## Solution
All Facebook URLs are now normalized to use `web.facebook.com` before being opened.

### Implementation
**File**: `src/scraper/facebook_scraper.py`  
**Location**: Lines 705-707

```python
# Normalize URL to use web.facebook.com instead of www.facebook.com
page_url = page_url.replace('://www.facebook.com', '://web.facebook.com')
page_url = page_url.replace('://m.facebook.com', '://web.facebook.com')
```

This ensures that:
1. The scraper starts at `https://web.facebook.com/` (line 459)
2. All search result URLs are converted to `web.facebook.com` subdomain
3. All About page URLs use `web.facebook.com` subdomain
4. Session cookies remain valid across all page loads

## Benefits
✅ **Consistent Session**: Stay logged in across all page visits  
✅ **Avoid Redirects**: `www.facebook.com` sometimes redirects to login  
✅ **Better Compatibility**: `web.facebook.com` is optimized for scraping  
✅ **Fewer Rate Limits**: Single subdomain = single rate limit bucket  

## Testing
Run a test query and verify all URLs in logs use `web.facebook.com`:

```powershell
python main.py --query "hair salon Chicago" --max-results 3 --profile chrome_profile --verbose
```

Check the logs for:
```
INFO: URL: https://web.facebook.com/somepage
INFO: Navigating directly to About page: https://web.facebook.com/somepage/about
```

All URLs should show `web.facebook.com`, not `www.facebook.com` or `m.facebook.com`.
