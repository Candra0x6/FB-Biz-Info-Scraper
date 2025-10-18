# 🚀 Quick Start: Facebook Profile Setup

## One-Time Setup (2 minutes)

### Step 1: Run Setup Command
```bash
python main.py --setup-profile --profile ./chrome_profile
```

### Step 2: Login to Facebook
1. Browser window opens automatically
2. Go to Facebook and **login** with your account
3. Complete any 2FA/security checks
4. Make sure you see your **Facebook homepage**
5. Return to terminal and press **Enter**

✅ **Done!** Your session is saved forever!

---

## Daily Usage

### First Run (Visible Browser)
```bash
python main.py --profile ./chrome_profile --query "test query" --max-results 3
```

### All Future Runs (Headless - Fast!)
```bash
python main.py --profile ./chrome_profile --headless --query-file queries.txt
```

---

## Why Use Profiles?

| Without Profile | With Profile |
|----------------|--------------|
| ❌ CAPTCHA challenges | ✅ No CAPTCHA |
| ❌ Rate limits | ✅ Higher limits |
| ❌ Limited data | ✅ Full data access |
| ❌ Frequent blocks | ✅ Reliable scraping |

---

## Pro Tips

### 💡 Tip 1: Use Dedicated Account
Create a separate Facebook account for scraping (not your personal one)

### 💡 Tip 2: Don't Rush
Wait 5-10 minutes between large scraping sessions

### 💡 Tip 3: Start Small
Test with `--max-results 3` before running large batches

### 💡 Tip 4: Keep Profile Private
Add to `.gitignore`:
```
chrome_profile/
```

---

## Common Commands

### Setup
```bash
# Create profile
python main.py --setup-profile --profile ./chrome_profile
```

### Basic Scraping
```bash
# Single query
python main.py --profile ./chrome_profile --query "pizza NYC"

# Query file
python main.py --profile ./chrome_profile --query-file queries.txt

# Headless mode
python main.py --profile ./chrome_profile --headless --query "cafes LA"
```

### Production Scraping
```bash
# Full options
python main.py \
  --profile ./chrome_profile \
  --headless \
  --query-file queries.txt \
  --output results.xlsx \
  --max-results 50 \
  --append \
  --verbose \
  --log-file scraper.log
```

---

## Need Help?

📖 **Full Guide:** `docs/PROFILE_SETUP_GUIDE.md`  
📋 **Summary:** `PROFILE_FEATURE_SUMMARY.md`  
❓ **Help:** `python main.py --help`

---

**Ready? Let's go!** 🚀

```bash
python main.py --setup-profile --profile ./chrome_profile
```
