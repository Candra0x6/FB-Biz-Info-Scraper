# Quick Start Guide - Facebook Business Scraper

## 🚀 Quick Start (3 Steps)

### Step 1: Setup (First Time Only)
```bash
# Install dependencies
pip install -r requirements.txt

# Setup Chrome profile (login to Facebook once)
python main.py --setup-profile --profile ./chrome_profile
```

### Step 2: Add Your Queries
Edit `config/queries.txt`:
```
restaurants Chicago
cafes New York
hotels Miami
```

### Step 3: Run Scraper
```bash
python main.py --profile ./chrome_profile --query-file config/queries.txt
```

✅ **Done!** Check `output/facebook_businesses.xlsx`

---

## 📖 How It Works

```
┌─────────────────────────────────────────────────────────┐
│ PHASE 1: SEARCH GOOGLE                                  │
│ Input: "restaurants Chicago"                            │
│ Output: 20 Facebook page URLs                           │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ PHASE 2: SCRAPE EACH PAGE (One by One)                 │
│                                                          │
│ URL 1 → Visit → Load → Scroll → Extract HTML → Save    │
│ URL 2 → Visit → Load → Scroll → Extract HTML → Save    │
│ URL 3 → Visit → Load → Scroll → Extract HTML → Save    │
│ ... (continues for all URLs sequentially)               │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ PHASE 3: EXTRACT DATA                                   │
│ From HTML → Extract: Name, Phone, Website, Description │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ PHASE 4: EXPORT TO EXCEL                                │
│ Create: output/facebook_businesses.xlsx                 │
└─────────────────────────────────────────────────────────┘
```

---

## 💡 Common Commands

```bash
# Basic usage
python main.py --query "restaurants Chicago"

# With saved profile (recommended)
python main.py --profile ./chrome_profile --query "cafes NYC"

# Multiple queries from file
python main.py --query-file config/queries.txt

# Headless mode (no browser window)
python main.py --headless --query "hotels Miami"

# Custom output location
python main.py --query "spas LA" --output results/spas.xlsx

# Limit results
python main.py --query "gyms SF" --max-results 10

# CSV format
python main.py --query "salons" --format csv

# Debug mode
python main.py --verbose --save-snapshots --query "test"
```

---

## 📊 Output File

**Excel file contains:**
| Column | Example |
|--------|---------|
| Business Name | Chicago Pizza House |
| Phone Numbers | +1-312-555-0100, (312) 555-0100 |
| Website | chicagopizzahouse.com |
| Description | Best deep dish pizza in Chicago... |
| Facebook URL | facebook.com/chicagopizzahouse |
| Timestamp | 2025-10-17 10:30:00 |

**Location:** `output/facebook_businesses.xlsx`

---

## ⚙️ Key Options

| Option | Description |
|--------|-------------|
| `--query "text"` | Single search query |
| `--query-file path` | File with multiple queries |
| `--profile path` | Chrome profile (avoids login) |
| `--output path` | Output file location |
| `--format excel\|csv` | Output format |
| `--max-results N` | Results per query (default: 20) |
| `--headless` | Run browser in background |
| `--verbose` | Show debug information |
| `--save-snapshots` | Save HTML for debugging |

---

## ❓ FAQ

**Q: Do I need to login to Facebook?**
A: Only once with `--setup-profile`. Then reuse with `--profile`.

**Q: How many pages can I scrape?**
A: Start with 10-20 per query. Use profile to avoid limits.

**Q: Does it visit pages one by one?**
A: Yes! Sequential processing to avoid detection.

**Q: What if I get CAPTCHA?**
A: Use Chrome profile with saved login session.

**Q: Can I export to CSV?**
A: Yes! Use `--format csv`

---

## 🔧 Troubleshooting

**Problem:** No pages found
- ✅ Check internet connection
- ✅ Try more specific queries
- ✅ Check `--max-results` value

**Problem:** CAPTCHA or blocked
- ✅ Use `--profile ./chrome_profile`
- ✅ Run `--setup-profile` first
- ✅ Reduce `--max-results`

**Problem:** No data extracted
- ✅ Use `--save-snapshots` to debug
- ✅ Check page HTML with `--verbose`
- ✅ Some pages may have unusual layouts

**Problem:** Excel error
- ✅ Close Excel if file is open
- ✅ Check directory permissions
- ✅ Try `--format csv` instead

---

## 📁 Project Structure

```
fb-business-scrap/
├── main.py                    ← Run this!
├── config/
│   └── queries.txt           ← Your search queries
├── output/
│   └── *.xlsx                ← Results here
├── chrome_profile/           ← Saved login (create with --setup-profile)
└── logs/                     ← Error logs
```

---

## 🎯 Best Practices

1. ✅ **Use Chrome profile** - Setup once, use forever
2. ✅ **Start small** - Test with 5-10 results first
3. ✅ **Specific queries** - Better than generic ones
4. ✅ **Monitor output** - Use `--verbose` to see progress
5. ✅ **Check results** - Review Excel file after scraping

---

## 📚 More Information

- `WORKFLOW_GUIDE.md` - Detailed workflow explanation
- `README.md` - Full documentation
- `docs/` - Additional guides
- `test_workflow.py` - See workflow demonstration

---

**Ready to scrape? Start here:**
```bash
python main.py --query "your search term" --max-results 5
```

Happy scraping! 🎉
