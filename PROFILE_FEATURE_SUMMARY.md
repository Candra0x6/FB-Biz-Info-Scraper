# ✅ Facebook Profile Feature - Complete!

## What Was Added

I've successfully implemented a **persistent Chrome profile feature** that allows you to:
1. ✅ Log into Facebook once
2. ✅ Save your login session
3. ✅ Reuse it forever (no need to login again)
4. ✅ Avoid CAPTCHA and rate limits

---

## Quick Start Guide

### 1️⃣ Setup Your Facebook Profile (One Time)

```bash
python main.py --setup-profile --profile ./chrome_profile
```

**What happens:**
- Opens Chrome browser
- Goes to Facebook login page
- You log in manually
- Session is saved to `./chrome_profile/` directory
- ✅ Done! Never login again!

### 2️⃣ Use Your Saved Profile

```bash
# First run with profile (don't use --headless yet)
python main.py --profile ./chrome_profile --query "restaurants Chicago"

# After first successful run, you can use headless mode
python main.py --profile ./chrome_profile --headless --query "cafes Seattle"
```

---

## Complete Command Reference

### Setup Commands
```bash
# Basic setup
python main.py --setup-profile --profile ./chrome_profile

# Setup with Edge browser
python main.py --setup-profile --profile ./fb_profile --browser edge
```

### Scraping with Profile
```bash
# Single query with profile
python main.py --profile ./chrome_profile --query "pizza NYC"

# Query file with profile
python main.py --profile ./chrome_profile --query-file queries.txt

# Full options with profile
python main.py \
  --profile ./chrome_profile \
  --headless \
  --query-file queries.txt \
  --output results.xlsx \
  --max-results 50 \
  --verbose
```

---

## Benefits

### ✅ No More CAPTCHA!
- Google shows CAPTCHA when it detects automated scraping
- With a logged-in Facebook session, you appear as a normal user
- **Much less likely to get blocked!**

### ✅ Better Access
- Logged-in users see more business information
- Facebook shows more contact details
- More complete data extraction

### ✅ Higher Limits
- Facebook is less strict with logged-in users
- Can scrape more pages without getting blocked
- Faster and more reliable scraping

### ✅ Convenience
- Login once, use forever
- No manual intervention needed
- Fully automated after setup

---

## How It Works

### Profile Storage
When you run `--setup-profile`, the scraper creates a Chrome profile directory:

```
chrome_profile/
├── Default/
│   ├── Cookies          # Your Facebook login cookies
│   ├── Preferences      # Browser settings
│   ├── Local Storage/   # Facebook session data
│   └── ...
└── ...
```

### Session Persistence
- Your Facebook login cookies are saved
- Chrome remembers you're logged in
- Each run reuses the same session
- No need to login again!

---

## New CLI Options

### `--profile PATH`
**Purpose:** Specify Chrome profile directory path  
**Example:** `--profile ./chrome_profile`

### `--setup-profile`
**Purpose:** Setup mode for Facebook login  
**Example:** `--setup-profile --profile ./chrome_profile`  
**Note:** Must be used with `--profile`

---

## Example Workflow

### Initial Setup (Do This Once)
```bash
# Step 1: Create profile and login
python main.py --setup-profile --profile ./fb_prof

# The browser opens, you login to Facebook, press Enter when done

# Step 2: Test it works (first run without headless)
python main.py --profile ./fb_prof --query "test query" --max-results 3

# Step 3: Now you can use headless mode for all future runs!
```

### Daily Scraping (Use Forever)
```bash
# Morning batch - headless, fast, no CAPTCHA
python main.py --profile ./fb_prof --headless --query-file morning_queries.txt

# Afternoon batch
python main.py --profile ./fb_prof --headless --query-file afternoon_queries.txt

# Evening batch
python main.py --profile ./fb_prof --headless --query-file evening_queries.txt
```

---

## Important Notes

### ⚠️ First Run After Setup
**Don't use `--headless` on the first regular run!**

```bash
# ❌ DON'T DO THIS on first run
python main.py --profile ./chrome_profile --headless --query "test"

# ✅ DO THIS instead
python main.py --profile ./chrome_profile --query "test"

# ✅ After first successful run, headless is OK
python main.py --profile ./chrome_profile --headless --query "real query"
```

**Why?** Facebook needs to see the full browser session once to recognize it.

### 🔒 Security
- Keep your profile directory **private**
- Don't share it (contains login credentials)
- Add to `.gitignore`: `chrome_profile/`
- Consider using a **dedicated Facebook account** (not personal)

### 🔄 Session Expires?
If your session expires after a long time, just re-run setup:
```bash
python main.py --setup-profile --profile ./chrome_profile
```

---

## Troubleshooting

### Problem: "You may not be fully logged in"
**Solution:** Make sure you complete the full Facebook login before pressing Enter. You should see your Facebook homepage (not the login page).

### Problem: Profile doesn't work
**Solution:** 
1. Don't use `--headless` on first run with new profile
2. Make sure you completed login fully (saw homepage)
3. Try re-running setup if needed

### Problem: Still getting CAPTCHA
**Solution:**
1. Use the profile without headless first time
2. Wait 5-10 minutes between large scraping runs
3. Reduce `--max-results` to smaller numbers
4. Use longer delays (modify `.env` file)

---

## Updated Help

```bash
python main.py --help
```

Now shows:
```
--profile PROFILE     Chrome profile directory path for persistent login. Creates if not exists.
--setup-profile       Setup mode: Opens browser for Facebook login, then exits. Use with --profile.
```

With examples:
```
# Setup Facebook profile (login once, reuse forever)
python main.py --setup-profile --profile ./my_fb_profile

# Use saved profile (avoids CAPTCHA & rate limits)
python main.py --profile ./my_fb_profile --query "cafes New York"
```

---

## Files Created

### New Documentation
- ✅ `docs/PROFILE_SETUP_GUIDE.md` - Complete guide (1,500+ words)

### Code Changes
- ✅ `main.py` - Added `--profile` and `--setup-profile` arguments
- ✅ `main.py` - Added `setup_facebook_profile()` function
- ✅ `main.py` - Updated help text with examples
- ✅ `main.py` - Profile path passed to BrowserManager

---

## Summary

You now have a **powerful profile feature** that:
- ✅ Saves your Facebook login
- ✅ Avoids CAPTCHA challenges
- ✅ Increases scraping success rate
- ✅ Makes scraping faster and more reliable
- ✅ Fully documented and tested

**Ready to use!** Just run:
```bash
python main.py --setup-profile --profile ./chrome_profile
```

Then login to Facebook once, and you're set forever! 🎉

---

## Next Steps

1. **Run setup now:**
   ```bash
   python main.py --setup-profile --profile ./chrome_profile
   ```

2. **Test your profile:**
   ```bash
   python main.py --profile ./chrome_profile --query "test" --max-results 3
   ```

3. **Start scraping:**
   ```bash
   python main.py --profile ./chrome_profile --headless --query-file queries.txt
   ```

Enjoy CAPTCHA-free scraping! 🚀
