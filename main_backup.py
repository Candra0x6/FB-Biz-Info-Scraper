"""
Facebook Business Info Scraper - Main Entry Point

Orchestrates the complete workflow:
1. Load search queries from file
2. Search Google for Facebook business pages
3. Scrape Facebook pages for business information
4. Extract structured data (names, phones, websites, descriptions)
5. Export results to Excel or CSV

Usage:
    python main.py [options]
    
Examples:
    python main.py --query "restaurants Chicago"
    python main.py --query-file queries.txt --output results.xlsx
    python main.py --headless --max-results 50 --format csv
"""

import sys
import argparse
import logging
from pathlib import Path
from typing import List, Dict
from datetime import datetime
import signal

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from config.settings import Settings
from src.scraper.browser_manager import BrowserManager
from src.scraper.google_search import GoogleSearcher
from src.scraper.facebook_scraper import FacebookScraper
from src.extractors.business_extractor import BusinessExtractor
from src.extractors.phone_extractor import PhoneExtractor
from src.export.excel_exporter import ExcelExporter

try:
    from tqdm import tqdm
    TQDM_AVAILABLE = True
except ImportError:
    TQDM_AVAILABLE = False

# Global browser manager for cleanup
browser_manager = None


def setup_logging(verbose: bool = False, log_file: str = None) -> None:
    """
    Configure logging for the application.
    
    Args:
        verbose: If True, set to DEBUG level
        log_file: Optional log file path
    """
    log_level = logging.DEBUG if verbose else logging.INFO
    
    # Create formatters
    console_formatter = logging.Formatter(
        '%(levelname)s: %(message)s'
    )
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Configure root logger
    logger = logging.getLogger()
    logger.setLevel(log_level)
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # File handler (if specified)
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
        
        logger.info(f"Logging to file: {log_file}")


def signal_handler(signum, frame):
    """Handle interrupt signals (Ctrl+C) gracefully."""
    global browser_manager
    
    print("\n\n[!] Interrupt received. Cleaning up...")
    
    if browser_manager:
        try:
            browser_manager.stop()
            print("[OK] Browser closed")
        except Exception as e:
            print(f"[X] Error closing browser: {e}")
    
    print("Exiting.")
    sys.exit(0)


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Facebook Business Info Scraper - Extract public business data from Facebook pages',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage
  python main.py --query "restaurants Chicago"
  python main.py --query-file queries.txt
  
  # Setup Facebook profile (login once, reuse forever)
  python main.py --setup-profile --profile ./my_fb_profile
  
  # Use saved profile (avoids CAPTCHA & rate limits)
  python main.py --profile ./my_fb_profile --query "cafes New York"
  
  # Advanced options
  python main.py --headless --max-results 50 --format csv
  python main.py --append --no-duplicates --verbose --log-file scraper.log
  
For more information, see README.md
        """
    )
    
    # Query input options (mutually exclusive)
    query_group = parser.add_mutually_exclusive_group()
    query_group.add_argument(
        '--query',
        type=str,
        help='Single search query to process'
    )
    query_group.add_argument(
        '--query-file',
        type=str,
        default='config/queries.txt',
        help='File containing search queries (one per line). Default: config/queries.txt'
    )
    
    # Output settings
    parser.add_argument(
        '--output',
        type=str,
        default='output/facebook_businesses.xlsx',
        help='Output file path. Default: output/facebook_businesses.xlsx'
    )
    parser.add_argument(
        '--format',
        type=str,
        choices=['excel', 'csv'],
        default='excel',
        help='Output format: excel or csv. Default: excel'
    )
    parser.add_argument(
        '--append',
        action='store_true',
        help='Append to existing output file instead of overwriting'
    )
    parser.add_argument(
        '--no-duplicates',
        action='store_true',
        default=True,
        help='Remove duplicate entries (enabled by default)'
    )
    parser.add_argument(
        '--no-style',
        action='store_true',
        help='Disable Excel styling (faster export)'
    )
    
    # Scraping settings
    parser.add_argument(
        '--max-results',
        type=int,
        default=20,
        help='Maximum results per search query. Default: 20'
    )
    parser.add_argument(
        '--no-scroll',
        action='store_true',
        help='Disable scrolling on Google search results'
    )
    parser.add_argument(
        '--scroll-facebook',
        action='store_true',
        default=True,
        help='Scroll Facebook pages to load dynamic content (enabled by default)'
    )
    
    # Browser settings
    parser.add_argument(
        '--headless',
        action='store_true',
        help='Run browser in headless mode (no visible window)'
    )
    parser.add_argument(
        '--browser',
        type=str,
        choices=['chrome', 'edge'],
        default='chrome',
        help='Browser to use. Default: chrome'
    )
    parser.add_argument(
        '--profile',
        type=str,
        help='Chrome profile directory path for persistent login. Creates if not exists.'
    )
    parser.add_argument(
        '--setup-profile',
        action='store_true',
        help='Setup mode: Opens browser for Facebook login, then exits. Use with --profile.'
    )
    
    # Logging and output
    parser.add_argument(
        '--verbose',
        '-v',
        action='store_true',
        help='Enable verbose logging (DEBUG level)'
    )
    parser.add_argument(
        '--log-file',
        type=str,
        help='Path to log file. Default: no file logging'
    )
    parser.add_argument(
        '--no-progress',
        action='store_true',
        help='Disable progress bars'
    )
    
    # Snapshot settings
    parser.add_argument(
        '--save-snapshots',
        action='store_true',
        help='Save HTML snapshots of scraped pages'
    )
    
    return parser.parse_args()


def load_queries(args) -> List[str]:
    """
    Load search queries from arguments or file.
    
    Args:
        args: Parsed command line arguments
    
    Returns:
        List of search queries
    """
    if args.query:
        # Single query from command line
        queries = [args.query]
        logging.info(f"Using single query: {args.query}")
    else:
        # Load from file
        query_file = Path(args.query_file)
        if not query_file.exists():
            logging.error(f"Query file not found: {query_file}")
            print(f"[X] Error: Query file not found: {query_file}")
            print(f"  Create the file or use --query to specify a query directly")
            sys.exit(1)
        
        try:
            with open(query_file, 'r', encoding='utf-8') as f:
                queries = [line.strip() for line in f if line.strip() and not line.startswith('#')]
            
            if not queries:
                logging.error(f"No valid queries found in {query_file}")
                print(f"[X] Error: No valid queries in {query_file}")
                sys.exit(1)
            
            logging.info(f"Loaded {len(queries)} queries from {query_file}")
        except Exception as e:
            logging.error(f"Failed to load queries: {e}")
            print(f"[X] Error reading query file: {e}")
            sys.exit(1)
    
    return queries


def setup_facebook_profile(args) -> int:
    """
    Setup mode: Open browser for Facebook login and save profile.
    
    Args:
        args: Parsed command line arguments
    
    Returns:
        Exit code (0 = success, 1 = failure)
    """
    print("\n" + "="*70)
    print("FACEBOOK PROFILE SETUP")
    print("="*70)
    print("\nThis will open a browser window for you to log into Facebook.")
    print("Your login session will be saved to the profile directory.\n")
    
    if not args.profile:
        print("[X] Error: --profile argument is required for setup mode")
        print("  Example: python main.py --setup-profile --profile ./chrome_profile")
        return 1
    
    profile_path = Path(args.profile).resolve()
    print(f"Profile directory: {profile_path}")
    
    if profile_path.exists():
        print(f"[!] Profile directory already exists. Existing data will be preserved.")
    else:
        print(f"[OK] Profile directory will be created.")
    
    print("\nPress Enter to open browser...")
    input()
    
    try:
        # Initialize browser with profile
        print("\n[*] Starting browser...")
        browser_manager = BrowserManager(
            browser_type=args.browser,
            headless=False,  # Always visible for login
            profile_path=str(profile_path)
        )
        
        driver = browser_manager.start()
        print("[OK] Browser started\n")
        
        # Navigate to Facebook
        print("[*] Opening Facebook login page...")
        driver.get("https://web.facebook.com/")
        
        print("\n" + "="*70)
        print("INSTRUCTIONS:")
        print("="*70)
        print("1. Log into Facebook in the browser window")
        print("2. Complete any security checks (2FA, etc.)")
        print("3. Make sure you see your Facebook homepage")
        print("4. Come back here and press Enter when done")
        print("="*70 + "\n")
        
        input("Press Enter after logging in...")
        
        # Verify login
        print("\n[*] Verifying login status...")
        current_url = driver.current_url
        
        if "login" in current_url.lower() or "checkpoint" in current_url.lower():
            print("[!] Warning: You may not be fully logged in")
            print(f"   Current URL: {current_url}")
            print("\n   Please complete the login process and try again.")
        else:
            print("[OK] Login appears successful!")
            print(f"   Current URL: {current_url}")
        
        print(f"\n[OK] Profile saved to: {profile_path}")
        print("\nYou can now use this profile with:")
        print(f"  python main.py --profile {profile_path} [other options]")
        print("\nNote: Do NOT use --headless mode with saved profiles on first run")
        print("      to ensure Facebook recognizes the session.\n")
        
        # Close browser
        browser_manager.stop()
        
        return 0
        
    except Exception as e:
        logging.error(f"Profile setup failed: {e}")
        print(f"\n[X] Error during setup: {e}")
        return 1


def run_scraper(args) -> Dict:
    """
    Run the complete scraping workflow.
    
    Args:
        args: Parsed command line arguments
    
    Returns:
        Dictionary with results and statistics
    """
    global browser_manager
    
    # Load queries
    queries = load_queries(args)
    print(f"\n[*] Loaded {len(queries)} search queries")
    
    # Initialize components
    print("\n[*] Initializing components...")
    
    try:
        settings = Settings()
        browser_manager = BrowserManager(
            browser_type=args.browser,
            headless=args.headless,
            profile_path=args.profile
        )
        
        # Start browser
        if args.profile:
            profile_path = Path(args.profile).resolve()
            print(f"  Starting {args.browser} browser with profile: {profile_path.name}")
        else:
            print(f"  Starting {args.browser} browser (no profile - fresh session)")
        
        if args.headless:
            print(f"  Running in headless mode")
        
        driver = browser_manager.start()
        
        # Initialize scrapers and extractors
        searcher = GoogleSearcher(driver)
        scraper = FacebookScraper(driver, save_snapshots=args.save_snapshots)
        business_extractor = BusinessExtractor(settings)
        phone_extractor = PhoneExtractor(settings)
        exporter = ExcelExporter(settings)
        
        print("  [OK] All components initialized\n")
        
    except Exception as e:
        logging.error(f"Failed to initialize: {e}")
        print(f"[X] Initialization failed: {e}")
        return {'success': False, 'error': str(e)}
    
    # Phase 1: Search Google for Facebook pages
    print("="*70)
    print("PHASE 1: DISCOVERING FACEBOOK PAGES")
    print("="*70)
    
    all_urls = []
    search_results = {}
    
    try:
        if TQDM_AVAILABLE and not args.no_progress:
            query_iterator = tqdm(queries, desc="Searching", unit="query")
        else:
            query_iterator = queries
        
        for query in query_iterator:
            try:
                if not TQDM_AVAILABLE or args.no_progress:
                    print(f"  Searching: {query}")
                
                urls = searcher.search(
                    query,
                    max_results=args.max_results,
                    scroll=not args.no_scroll
                )
                
                search_results[query] = urls
                all_urls.extend(urls)
                
                if not TQDM_AVAILABLE or args.no_progress:
                    print(f"    Found {len(urls)} Facebook pages")
                
            except Exception as e:
                logging.error(f"Search failed for '{query}': {e}")
                print(f"  [X] Search failed for '{query}': {e}")
                search_results[query] = []
        
        print(f"\n[OK] Discovery complete: {len(all_urls)} Facebook pages found\n")
        
    except Exception as e:
        logging.error(f"Search phase failed: {e}")
        print(f"[X] Search phase failed: {e}")
        browser_manager.stop()
        return {'success': False, 'error': f"Search failed: {e}"}
    
    if not all_urls:
        print("[!] Warning: No Facebook pages found")
        browser_manager.stop()
        return {
            'success': True,
            'queries': len(queries),
            'urls_found': 0,
            'pages_scraped': 0,
            'businesses_extracted': 0,
            'records_exported': 0,
            'output_file': ''
        }
    
    # Phase 2: Scrape Facebook pages
    print("="*70)
    print("PHASE 2: SCRAPING FACEBOOK PAGES")
    print("="*70)
    
    scraped_data = []
    
    try:
        if TQDM_AVAILABLE and not args.no_progress:
            url_iterator = tqdm(all_urls, desc="Scraping", unit="page")
        else:
            url_iterator = all_urls
        
        for url in url_iterator:
            try:
                if not TQDM_AVAILABLE or args.no_progress:
                    print(f"  Scraping: {url}")
                
                page_data = scraper.scrape_page(url, scroll=args.scroll_facebook)
                
                if page_data and page_data.get('html'):
                    scraped_data.append(page_data)
                    if not TQDM_AVAILABLE or args.no_progress:
                        print(f"    [OK] Success")
                else:
                    if not TQDM_AVAILABLE or args.no_progress:
                        print(f"    [!] No data extracted")
                
            except Exception as e:
                logging.error(f"Scraping failed for {url}: {e}")
                if not TQDM_AVAILABLE or args.no_progress:
                    print(f"    [X] Failed: {e}")
        
        print(f"\n[OK] Scraping complete: {len(scraped_data)}/{len(all_urls)} pages scraped\n")
        
    except Exception as e:
        logging.error(f"Scraping phase failed: {e}")
        print(f"[X] Scraping phase failed: {e}")
    finally:
        # Always close browser after scraping
        try:
            browser_manager.stop()
            print("[*] Browser closed\n")
        except Exception as e:
            logging.error(f"Failed to close browser: {e}")
    
    if not scraped_data:
        print("[!] Warning: No pages successfully scraped")
        return {
            'success': True,
            'queries': len(queries),
            'urls_found': len(all_urls),
            'pages_scraped': 0,
            'businesses_extracted': 0,
            'records_exported': 0,
            'output_file': ''
        }
    
    # Phase 3: Extract business information
    print("="*70)
    print("PHASE 3: EXTRACTING BUSINESS INFORMATION")
    print("="*70)
    
    businesses = []
    
    try:
        if TQDM_AVAILABLE and not args.no_progress:
            data_iterator = tqdm(scraped_data, desc="Extracting", unit="page")
        else:
            data_iterator = scraped_data
        
        for page_data in data_iterator:
            try:
                html = page_data.get('html', '')
                url = page_data.get('url', '')
                
                if not TQDM_AVAILABLE or args.no_progress:
                    print(f"  Extracting from: {url}")
                
                # Extract business info
                business_info = business_extractor.extract(html, url)
                
                # Extract phone numbers
                phones = phone_extractor.extract(html)
                if phones:
                    business_info['phone'] = phones[0]
                    if len(phones) > 1:
                        business_info['additional_phones'] = ', '.join(phones[1:])
                
                businesses.append(business_info)
                
                if not TQDM_AVAILABLE or args.no_progress:
                    name = business_info.get('name', 'Unknown')
                    print(f"    [OK] Extracted: {name}")
                
            except Exception as e:
                logging.error(f"Extraction failed for {page_data.get('url', 'unknown')}: {e}")
                if not TQDM_AVAILABLE or args.no_progress:
                    print(f"    [X] Extraction failed: {e}")
        
        print(f"\n[OK] Extraction complete: {len(businesses)} businesses extracted\n")
        
    except Exception as e:
        logging.error(f"Extraction phase failed: {e}")
        print(f"[X] Extraction phase failed: {e}")
        return {'success': False, 'error': f"Extraction failed: {e}"}
    
    if not businesses:
        print("[!] Warning: No business information extracted")
        return {
            'success': True,
            'queries': len(queries),
            'urls_found': len(all_urls),
            'pages_scraped': len(scraped_data),
            'businesses_extracted': 0,
            'records_exported': 0,
            'output_file': ''
        }
    
    # Phase 4: Export results
    print("="*70)
    print("PHASE 4: EXPORTING RESULTS")
    print("="*70)
    
    try:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        print(f"  Output file: {output_path}")
        print(f"  Format: {args.format}")
        print(f"  Append mode: {args.append}")
        print(f"  Remove duplicates: {args.no_duplicates}")
        
        if args.format == 'excel':
            result = exporter.export_to_excel(
                businesses,
                output_path,
                append=args.append,
                remove_duplicates=args.no_duplicates,
                apply_styling=not args.no_style
            )
        else:  # csv
            result = exporter.export_to_csv(
                businesses,
                output_path,
                append=args.append,
                remove_duplicates=args.no_duplicates
            )
        
        if result['success']:
            print(f"\n[OK] Export complete: {result['records_exported']} records exported")
            print(f"  File: {output_path}\n")
        else:
            print(f"\n[X] Export failed: {result.get('error', 'Unknown error')}\n")
            return {'success': False, 'error': result.get('error', 'Export failed')}
        
    except Exception as e:
        logging.error(f"Export phase failed: {e}")
        print(f"[X] Export failed: {e}")
        return {'success': False, 'error': f"Export failed: {e}"}
    
    # Return summary
    return {
        'success': True,
        'queries': len(queries),
        'urls_found': len(all_urls),
        'pages_scraped': len(scraped_data),
        'businesses_extracted': len(businesses),
        'output_file': str(output_path),
        'records_exported': result['records_exported']
    }


def print_summary(results: Dict) -> None:
    """
    Print final summary report.
    
    Args:
        results: Results dictionary from run_scraper
    """
    print("\n" + "="*70)
    print("SCRAPING COMPLETE - SUMMARY")
    print("="*70)
    
    if results.get('success'):
        print(f"[OK] SUCCESS!")
        print(f"\n  Queries processed: {results['queries']}")
        print(f"  Facebook pages found: {results['urls_found']}")
        print(f"  Pages scraped successfully: {results['pages_scraped']}")
        print(f"  Businesses extracted: {results['businesses_extracted']}")
        print(f"  Records exported: {results['records_exported']}")
        print(f"\n  Output file: {results['output_file']}")
    else:
        print(f"[X] FAILED")
        print(f"  Error: {results.get('error', 'Unknown error')}")
    
    print("="*70 + "\n")


def main():
    """Main entry point."""
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Parse arguments
    args = parse_arguments()
    
    # Setup logging
    setup_logging(verbose=args.verbose, log_file=args.log_file)
    
    # Handle profile setup mode
    if args.setup_profile:
        sys.exit(setup_facebook_profile(args))
    
    # Print banner
    print("\n" + "="*70)
    print("FACEBOOK BUSINESS INFO SCRAPER")
    print("="*70)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # Show profile status
    if args.profile:
        profile_path = Path(args.profile).resolve()
        if profile_path.exists():
            print(f"[OK] Using saved profile: {profile_path}")
            print(f"  This helps avoid CAPTCHA and rate limits!\n")
        else:
            print(f"[WARNING] Profile path does not exist: {profile_path}")
            print(f"   Run setup first: python main.py --setup-profile --profile {args.profile}\n")
    else:
        print("[WARNING] No profile specified!")
        print("  Without a persistent profile, you may encounter:")
        print("  - CAPTCHA challenges")
        print("  - Rate limiting")
        print("  - Need to login repeatedly")
        print("\n  [TIP] Recommended: Set up a profile first:")
        print(f"     python main.py --setup-profile --profile ./chrome_profile")
        print(f"  Then use it with:")
        print(f"     python main.py --profile ./chrome_profile --query \"your search\"\n")
    
    # Run scraper
    start_time = datetime.now()
    results = run_scraper(args)
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()
    
    # Print summary
    print_summary(results)
    
    # Print timing
    print(f"Duration: {duration:.1f} seconds")
    print(f"Finished: {end_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # Exit with appropriate code
    sys.exit(0 if results.get('success') else 1)


if __name__ == '__main__':
    main()
