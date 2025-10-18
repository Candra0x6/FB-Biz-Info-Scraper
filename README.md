# Facebook Business Info Scraper

> **⚠️ Legal Notice**: This tool is designed for educational purposes and small-scale lead generation using **publicly available data only**. Users are responsible for ensuring compliance with Facebook's Terms of Service, Google's Terms of Service, and applicable laws in their jurisdiction. Never use this tool to access non-public data or bypass authentication.

## Overview

The Facebook Business Info Scraper is an automated tool that discovers public Facebook Business Pages through Google searches and extracts publicly available business information including:

- Business Name
- Description/About
- Website URL
- Phone Number
- Source URL (Facebook page link)

The tool exports all collected data to Excel format for easy analysis and downstream use.

## Features

✅ **Query-Driven Discovery**: Use customizable Google search queries to find Facebook pages  
✅ **Automated Extraction**: Extract business information without Facebook login  
✅ **Rate Limiting**: Built-in delays and retry logic to reduce blocking risk  
✅ **Excel Export**: Clean, formatted Excel output with all extracted data  
✅ **Dry-Run Mode**: Test your queries without actual scraping  
✅ **Configurable**: Extensive configuration via environment variables  
✅ **Logging**: Comprehensive logging for debugging and monitoring  
✅ **Retry Logic**: Automatic retries with exponential backoff  
✅ **HTML Snapshots**: Optional saving of page HTML for inspection

## Requirements

- Python 3.10 or higher
- Chrome or Edge browser installed
- Windows, macOS, or Linux

## Quick Start

### Windows

```powershell
# 1. Run the setup script
.\setup.ps1

# 2. Edit your search queries
notepad config\queries.txt

# 3. Run the scraper
python main.py
```

### macOS/Linux

```bash
# 1. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create .env file
cp .env.example .env

# 4. Edit your search queries
nano config/queries.txt

# 5. Run the scraper
python main.py
```

## Installation

### Step 1: Clone or Download

```bash
git clone <repository-url>
cd fb-business-scrap
```

### Step 2: Set Up Environment

**Option A: Automated (Windows)**
```powershell
.\setup.ps1
```

**Option B: Manual**
```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
.\venv\Scripts\Activate.ps1

# Activate (macOS/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
```

### Step 3: Configure

Edit `.env` file to customize settings (optional):

```ini
HEADLESS_MODE=false          # Set to true for background operation
MAX_RESULTS_PER_QUERY=50     # Limit results per query
MIN_DELAY=2                  # Minimum delay between actions
MAX_DELAY=6                  # Maximum delay between actions
```

Edit `config/queries.txt` with your search queries:

```
site:facebook.com "restaurant" "Los Angeles" "Call Now"
site:facebook.com "dentist" "Miami" "Book Appointment"
```

## Usage

### Basic Usage

```bash
python main.py
```

### Command Line Options

```bash
# Dry-run mode (discover URLs without scraping)
python main.py --dry-run

# Headless mode (no browser window)
python main.py --headless

# Custom queries file
python main.py --queries my_queries.txt

# Custom output file
python main.py --output my_results.xlsx

# Limit results per query
python main.py --max-per-query 20

# Save HTML snapshots
python main.py --snapshot-html

# Combine options
python main.py --headless --max-per-query 30 --output results.xlsx
```

### Advanced Usage

```bash
# Use custom browser profile (maintain cookies)
python main.py --profile-path ./chrome_profile

# Enable verbose logging
# (Edit .env: LOG_LEVEL=DEBUG)
python main.py

# Run specific queries only
echo "site:facebook.com 'pizza' 'New York'" > test_queries.txt
python main.py --queries test_queries.txt --max-per-query 5
```

## Configuration

### Environment Variables

All settings can be configured in the `.env` file:

| Variable | Default | Description |
|----------|---------|-------------|
| `HEADLESS_MODE` | false | Run browser in background |
| `BROWSER_TYPE` | chrome | Browser to use (chrome/edge) |
| `MIN_DELAY` | 2 | Minimum delay between actions (seconds) |
| `MAX_DELAY` | 6 | Maximum delay between actions (seconds) |
| `MAX_RETRIES` | 3 | Number of retry attempts |
| `MAX_RESULTS_PER_QUERY` | 50 | Limit per search query |
| `SAVE_HTML_SNAPSHOTS` | false | Save page HTML for debugging |
| `LOG_LEVEL` | INFO | Logging verbosity |

### Query Syntax

Queries use Google search syntax:

```
site:facebook.com "keyword" "location" "action"
```

**Examples:**
- `site:facebook.com "coffee shop" "Seattle" "Open Now"`
- `site:facebook.com "plumber" "Chicago" intitle:"Services"`
- `site:facebook.com "restaurant" "New York" "delivery"`

**Tips:**
- Use quotes for exact phrase matching
- Include location for local businesses
- Add action words (Call, Book, Order) to find active pages
- Test queries in Google first to verify results

## Output

### Excel File Structure

The tool generates an Excel file with the following columns:

| Column | Description |
|--------|-------------|
| Business Name | Extracted business name |
| Description | Page description/about text |
| Website | External website URL (if found) |
| Phone | Phone number (if found) |
| Source URL | Facebook page URL |
| Query | Search query used |
| Timestamp | When the data was extracted |
| Parse Status | Success/failure status |

### Output Location

- Default: `output/results.xlsx`
- CSV backup: `output/results.csv`
- Logs: `logs/scraper.log`
- Snapshots: `snapshots/*.html` (if enabled)

## Project Structure

```
fb-business-scrap/
├── config/               # Configuration files
│   ├── settings.py      # Settings management
│   └── queries.txt      # Search queries
├── src/
│   ├── scraper/         # Web scraping modules
│   ├── extractors/      # Data extraction logic
│   ├── utils/           # Utility functions
│   └── export/          # Export functionality
├── tests/               # Unit tests
├── output/              # Generated Excel/CSV files
├── logs/                # Log files
├── main.py              # Main entry point
└── requirements.txt     # Python dependencies
```

## Troubleshooting

### "ChromeDriver not found"

**Solution**: The tool automatically downloads ChromeDriver. Ensure you have Chrome installed and internet access.

### "CAPTCHA detected"

**Solution**: Reduce scraping frequency by:
- Increasing delays in `.env` (MIN_DELAY, MAX_DELAY)
- Reducing MAX_RESULTS_PER_QUERY
- Using longer BATCH_REST_DELAY
- Running in smaller batches

### "No results found"

**Solution**: 
- Verify queries in Google search first
- Check that queries include `site:facebook.com`
- Ensure Facebook pages exist for your search terms
- Try broader search terms

### "Permission denied" errors

**Windows**: Run PowerShell as Administrator:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### "Module not found" errors

**Solution**: Ensure virtual environment is activated and dependencies installed:
```bash
pip install -r requirements.txt
```

## Best Practices

### Responsible Scraping

1. **Start Small**: Test with 5-10 queries first
2. **Use Conservative Delays**: Keep MIN_DELAY at 2 seconds or higher
3. **Respect Rate Limits**: Don't run continuously for hours
4. **Monitor Logs**: Watch for blocking indicators
5. **Take Breaks**: Run in batches with rest periods

### Data Quality

1. **Review Queries**: Test in Google first
2. **Check Output**: Manually verify a sample of results
3. **Handle Gaps**: Not all pages have phone/website
4. **Deduplicate**: Tool handles duplicates automatically

### Legal Compliance

1. **Public Data Only**: This tool only accesses public pages
2. **Terms of Service**: Review and comply with Facebook/Google ToS
3. **Privacy Laws**: Ensure compliance with GDPR, CCPA, etc.
4. **Commercial Use**: Seek legal counsel for commercial applications

## Limitations

- ⚠️ **No Login**: Cannot access private or restricted pages
- ⚠️ **Public Data Only**: Only extracts visible public information
- ⚠️ **Rate Limiting**: Subject to Google/Facebook rate limits
- ⚠️ **Layout Changes**: Facebook layout changes may affect extraction
- ⚠️ **No CAPTCHA Bypass**: Stops when CAPTCHA encountered
- ⚠️ **No Guarantee**: Extraction success depends on page structure

## Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src

# Run specific test file
pytest tests/test_extractors.py

# Verbose output
pytest -v
```

## Development

### Adding New Features

1. Create feature branch
2. Add tests for new functionality
3. Update documentation
4. Submit pull request

### Code Style

- Follow PEP 8
- Use type hints
- Add docstrings to all functions
- Keep functions small and focused

## Support

For issues, questions, or contributions:

1. Check existing documentation
2. Review troubleshooting section
3. Check logs in `logs/scraper.log`
4. Open an issue with detailed information

## License

This project is provided as-is for educational purposes. Users are responsible for compliance with all applicable laws and terms of service.

## Changelog

### Version 1.0.0 (2025-10-17)
- Initial release
- Google search-based discovery
- Facebook page scraping
- Excel export
- Rate limiting and retry logic
- Comprehensive configuration
- Dry-run mode
- HTML snapshot support

---

**Remember**: Always scrape responsibly and ethically. Respect rate limits and terms of service.
