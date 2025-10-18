# 🔍 Troubleshooting CAPTCHA Issues with Profile

## Your Issue
- `--setup-profile` works fine (no CAPTCHA)
- But running the scraper WITH profile still gets CAPTCHA
- This suggests the profile isn't being loaded correctly during scraping

---

## Diagnostic Steps

### Step 1: Run the Diagnostic Tool

```powershell
# This will check if your profile is working correctly
python diagnose_profile.py --profile ./chrome_profile
```

**What it checks:**
- ✅ Profile directory exists
- ✅ Cookies file exists and has data
- ✅ Facebook login status
- ✅ Cookie analysis (c_user, xs, datr)
- ✅ Anti-detection status (navigator.webdriver)

**Expected output if profile is working:**
```
[OK] Profile path exists
[OK] Default profile directory found
[OK] Cookies file found (XXX bytes)
[OK] APPEARS LOGGED IN
[OK] Found critical login cookies: c_user, xs, datr
[OK] navigator.webdriver = undefined
```

### Step 2: Common Issues & Solutions

#### Issue A: Profile Not Logged In
**Symptom:** Diagnostic shows "NOT LOGGED IN" or missing critical cookies

**Solution:**
```powershell
# Re-run setup
python main.py --setup-profile --profile ./chrome_profile

# Make sure to:
# 1. Login completely
# 2. See your Facebook homepage
# 3. Wait 5 seconds before pressing Enter
```

#### Issue B: Using Headless Mode Too Early
**Symptom:** Works in setup (visible) but fails in scraping (headless)

**Solution:**
```powershell
# DON'T use --headless on first scraping run
python main.py --profile ./chrome_profile --query "test" --max-results 3

# After first successful run, headless is OK
python main.py --profile ./chrome_profile --headless --query "your search"
```

#### Issue C: Multiple Chrome Instances
**Symptom:** Error about "user data directory is already in use"

**Solution:**
```powershell
# Close ALL Chrome windows first
Get-Process chrome -ErrorAction SilentlyContinue | Stop-Process -Force

# Then try again
python main.py --profile ./chrome_profile --query "test"
```

#### Issue D: Facebook Session Expired
**Symptom:** Profile loads but Facebook asks to login again

**Solution:**
```powershell
# Facebook sessions expire after ~30 days
# Just re-login using setup mode
python main.py --setup-profile --profile ./chrome_profile
```

---

## Best Practices to Avoid CAPTCHA

### 1. ALWAYS Use Profile
```powershell
# ✅ CORRECT
python main.py --profile ./chrome_profile --query "search"

# ❌ WRONG
python main.py --query "search"  # No profile = CAPTCHA!
```

### 2. First Run: Visible Mode
```powershell
# First time after setup: visible
python main.py --profile ./chrome_profile --query "test"

# Later runs: headless OK
python main.py --profile ./chrome_profile --headless --query "real work"
```

### 3. Don't Scrape Too Fast
```powershell
# ❌ BAD: 100 results at once
python main.py --profile ./chrome_profile --query "test" --max-results 100

# ✅ GOOD: 20 results at a time
python main.py --profile ./chrome_profile --query "test" --max-results 20
```

### 4. Add Delays Between Sessions
```powershell
# Scrape batch 1
python main.py --profile ./chrome_profile --query-file batch1.txt

# Wait 10 minutes
Start-Sleep -Seconds 600

# Scrape batch 2
python main.py --profile ./chrome_profile --query-file batch2.txt
```

### 5. Refresh Profile Periodically
```powershell
# Every 2-3 weeks, re-login
python main.py --setup-profile --profile ./chrome_profile
```

---

## Code Changes Made

### 1. Profile Path Now Set FIRST
**Before:** Headless settings before profile
**After:** Profile set first, then headless

**Why:** Ensures Chrome loads profile before applying other settings

### 2. Added Headless Warning
**New:** Warning when using profile + headless

**Output:**
```
[WARNING] Using headless mode with profile.
If you get CAPTCHA, run visible mode first to establish session.
```

### 3. Added Profile Verification
**New:** `_verify_profile_loaded()` method

**What it does:** Checks that profile storage is accessible after browser starts

### 4. Added Diagnostic Logging
**New:** Logs profile path when used

**Output:**
```
INFO: Using profile path: D:\...\chrome_profile
```

---

## Testing Workflow

### Complete Test Sequence:

```powershell
# 1. Close all Chrome windows
Get-Process chrome -ErrorAction SilentlyContinue | Stop-Process -Force

# 2. Setup profile (if needed)
python main.py --setup-profile --profile ./chrome_profile
# -> Login to Facebook
# -> Press Enter AFTER you see your homepage

# 3. Run diagnostic
python diagnose_profile.py --profile ./chrome_profile
# -> Should show "LOGGED IN" and critical cookies

# 4. Test scraping (VISIBLE mode first!)
python main.py --profile ./chrome_profile --query "test restaurant" --max-results 3 --verbose
# -> Should work without CAPTCHA

# 5. If step 4 works, try headless
python main.py --profile ./chrome_profile --headless --query "test" --max-results 3 --verbose
# -> Should also work

# 6. If step 5 works, do real scraping
python main.py --profile ./chrome_profile --query "your real search" --max-results 20
```

---

## Understanding the Logs

### Good Signs ✅
```
INFO: Using profile path: D:\...\chrome_profile
INFO: BrowserManager initialized: browser=chrome, headless=False, profile=True
Starting chrome browser with profile: chrome_profile
INFO: Profile verification complete
[*] Loaded 1 search queries
INFO: Starting browser (attempt 1/3)...
INFO: Browser started successfully: chrome
```

### Bad Signs ❌
```
[WARNING] Profile path does not exist
# Solution: Run setup first

ERROR: user data directory is already in use
# Solution: Close all Chrome windows

[X] Search failed: CAPTCHA detected
# Solution: Use visible mode first, don't use headless
```

---

## Advanced Debugging

### Check Chrome Process
```powershell
# See if Chrome is running
Get-Process chrome -ErrorAction SilentlyContinue

# Kill all Chrome processes
Get-Process chrome -ErrorAction SilentlyContinue | Stop-Process -Force
```

### Check Profile Directory
```powershell
# List profile contents
Get-ChildItem ./chrome_profile/Default/ -Recurse | Select-Object Name, Length

# Check cookies file size
(Get-Item ./chrome_profile/Default/Cookies).Length
# Should be > 100KB if logged in
```

### Run with Maximum Logging
```powershell
python main.py --profile ./chrome_profile --query "test" --verbose --log-file debug.log

# Then check the log
Get-Content debug.log -Tail 50
```

---

## Still Getting CAPTCHA?

### Checklist:

- [ ] Profile directory exists and has Cookies file
- [ ] Ran diagnostic tool - shows "LOGGED IN"
- [ ] Using `--profile` argument in your command
- [ ] NOT using `--headless` on first run after setup
- [ ] No other Chrome instances using same profile
- [ ] Facebook session hasn't expired (< 30 days)
- [ ] Not scraping too fast (< 50 results at once)
- [ ] Profile was set up correctly (saw homepage before pressing Enter)

### If All Checks Pass:

1. **Delete and recreate profile:**
```powershell
Remove-Item ./chrome_profile -Recurse -Force
python main.py --setup-profile --profile ./chrome_profile
```

2. **Try Edge browser instead:**
```powershell
python main.py --setup-profile --browser edge --profile ./edge_profile
python main.py --browser edge --profile ./edge_profile --query "test"
```

3. **Wait 1 hour before trying again** (rate limit cooldown)

4. **Check if your IP is flagged:**
   - Try from different network
   - Consider using proxy (advanced)

---

## Quick Reference

### Most Common Solution (90% of cases):
```powershell
# 1. Make sure Chrome is closed
Get-Process chrome -ErrorAction SilentlyContinue | Stop-Process -Force

# 2. Setup profile properly
python main.py --setup-profile --profile ./chrome_profile

# 3. First run: NO --headless
python main.py --profile ./chrome_profile --query "test"

# 4. After success: headless OK
python main.py --profile ./chrome_profile --headless --query "real work"
```

**That fixes it 90% of the time!** 🎯

---

**Need more help?** Run the diagnostic tool and share the output:
```powershell
python diagnose_profile.py --profile ./chrome_profile > diagnostic.txt
Get-Content diagnostic.txt
```
