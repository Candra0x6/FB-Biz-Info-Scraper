# Facebook Profile Setup Guide

## Overview
Using a persistent Chrome profile allows you to:
- ✅ Log into Facebook once and reuse the session
- ✅ Avoid CAPTCHA challenges (Facebook recognizes your logged-in session)
- ✅ Access more data (logged-in users see more content)
- ✅ Reduce rate limiting (Facebook is less suspicious of logged-in users)

---

## Step-by-Step Setup

### Step 1: Setup Your Facebook Profile

Run this command to open a browser for Facebook login:

```bash
python main.py --setup-profile --profile ./chrome_profile
```

**What this does:**
1. Creates a new Chrome profile directory at `./chrome_profile`
2. Opens a Chrome browser window
3. Navigates to Facebook login page
4. Waits for you to log in
5. Saves your session (cookies, login state)

### Step 2: Log Into Facebook

When the browser opens:
1. **Log in** with your Facebook account
2. Complete any **2FA/security checks** if prompted
3. Make sure you see your **Facebook homepage** (not the login page)
4. Return to the terminal and **press Enter**

The script will verify your login and save the profile.

### Step 3: Use Your Saved Profile

Now you can run the scraper with your saved profile:

```bash
# Using saved profile (NO HEADLESS on first run)
python main.py --profile ./chrome_profile --query "restaurants Chicago"
```

**Important:** Don't use `--headless` mode the first time with a saved profile. Facebook needs to recognize the session in a visible browser first.

### Step 4: Subsequent Runs (Can Use Headless)

After the first successful run, you can use headless mode:

```bash
python main.py --profile ./chrome_profile --headless --query "cafes Seattle"
```

---

## Complete Usage Examples

### Setup Mode
```bash
# Create and setup profile
python main.py --setup-profile --profile ./fb_profile

# Setup with Edge browser
python main.py --setup-profile --profile ./fb_profile --browser edge
```

### Normal Scraping with Profile
```bash
# Single query with profile
python main.py --profile ./chrome_profile --query "plumbers Chicago"

# Multiple queries from file
python main.py --profile ./chrome_profile --query-file queries.txt

# With all options
python main.py \
  --profile ./chrome_profile \
  --query-file queries.txt \
  --output results.xlsx \
  --max-results 50 \
  --verbose \
  --log-file scraper.log
```

### Headless Mode (After First Run)
```bash
# Headless with profile (faster, no visible window)
python main.py --profile ./chrome_profile --headless --query "cafes NYC"
```

---

## Benefits of Using Profiles

### 1. **Avoid CAPTCHA**
- Google shows CAPTCHA to suspicious automated traffic
- Logged-in Facebook users are less likely to trigger CAPTCHA
- Your saved session makes the scraper look like a normal user

### 2. **Access More Data**
- Some Facebook pages show more info to logged-in users
- Business contact information may be more visible
- Page about sections are fuller

### 3. **Better Rate Limits**
- Facebook is less aggressive with rate limiting for logged-in users
- You can scrape more pages without getting blocked

### 4. **Session Persistence**
- No need to log in every time
- Cookies and authentication persist across runs
- Saves time on subsequent runs

---

## Profile Storage Location

The profile directory contains:
```
chrome_profile/
├── Default/
│   ├── Cookies           # Your login cookies
│   ├── Preferences       # Browser settings
│   ├── Local Storage/    # Facebook session data
│   └── ...
└── ...
```

**Security Note:** 
- Keep the profile directory private
- Don't share it (contains your login credentials)
- Add to `.gitignore` if using version control

---

## Troubleshooting

### Problem: "You may not be fully logged in"
**Solution:** Complete the full Facebook login process before pressing Enter. Make sure you see your homepage.

### Problem: Profile doesn't persist
**Solution:** Don't use `--headless` on first run with a new profile. Facebook needs to see the full browser.

### Problem: Session expires
**Solution:** Re-run setup mode to log in again:
```bash
python main.py --setup-profile --profile ./chrome_profile
```

### Problem: Multiple profiles
**Solution:** Create separate profile directories for different accounts:
```bash
python main.py --setup-profile --profile ./profile_account1
python main.py --setup-profile --profile ./profile_account2
```

---

## Best Practices

### 1. **First Run Without Headless**
```bash
# First run - visible browser
python main.py --profile ./chrome_profile --query "test query"

# Subsequent runs - can use headless
python main.py --profile ./chrome_profile --headless --query "real query"
```

### 2. **Use Delays Between Runs**
Even with a logged-in profile, don't scrape too aggressively:
```bash
# Wait 5-10 minutes between large scraping sessions
python main.py --profile ./chrome_profile --query-file batch1.txt
# ... wait ...
python main.py --profile ./chrome_profile --query-file batch2.txt
```

### 3. **Monitor Your Account**
- Check for Facebook security notifications
- Use 2FA for added security
- Use a dedicated Facebook account (not your personal one)

### 4. **Backup Your Profile**
```bash
# Backup profile directory
cp -r ./chrome_profile ./chrome_profile_backup
```

---

## Quick Reference

| Command | Purpose |
|---------|---------|
| `--setup-profile` | Setup mode (login and save) |
| `--profile PATH` | Use saved profile at PATH |
| `--browser chrome/edge` | Choose browser |
| `--headless` | Run without visible window (after first run) |

---

## Example Workflow

### Initial Setup
```bash
# 1. Create profile and login
python main.py --setup-profile --profile ./fb_prof

# 2. Test with visible browser
python main.py --profile ./fb_prof --query "test" --max-results 3

# 3. Verify it works
# If successful, you can now use headless mode
```

### Daily Scraping
```bash
# Morning batch
python main.py --profile ./fb_prof --headless --query-file morning.txt

# Afternoon batch  
python main.py --profile ./fb_prof --headless --query-file afternoon.txt
```

---

## Summary

✅ **Setup once** with `--setup-profile --profile ./path`  
✅ **Log in** to Facebook in the browser  
✅ **Reuse forever** with `--profile ./path`  
✅ **Avoid CAPTCHA** and rate limits  
✅ **Scrape faster** with logged-in access  

**Remember:** Use responsibly and respect Facebook's Terms of Service!
