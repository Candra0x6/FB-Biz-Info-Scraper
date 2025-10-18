"""
Centralized configuration management for the Facebook Business Info Scraper.
Loads settings from environment variables with sensible defaults.
"""

import os
from pathlib import Path
from typing import List, Dict, Any
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings:
    """Application settings loaded from environment variables."""
    
    # Project root directory
    ROOT_DIR = Path(__file__).parent.parent
    
    # Browser Settings
    HEADLESS_MODE: bool = os.getenv('HEADLESS_MODE', 'false').lower() == 'true'
    BROWSER_TYPE: str = os.getenv('BROWSER_TYPE', 'chrome').lower()
    USER_DATA_DIR: str = os.getenv('USER_DATA_DIR', '')
    
    # Rate Limiting (seconds)
    MIN_DELAY: float = float(os.getenv('MIN_DELAY', '2'))
    MAX_DELAY: float = float(os.getenv('MAX_DELAY', '6'))
    BATCH_REST_DELAY: int = int(os.getenv('BATCH_REST_DELAY', '60'))
    BATCH_SIZE: int = int(os.getenv('BATCH_SIZE', '10'))
    
    # Retry Settings
    MAX_RETRIES: int = int(os.getenv('MAX_RETRIES', '3'))
    RETRY_BACKOFF_MULTIPLIER: int = int(os.getenv('RETRY_BACKOFF_MULTIPLIER', '2'))
    
    # Scraping Settings
    MAX_RESULTS_PER_QUERY: int = int(os.getenv('MAX_RESULTS_PER_QUERY', '50'))
    SCROLL_PAUSE_TIME: float = float(os.getenv('SCROLL_PAUSE_TIME', '2'))
    PAGE_LOAD_TIMEOUT: int = int(os.getenv('PAGE_LOAD_TIMEOUT', '30'))
    
    # Output Settings
    OUTPUT_DIR: Path = ROOT_DIR / os.getenv('OUTPUT_DIR', 'output')
    OUTPUT_FILENAME: str = os.getenv('OUTPUT_FILENAME', 'results.xlsx')
    SAVE_HTML_SNAPSHOTS: bool = os.getenv('SAVE_HTML_SNAPSHOTS', 'false').lower() == 'true'
    SNAPSHOT_DIR: Path = ROOT_DIR / os.getenv('SNAPSHOT_DIR', 'snapshots')
    
    # Logging Settings
    LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO').upper()
    LOG_DIR: Path = ROOT_DIR / os.getenv('LOG_DIR', 'logs')
    LOG_FILENAME: str = os.getenv('LOG_FILENAME', 'scraper.log')
    
    # Query Settings
    QUERIES_FILE: Path = ROOT_DIR / os.getenv('QUERIES_FILE', 'config/queries.txt')
    
    # Facebook Page Selectors (CSS/XPath patterns)
    FB_SELECTORS: Dict[str, List[str]] = {
        'business_name': [
            'h1',
            '[role="main"] h1',
            'meta[property="og:title"]',
            'title'
        ],
        'description': [
            'meta[name="description"]',
            'meta[property="og:description"]',
            '[data-testid="page_about_card"]',
            '.profile_header_summary'
        ],
        'website': [
            'a[href*="http"]:not([href*="facebook.com"])',
            '[data-testid="page_website"]',
            'a[rel="nofollow external"]'
        ],
        'phone': [
            'a[href^="tel:"]',
            '[data-testid="page_phone"]',
            'text'  # Will use regex on page text
        ]
    }
    
    # Phone number regex patterns
    PHONE_PATTERNS: List[str] = [
        r'\+\d{1,3}\s?\d{1,14}',  # International format
        r'\(\d{3}\)\s?\d{3}[-\s]?\d{4}',  # US format (123) 456-7890
        r'\d{3}[-\s]\d{3}[-\s]\d{4}',  # US format 123-456-7890
        r'\d{3}\.\d{3}\.\d{4}',  # US format 123.456.7890
        r'\d{10,}',  # 10+ digits
    ]
    
    # Google Search Settings
    GOOGLE_SEARCH_URL: str = 'https://www.google.com/search'
    GOOGLE_RESULTS_PER_PAGE: int = 10
    GOOGLE_MAX_SCROLL_ATTEMPTS: int = 5
    
    # Facebook URL patterns to accept
    FB_PAGE_PATTERNS: List[str] = [
        r'facebook\.com/pages/',
        r'facebook\.com/[^/]+/?$',  # facebook.com/pagename
        r'facebook\.com/profile\.php\?id=\d+',  # Business profile IDs
    ]
    
    # Facebook URL patterns to reject
    FB_REJECT_PATTERNS: List[str] = [
        r'facebook\.com/[^/]+/posts/',  # Individual posts
        r'facebook\.com/[^/]+/photos/',  # Photo albums
        r'facebook\.com/[^/]+/videos/',  # Videos
        r'facebook\.com/events/',  # Events
        r'facebook\.com/groups/',  # Groups
        r'facebook\.com/marketplace/',  # Marketplace
        r'facebook\.com/watch/',  # Watch
        r'facebook\.com/gaming/',  # Gaming
    ]
    
    @classmethod
    def ensure_directories(cls) -> None:
        """Create necessary directories if they don't exist."""
        cls.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        cls.LOG_DIR.mkdir(parents=True, exist_ok=True)
        if cls.SAVE_HTML_SNAPSHOTS:
            cls.SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    
    @classmethod
    def get_output_path(cls, filename: str = None) -> Path:
        """Get full path for output file."""
        if filename is None:
            filename = cls.OUTPUT_FILENAME
        return cls.OUTPUT_DIR / filename
    
    @classmethod
    def get_log_path(cls) -> Path:
        """Get full path for log file."""
        return cls.LOG_DIR / cls.LOG_FILENAME
    
    @classmethod
    def validate(cls) -> None:
        """Validate settings and raise errors if invalid."""
        if cls.MIN_DELAY > cls.MAX_DELAY:
            raise ValueError("MIN_DELAY cannot be greater than MAX_DELAY")
        
        if cls.BROWSER_TYPE not in ['chrome', 'edge']:
            raise ValueError(f"Invalid BROWSER_TYPE: {cls.BROWSER_TYPE}. Must be 'chrome' or 'edge'")
        
        if cls.LOG_LEVEL not in ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']:
            raise ValueError(f"Invalid LOG_LEVEL: {cls.LOG_LEVEL}")
        
        if cls.MAX_RETRIES < 0:
            raise ValueError("MAX_RETRIES must be non-negative")
    
    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        """Convert settings to dictionary for logging/debugging."""
        return {
            'headless_mode': cls.HEADLESS_MODE,
            'browser_type': cls.BROWSER_TYPE,
            'min_delay': cls.MIN_DELAY,
            'max_delay': cls.MAX_DELAY,
            'max_retries': cls.MAX_RETRIES,
            'max_results_per_query': cls.MAX_RESULTS_PER_QUERY,
            'output_dir': str(cls.OUTPUT_DIR),
            'log_level': cls.LOG_LEVEL,
        }


# Initialize directories on import
Settings.ensure_directories()

# Validate settings on import
Settings.validate()
