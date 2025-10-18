"""
Browser Manager - Selenium WebDriver lifecycle management.

Handles browser initialization, configuration, and cleanup with anti-detection
measures and automatic driver installation.
"""

import logging
import time
from typing import Optional, Dict, Any
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.common.exceptions import WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.microsoft import EdgeChromiumDriverManager
from fake_useragent import UserAgent

from config.settings import Settings

logger = logging.getLogger(__name__)


class BrowserManager:
    """
    Manages Selenium WebDriver lifecycle with anti-detection measures.
    
    Features:
    - Chrome and Edge support
    - Automatic driver installation
    - Headless mode support
    - User-agent rotation
    - Anti-bot detection measures
    - Context manager support
    - Profile/cookie persistence
    """
    
    def __init__(
        self,
        browser_type: str = None,
        headless: bool = None,
        profile_path: str = None
    ):
        """
        Initialize browser manager.
        
        Args:
            browser_type: Browser to use ('chrome' or 'edge')
            headless: Run in headless mode
            profile_path: Path to user data directory for persistent profile
        """
        self.browser_type = browser_type or Settings.BROWSER_TYPE
        self.headless = headless if headless is not None else Settings.HEADLESS_MODE
        
        # Convert profile path to absolute path and ensure it's writable
        if profile_path:
            from pathlib import Path
            profile_path_obj = Path(profile_path).resolve()
            
            # Create directory if it doesn't exist
            try:
                profile_path_obj.mkdir(parents=True, exist_ok=True)
                logger.info(f"Profile directory ensured: {profile_path_obj}")
            except Exception as e:
                logger.warning(f"Could not create profile directory: {e}")
            
            # Use forward slashes for Chrome (even on Windows)
            self.profile_path = str(profile_path_obj).replace('\\', '/')
        else:
            self.profile_path = Settings.USER_DATA_DIR
        
        self.driver: Optional[webdriver.Remote] = None
        self._user_agent = None
        
        logger.info(
            f"BrowserManager initialized: browser={self.browser_type}, "
            f"headless={self.headless}, profile={bool(self.profile_path)}"
        )
    
    def _get_user_agent(self) -> str:
        """Get a random user agent."""
        if not self._user_agent:
            try:
                ua = UserAgent()
                self._user_agent = ua.random
            except Exception as e:
                logger.warning(f"Failed to get random user agent: {e}")
                # Fallback to a reasonable default
                self._user_agent = (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                )
        return self._user_agent
    
    def _create_chrome_options(self) -> ChromeOptions:
        """Create Chrome options with advanced anti-detection measures."""
        options = ChromeOptions()
        
        # User data directory for persistent profile (CRITICAL for avoiding CAPTCHA)
        # IMPORTANT: Set this FIRST before other options
        if self.profile_path:
            logger.info(f"Using profile path: {self.profile_path}")
            
            # Add user data directory (Chrome needs this to be writable)
            options.add_argument(f"--user-data-dir={self.profile_path}")
            
            # Use default profile directory
            options.add_argument("--profile-directory=Default")
            
            # CRITICAL: When using profile, DON'T use headless on first run!
            if self.headless:
                logger.warning(
                    "Using headless mode with profile. "
                    "If you get CAPTCHA, run visible mode first to establish session."
                )
        
        # Headless mode with stealth settings
        if self.headless:
            options.add_argument("--headless=new")
            options.add_argument("--window-size=1920,1080")
        else:
            # Start maximized in visible mode
            options.add_argument("--start-maximized")
        
        # CRITICAL: Remove automation flags
        options.add_experimental_option("excludeSwitches", [
            "enable-automation",
            "enable-logging"
        ])
        options.add_experimental_option("useAutomationExtension", False)
        
        # Additional stealth preferences
        prefs = {
            # Disable automation flags
            "credentials_enable_service": False,
            "profile.password_manager_enabled": False,
            # Disable images for faster loading (optional - uncomment if needed)
            # "profile.managed_default_content_settings.images": 2,
            # Disable notifications
            "profile.default_content_setting_values.notifications": 2,
            # Language settings
            "intl.accept_languages": "en-US,en",
            # Force desktop mode (prevent mobile redirect)
            "profile.default_content_setting_values.desktop_notification": 1,
        }
        options.add_experimental_option("prefs", prefs)
        
        # CRITICAL: Disable blink features that expose automation
        options.add_argument("--disable-blink-features=AutomationControlled")
        
        # Force desktop mode (prevent mobile Facebook redirect)
        mobile_emulation = {
            "deviceMetrics": {"width": 1920, "height": 1080, "pixelRatio": 1.0},
            "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        options.add_experimental_option("mobileEmulation", mobile_emulation)
        
        # Realistic user agent (not obviously bot-like)
        user_agent = self._get_user_agent()
        options.add_argument(f"user-agent={user_agent}")
        
        # Additional stealth arguments
        options.add_argument("--disable-web-security")
        options.add_argument("--disable-features=IsolateOrigins,site-per-process")
        options.add_argument("--disable-site-isolation-trials")
        
        # Performance and stability options
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-notifications")
        options.add_argument("--disable-popup-blocking")
        options.add_argument("--disable-infobars")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-software-rasterizer")
        
        # Disable logging
        options.add_argument("--log-level=3")
        options.add_argument("--silent")
        
        logger.debug("Chrome options configured with enhanced stealth")
        return options
    
    def _create_edge_options(self) -> EdgeOptions:
        """Create Edge options with advanced anti-detection measures."""
        options = EdgeOptions()
        
        # Headless mode with stealth settings
        if self.headless:
            options.add_argument("--headless=new")
            options.add_argument("--window-size=1920,1080")
        else:
            # Start maximized in visible mode
            options.add_argument("--start-maximized")
        
        # User data directory for persistent profile (CRITICAL for avoiding CAPTCHA)
        if self.profile_path:
            options.add_argument(f"--user-data-dir={self.profile_path}")
            options.add_argument("--profile-directory=Default")
        
        # CRITICAL: Remove automation flags
        options.add_experimental_option("excludeSwitches", [
            "enable-automation",
            "enable-logging"
        ])
        options.add_experimental_option("useAutomationExtension", False)
        
        # Additional stealth preferences
        prefs = {
            "credentials_enable_service": False,
            "profile.password_manager_enabled": False,
            "profile.default_content_setting_values.notifications": 2,
            "intl.accept_languages": "en-US,en",
        }
        options.add_experimental_option("prefs", prefs)
        
        # CRITICAL: Disable blink features that expose automation
        options.add_argument("--disable-blink-features=AutomationControlled")
        
        # Realistic user agent
        user_agent = self._get_user_agent()
        options.add_argument(f"user-agent={user_agent}")
        
        # Additional stealth arguments
        options.add_argument("--disable-web-security")
        options.add_argument("--disable-features=IsolateOrigins,site-per-process")
        
        # Performance and stability options
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-notifications")
        options.add_argument("--disable-popup-blocking")
        options.add_argument("--disable-infobars")
        options.add_argument("--disable-extensions")
        
        # Disable logging
        options.add_argument("--log-level=3")
        
        logger.debug("Edge options configured with enhanced stealth")
        return options
    
    def _inject_stealth_scripts(self) -> None:
        """
        Inject JavaScript to override navigator.webdriver and other automation indicators.
        
        This makes the browser appear more like a real user's browser by:
        1. Setting navigator.webdriver to undefined (instead of true)
        2. Overriding other automation detection properties
        3. Adding realistic browser properties
        """
        try:
            # CRITICAL: Override navigator.webdriver via CDP (Chrome DevTools Protocol)
            self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
                "source": """
                    // Override navigator.webdriver
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined
                    });
                    
                    // Override plugins array to look like a real browser
                    Object.defineProperty(navigator, 'plugins', {
                        get: () => [1, 2, 3, 4, 5]
                    });
                    
                    // Override languages to look realistic
                    Object.defineProperty(navigator, 'languages', {
                        get: () => ['en-US', 'en']
                    });
                    
                    // Override chrome property
                    window.chrome = {
                        runtime: {}
                    };
                    
                    // Override permissions
                    const originalQuery = window.navigator.permissions.query;
                    window.navigator.permissions.query = (parameters) => (
                        parameters.name === 'notifications' ?
                            Promise.resolve({state: Notification.permission}) :
                            originalQuery(parameters)
                    );
                """
            })
            logger.debug("Stealth scripts injected successfully")
        except Exception as e:
            logger.warning(f"Failed to inject stealth scripts: {e}")
            # Non-critical, continue anyway
    
    def _verify_profile_loaded(self) -> None:
        """
        Verify that the browser profile is actually loaded with cookies/session.
        This helps diagnose if the profile isn't being used correctly.
        """
        try:
            # Navigate to a simple page first
            self.driver.get("about:blank")
            time.sleep(1)
            
            # Check if we can access localStorage (indicates profile is working)
            try:
                has_storage = self.driver.execute_script("return window.localStorage !== null")
                logger.debug(f"Profile storage accessible: {has_storage}")
            except Exception:
                pass
            
            logger.info("Profile verification complete")
            
        except Exception as e:
            logger.warning(f"Profile verification failed (non-critical): {e}")
    
    def start(self, max_retries: int = 3) -> webdriver.Remote:
        """
        Start the browser with retry logic.
        
        Args:
            max_retries: Maximum number of retry attempts
            
        Returns:
            Selenium WebDriver instance
            
        Raises:
            WebDriverException: If browser fails to start after retries
        """
        for attempt in range(1, max_retries + 1):
            try:
                logger.info(f"Starting browser (attempt {attempt}/{max_retries})...")
                
                if self.browser_type == 'chrome':
                    options = self._create_chrome_options()
                    service = ChromeService(ChromeDriverManager().install())
                    self.driver = webdriver.Chrome(service=service, options=options)
                    
                elif self.browser_type == 'edge':
                    options = self._create_edge_options()
                    service = EdgeService(EdgeChromiumDriverManager().install())
                    self.driver = webdriver.Edge(service=service, options=options)
                    
                else:
                    raise ValueError(f"Unsupported browser type: {self.browser_type}")
                
                # Set page load timeout
                self.driver.set_page_load_timeout(Settings.PAGE_LOAD_TIMEOUT)
                
                # CRITICAL: Inject stealth scripts to mask automation
                self._inject_stealth_scripts()
                
                # Verify profile is loaded (if using profile)
                if self.profile_path:
                    self._verify_profile_loaded()
                
                logger.info(f"Browser started successfully: {self.browser_type}")
                return self.driver
                
            except WebDriverException as e:
                logger.error(f"Failed to start browser (attempt {attempt}/{max_retries}): {e}")
                
                if self.driver:
                    try:
                        self.driver.quit()
                    except Exception:
                        pass
                    self.driver = None
                
                if attempt < max_retries:
                    wait_time = 2 ** attempt
                    logger.info(f"Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                else:
                    raise WebDriverException(
                        f"Failed to start browser after {max_retries} attempts: {e}"
                    )
    
    def stop(self) -> None:
        """Stop the browser and clean up resources."""
        if self.driver:
            try:
                logger.info("Stopping browser...")
                self.driver.quit()
                self.driver = None
                logger.info("Browser stopped successfully")
            except Exception as e:
                logger.error(f"Error stopping browser: {e}")
                self.driver = None
    
    def restart(self) -> webdriver.Remote:
        """
        Restart the browser.
        
        Returns:
            New WebDriver instance
        """
        logger.info("Restarting browser...")
        self.stop()
        time.sleep(2)
        return self.start()
    
    def get_driver(self) -> Optional[webdriver.Remote]:
        """
        Get the current WebDriver instance.
        
        Returns:
            WebDriver instance or None if not started
        """
        return self.driver
    
    def is_alive(self) -> bool:
        """
        Check if browser is alive and responsive.
        
        Returns:
            True if browser is alive, False otherwise
        """
        if not self.driver:
            return False
        
        try:
            # Try to get current URL as a health check
            _ = self.driver.current_url
            return True
        except Exception as e:
            logger.warning(f"Browser health check failed: {e}")
            return False
    
    def get_info(self) -> Dict[str, Any]:
        """
        Get information about the browser.
        
        Returns:
            Dictionary with browser information
        """
        info = {
            'browser_type': self.browser_type,
            'headless': self.headless,
            'profile_path': self.profile_path,
            'is_started': self.driver is not None,
            'is_alive': self.is_alive(),
            'user_agent': self._user_agent
        }
        
        if self.driver:
            try:
                info['current_url'] = self.driver.current_url
                info['title'] = self.driver.title
            except Exception:
                pass
        
        return info
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()
        return False
    
    def __repr__(self) -> str:
        """String representation."""
        status = "started" if self.driver else "stopped"
        return (
            f"BrowserManager(browser={self.browser_type}, "
            f"headless={self.headless}, status={status})"
        )
