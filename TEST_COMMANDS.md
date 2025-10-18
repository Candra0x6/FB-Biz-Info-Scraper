# 🧪 Test Commands - Run These in Order

## Your Profile is WORKING! ✅

The diagnostic shows your profile has:
- ✅ Facebook login cookies
- ✅ Stealth features active
- ✅ You're logged into Facebook

So the issue is likely **HOW you're running the scraper**.

---

## Test Commands (Run in Order)

### Test 1: Basic Scraping (Visible Mode)
```powershell
# This should work WITHOUT CAPTCHA
python main.py --profile ./chrome_profile --query "test restaurant" --max-results 3 --verbose
```

**Expected:** No CAPTCHA, finds 3 Facebook pages

**If it works:** The profile is fine! Continue to Test 2.

**If CAPTCHA:** Tell me exactly where you get CAPTCHA:
- On Google search page?
- On Facebook page?
- Immediately or after several pages?

---

### Test 2: Headless Mode
```powershell
# Only try this if Test 1 worked
python main.py --profile ./chrome_profile --headless --query "test" --max-results 3 --verbose
```

**Expected:** Should also work (after Test 1 establishes session)

**If CAPTCHA:** Don't use `--headless` mode! It's less stealthy.

---

### Test 3: More Results
```powershell
# Only try this if Tests 1 & 2 worked
python main.py --profile ./chrome_profile --query "pizza restaurant" --max-results 10 --verbose
```

**Expected:** Works fine

**If CAPTCHA after X pages:** You're hitting rate limits. Reduce `--max-results`

---

## Most Likely Issue

Based on the diagnostic, I think you're getting CAPTCHA because:

### Issue #1: Using --headless Mode ❌
```powershell
# DON'T DO THIS on first run
python main.py --profile ./chrome_profile --headless --query "test"
```

**Solution:** Remove `--headless` flag
```powershell
# DO THIS instead
python main.py --profile ./chrome_profile --query "test"
```

### Issue #2: Too Many Results Too Fast ❌
```powershell
# DON'T DO THIS
python main.py --profile ./chrome_profile --query "test" --max-results 100
```

**Solution:** Start with small numbers
```powershell
# DO THIS instead
python main.py --profile ./chrome_profile --query "test" --max-results 10
```

### Issue #3: Google vs Facebook CAPTCHA
**Google CAPTCHA:** Shows on search results page
- **Solution:** Add `--no-scroll` flag
- **Solution:** Reduce `--max-results`

**Facebook CAPTCHA:** Shows when opening Facebook pages
- **Solution:** Your profile should prevent this (it's working!)
- **Solution:** Make sure you're logged in first

---

## Diagnostic Summary

Your setup:
- ✅ Profile: WORKING (logged into Facebook)
- ✅ Cookies: PRESENT (xs, c_user, datr)
- ✅ Stealth: ACTIVE (navigator.webdriver = undefined)
- ✅ Browser: Chrome with enhanced anti-detection

The profile is **100% functional**!

---

## What to Do Now

### Step 1: Run Test 1 (IMPORTANT!)
```powershell
python main.py --profile ./chrome_profile --query "test restaurant" --max-results 3 --verbose
```

### Step 2: Tell Me:
1. **Did it work?** (Yes/No)
2. **If No, where did CAPTCHA appear?**
   - On Google search page?
   - On Facebook page?
   - After how many pages?
3. **What exact command did you run?**
4. **Are you using --headless flag?**

### Step 3: Check the Output
Look for these lines in the output:
```
INFO: Using profile path: D:\...\chrome_profile
INFO: BrowserManager initialized: browser=chrome, headless=False, profile=True
Starting chrome browser with profile: chrome_profile
```

If you see `headless=True`, that's your problem!

---

## Quick Fix Commands

### If Getting Google CAPTCHA:
```powershell
# Try with --no-scroll
python main.py --profile ./chrome_profile --query "test" --max-results 5 --no-scroll
```

### If Getting Facebook CAPTCHA:
```powershell
# Make sure profile is loaded
python diagnose_profile.py --profile ./chrome_profile

# Then try scraping
python main.py --profile ./chrome_profile --query "test" --max-results 3
```

### If Still Getting CAPTCHA:
```powershell
# Wait 30 minutes (rate limit cooldown)
# Then try again with fewer results
python main.py --profile ./chrome_profile --query "test" --max-results 3 --no-scroll
```

---

## Copy-Paste Ready Commands

```powershell
# Close Chrome
Get-Process chrome -ErrorAction SilentlyContinue | Stop-Process -Force

# Test scraping (THIS SHOULD WORK!)
python main.py --profile ./chrome_profile --query "test restaurant" --max-results 3 --verbose

# If above works, try more results
python main.py --profile ./chrome_profile --query "pizza chicago" --max-results 10

# Real scraping
python main.py --profile ./chrome_profile --query "your actual search" --max-results 20 --output results.xlsx
```

---

**Your profile is working perfectly!** 🎉

The CAPTCHA is likely from:
1. Using `--headless` mode (don't use it!)
2. Scraping too fast (reduce `--max-results`)
3. Google rate limiting (use `--no-scroll`)

**Try Test 1 above and let me know what happens!** 🚀
