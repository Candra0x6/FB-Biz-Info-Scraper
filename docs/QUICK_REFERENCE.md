# 🚀 Quick Reference Guide

## Common Commands

### First Time Setup (IMPORTANT!)

```powershell
# Step 1: Setup Facebook profile (do this ONCE)
python main.py --setup-profile --profile ./chrome_profile

# This will:
# - Open a browser window
# - Let you login to Facebook
# - Save your session for future use
```

### Regular Usage

```powershell
# Use saved profile (RECOMMENDED - avoids CAPTCHA!)
python main.py --profile ./chrome_profile --query "pizza restaurant Chicago"

# Multiple queries from file
python main.py --profile ./chrome_profile --query-file queries.txt

# Save to CSV instead of Excel
python main.py --profile ./chrome_profile --query "cafes" --format csv

# Run in background (headless mode) - after first successful run
python main.py --profile ./chrome_profile --headless --query "bakery NYC"
```

### Without Profile (NOT RECOMMENDED)

```powershell
# ⚠️ WARNING: High chance of CAPTCHA!
python main.py --query "restaurant"

# You will likely encounter:
# - CAPTCHA challenges
# - Rate limiting
# - Login prompts
```

---

## Why Use a Profile?

### ✅ With Profile
- 95%+ success rate
- No CAPTCHA challenges
- No repeated logins
- Faster scraping
- Better results

### ❌ Without Profile
- 0-30% success rate
- Frequent CAPTCHA
- Must login every time
- Slower scraping
- Often blocked

---

## Command Structure

```
python main.py [OPTIONS]

Required (choose one):
  --query "search term"        Single search query
  --query-file queries.txt     Multiple queries from file

Recommended:
  --profile PATH               Use persistent profile (CRITICAL!)
  
Optional:
  --output file.xlsx           Output file path
  --format excel|csv           Output format
  --max-results 20             Results per query
  --headless                   Run in background (after setup)
  --browser chrome|edge        Browser choice
  --verbose                    Detailed logging
```

---

## Complete Examples

### Example 1: First Time User

```powershell
# Step 1: Setup profile
python main.py --setup-profile --profile ./my_fb_profile

# Step 2: Test with single query
python main.py --profile ./my_fb_profile --query "test restaurant"

# Step 3: Run real scraping
python main.py --profile ./my_fb_profile --query "italian restaurant downtown"
```

### Example 2: Batch Processing

```powershell
# Create queries file
echo "pizza restaurant Chicago" > queries.txt
echo "sushi bar San Francisco" >> queries.txt
echo "coffee shop Seattle" >> queries.txt

# Run scraper
python main.py --profile ./chrome_profile --query-file queries.txt --output results.xlsx
```

### Example 3: Advanced Options

```powershell
# Maximum results, verbose logging, CSV output
python main.py `
  --profile ./chrome_profile `
  --query "bakery Portland" `
  --max-results 50 `
  --format csv `
  --output bakeries.csv `
  --verbose
```

### Example 4: Headless Mode (Background)

```powershell
# ⚠️ IMPORTANT: Only use --headless AFTER successful visible run!

# First run: visible (to establish session)
python main.py --profile ./chrome_profile --query "test"

# Later runs: headless OK
python main.py --profile ./chrome_profile --headless --query "real work"
```

---

## Troubleshooting

### "Profile path does not exist"

```powershell
# Run setup mode first:
python main.py --setup-profile --profile ./chrome_profile
```

### "No profile specified warning"

```powershell
# Add --profile argument:
python main.py --profile ./chrome_profile --query "your search"
```

### Getting CAPTCHA challenges

```powershell
# Solution 1: Use profile (most important!)
python main.py --profile ./chrome_profile --query "your search"

# Solution 2: Don't use headless on first run
python main.py --profile ./chrome_profile --query "test"  # No --headless

# Solution 3: Wait between scraping sessions
# If you get CAPTCHA, stop and wait 30-60 minutes
```

### Browser won't start

```powershell
# Check if Chrome is installed
# Try Edge instead:
python main.py --browser edge --profile ./edge_profile --query "test"
```

### Empty results

```powershell
# Use verbose logging to diagnose:
python main.py --profile ./chrome_profile --query "test" --verbose

# Check if query is too specific:
python main.py --profile ./chrome_profile --query "restaurant" --verbose
```

---

## File Structure

```
fb-business-scrap/
├── main.py                  ← Run this!
├── config/
│   └── queries.txt         ← Put queries here (optional)
├── output/
│   └── *.xlsx              ← Results saved here
├── chrome_profile/         ← Your saved profile (after setup)
│   └── Default/            ← Login data stored here
└── logs/
    └── *.log               ← Debug logs (optional)
```

---

## Quick Tips

### 🎯 Best Practices

1. **Always use --profile** (95% success rate vs 0%)
2. **Setup profile first** (one-time, 2 minutes)
3. **Start visible** (first run), then use --headless
4. **Scrape responsibly** (max 20-50 results at a time)
5. **Add delays** (wait between large scraping jobs)

### ⚡ Speed Tips

- Use `--headless` after profile setup
- Use `--no-scroll` for faster searching
- Use `--format csv` for faster export
- Use `--no-style` for faster Excel export

### 🛡️ Anti-Detection Tips

- **MUST USE:** `--profile` argument
- Don't scrape too fast (respect rate limits)
- Don't use headless on first run
- Scrape during business hours (9 AM - 6 PM)
- Wait 10-30 minutes between large jobs

---

## Help Commands

```powershell
# Show all options
python main.py --help

# Show version and configuration
python main.py --verbose --query "test" 2>&1 | Select-String "BrowserManager"
```

---

## Getting Started (Copy-Paste Ready)

```powershell
# Complete beginner workflow:

# 1. Setup profile (ONCE)
python main.py --setup-profile --profile ./chrome_profile

# 2. Test it works
python main.py --profile ./chrome_profile --query "test restaurant" --max-results 3

# 3. Real scraping
python main.py --profile ./chrome_profile --query "your actual search" --output results.xlsx

# 4. View results
.\output\results.xlsx
```

---

## Common Mistakes

### ❌ Don't Do This

```powershell
# Missing --profile (will get CAPTCHA)
python main.py --query "restaurant"

# Headless on first run (may not work)
python main.py --profile ./chrome_profile --headless --query "first time"

# Too many results at once (rate limited)
python main.py --profile ./chrome_profile --max-results 1000

# Scraping too fast (suspicious)
python main.py --query "query1"; python main.py --query "query2"; python main.py --query "query3"
```

### ✅ Do This Instead

```powershell
# Always use --profile
python main.py --profile ./chrome_profile --query "restaurant"

# First run visible
python main.py --profile ./chrome_profile --query "test"

# Reasonable batch size
python main.py --profile ./chrome_profile --max-results 20

# Add delays between runs
python main.py --profile ./chrome_profile --query "query1"
Start-Sleep -Seconds 60
python main.py --profile ./chrome_profile --query "query2"
```

---

## Need More Help?

- **Full guide:** `docs/PROFILE_SETUP_GUIDE.md`
- **Anti-detection:** `docs/ANTI_DETECTION_GUIDE.md`
- **Quick start:** `docs/QUICK_START_PROFILE.md`
- **Implementation:** `docs/IMPLEMENTATION.md`
- **PRD:** `docs/prd.md`

---

**Remember:** The single most important argument is `--profile`! 🎯

Without it, you WILL encounter CAPTCHA and rate limits!

**Setup once:**
```powershell
python main.py --setup-profile --profile ./chrome_profile
```

**Use forever:**
```powershell
python main.py --profile ./chrome_profile --query "your search"
```

Happy scraping! 🚀
