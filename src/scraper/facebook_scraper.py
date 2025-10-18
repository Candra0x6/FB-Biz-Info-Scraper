"""
Facebook Scraper Module - Extract data from Facebook Business Pages.

Visits Facebook pages and extracts publicly available business information
without requiring login or authentication.
"""

import logging
import time
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    WebDriverException
)

from config.settings import Settings
from src.utils.delay_manager import DelayManager
from src.utils.validators import sanitize_filename

logger = logging.getLogger(__name__)


class FacebookScraper:
    """
    Scrapes data from Facebook Business Pages.
    
    Features:
    - Visit Facebook pages
    - Wait for dynamic content loading
    - Scroll to trigger lazy load
    - Extract page HTML
    - Detect blocking/errors
    - Optional HTML snapshot saving
    - Batch processing support
    - Success rate tracking
    """
    
    def __init__(
        self,
        driver,
        delay_manager: Optional[DelayManager] = None,
        save_snapshots: bool = None
    ):
        """
        Initialize Facebook scraper.
        
        Args:
            driver: Selenium WebDriver instance
            delay_manager: Optional DelayManager for rate limiting
            save_snapshots: Whether to save HTML snapshots
        """
        self.driver = driver
        self.delay_manager = delay_manager or DelayManager()
        self.save_snapshots = (
            save_snapshots if save_snapshots is not None 
            else Settings.SAVE_HTML_SNAPSHOTS
        )
        
        # Statistics
        self.pages_visited = 0
        self.pages_successful = 0
        self.pages_failed = 0
        self.pages_blocked = 0
        
        logger.info(
            f"FacebookScraper initialized (save_snapshots={self.save_snapshots})"
        )
    
    def _wait_for_page_load(self, timeout: int = None) -> bool:
        """
        Wait for Facebook page to load.
        
        Args:
            timeout: Wait timeout in seconds
            
        Returns:
            True if page loaded, False otherwise
        """
        timeout = timeout or Settings.PAGE_LOAD_TIMEOUT
        
        try:
            # Wait for body element
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Wait for common Facebook page elements
            try:
                WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located(
                        (By.CSS_SELECTOR, "h1, [role='main'], #content")
                    )
                )
            except TimeoutException:
                pass
            
            logger.debug("Page loaded successfully")
            return True
            
        except TimeoutException:
            logger.warning(f"Page load timeout after {timeout}s")
            return False
        except Exception as e:
            logger.error(f"Error waiting for page load: {e}")
            return False
    
    def _scroll_page(self, scroll_count: int = 3) -> None:
        """
        Scroll page to trigger lazy-loaded content.
        
        Args:
            scroll_count: Number of scroll attempts
        """
        try:
            initial_height = self.driver.execute_script(
                "return document.body.scrollHeight"
            )
            
            for i in range(scroll_count):
                # Scroll down
                self.driver.execute_script(
                    "window.scrollTo(0, document.body.scrollHeight);"
                )
                logger.debug(f"Scroll {i+1}/{scroll_count}")
                
                # Wait for content to load
                self.delay_manager.scroll_delay()
                
                # Check if new content loaded
                new_height = self.driver.execute_script(
                    "return document.body.scrollHeight"
                )
                
                if new_height == initial_height:
                    logger.debug("No new content loaded, stopping scroll")
                    break
                
                initial_height = new_height
            
            # Scroll back to top
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(0.5)
            
        except Exception as e:
            logger.warning(f"Error during page scroll: {e}")
    
    def _detect_blocked(self) -> bool:
        """
        Detect if access is blocked or page is unavailable.
        
        Returns:
            True if blocked, False otherwise
        """
        try:
            page_source = self.driver.page_source.lower()
            current_url = self.driver.current_url.lower()
            
            # Check for error indicators
            block_indicators = [
                "this page isn't available",
                "content isn't available",
                "page not found",
                "this content isn't available",
                "link you followed may be broken",
                "sorry, this page isn't available",
                "checkpoint",
                "security check",
                "captcha"
            ]
            
            for indicator in block_indicators:
                if indicator in page_source:
                    logger.warning(f"Blocked indicator found: '{indicator}'")
                    return True
            
            # Check URL for redirects to error pages
            if any(x in current_url for x in ['error', 'checkpoint', 'captcha']):
                logger.warning(f"Blocked URL pattern: {current_url}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error detecting block: {e}")
            return False
    
    def _save_snapshot(self, url: str, html: str, status: str) -> Optional[str]:
        """
        Save HTML snapshot to file.
        
        Args:
            url: Page URL
            html: Page HTML content
            status: Scrape status (success/error/blocked)
            
        Returns:
            Path to saved snapshot or None
        """
        try:
            # Create snapshot filename from URL
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            # Extract page name from URL
            page_name = url.split('/')[-1].split('?')[0] or 'page'
            page_name = sanitize_filename(page_name)
            
            filename = f"{timestamp}_{page_name}_{status}.html"
            filepath = Settings.SNAPSHOT_DIR / filename
            
            # Ensure directory exists
            Settings.SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
            
            # Write HTML
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html)
            
            logger.info(f"Snapshot saved: {filepath}")
            return str(filepath)
            
        except Exception as e:
            logger.error(f"Error saving snapshot: {e}")
            return None
    
    def visit_page(
        self,
        url: str,
        max_retries: int = None
    ) -> Dict[str, Any]:
        """
        Visit a Facebook page and get its HTML.
        
        Args:
            url: Facebook page URL
            max_retries: Maximum retry attempts
            
        Returns:
            Dictionary with page data:
            {
                'url': str,
                'html': str,
                'success': bool,
                'error': str or None,
                'blocked': bool,
                'snapshot_path': str or None,
                'timestamp': str
            }
        """
        max_retries = max_retries or Settings.MAX_RETRIES
        
        result = {
            'url': url,
            'html': '',
            'success': False,
            'error': None,
            'blocked': False,
            'snapshot_path': None,
            'timestamp': datetime.now().isoformat()
        }
        
        self.pages_visited += 1
        logger.info(f"Visiting page ({self.pages_visited}): {url}")
        
        for attempt in range(1, max_retries + 1):
            try:
                # Navigate to page
                logger.debug(f"Attempt {attempt}/{max_retries}: Loading {url}")
                self.driver.get(url)
                
                # Wait for page to load
                if not self._wait_for_page_load():
                    raise TimeoutException("Page load timeout")
                
                # Check if blocked
                if self._detect_blocked():
                    result['blocked'] = True
                    result['error'] = "Page blocked or unavailable"
                    self.pages_blocked += 1
                    logger.warning(f"Page blocked: {url}")
                    break
                
                # Scroll to load dynamic content
                self._scroll_page()
                
                # Get page HTML
                result['html'] = self.driver.page_source
                result['success'] = True
                self.pages_successful += 1
                
                logger.info(f"Successfully scraped: {url}")
                
                # Save snapshot if enabled
                if self.save_snapshots and result['html']:
                    status = 'success' if result['success'] else 'error'
                    result['snapshot_path'] = self._save_snapshot(
                        url, result['html'], status
                    )
                
                break  # Success, exit retry loop
                
            except TimeoutException as e:
                logger.warning(f"Timeout on attempt {attempt}: {e}")
                result['error'] = f"Timeout: {str(e)}"
                
                if attempt < max_retries:
                    self.delay_manager.exponential_backoff(
                        attempt,
                        reason=f"Retry after timeout"
                    )
                else:
                    self.pages_failed += 1
                    
            except WebDriverException as e:
                logger.error(f"WebDriver error on attempt {attempt}: {e}")
                result['error'] = f"WebDriver error: {str(e)}"
                
                if attempt < max_retries:
                    self.delay_manager.exponential_backoff(
                        attempt,
                        reason=f"Retry after WebDriver error"
                    )
                else:
                    self.pages_failed += 1
                    
            except Exception as e:
                logger.error(f"Unexpected error on attempt {attempt}: {e}")
                result['error'] = f"Unexpected error: {str(e)}"
                
                if attempt < max_retries:
                    self.delay_manager.exponential_backoff(
                        attempt,
                        reason=f"Retry after error"
                    )
                else:
                    self.pages_failed += 1
        
        # Save error snapshot if enabled and failed
        if self.save_snapshots and not result['success'] and result['html']:
            status = 'blocked' if result['blocked'] else 'error'
            result['snapshot_path'] = self._save_snapshot(
                url, result['html'], status
            )
        
        return result
    
    def scrape_pages(
        self,
        urls: List[str],
        max_retries: int = None
    ) -> List[Dict[str, Any]]:
        """
        Scrape multiple Facebook pages.
        
        Args:
            urls: List of Facebook page URLs
            max_retries: Maximum retry attempts per page
            
        Returns:
            List of result dictionaries
        """
        results = []
        total = len(urls)
        
        logger.info(f"Starting batch scrape: {total} pages")
        
        for i, url in enumerate(urls, 1):
            try:
                logger.info(f"Progress: {i}/{total} ({(i/total)*100:.1f}%)")
                
                # Visit page
                result = self.visit_page(url, max_retries=max_retries)
                results.append(result)
                
                # Smart delay between pages
                if i < total:
                    self.delay_manager.smart_delay(reason="Between pages")
                    
            except Exception as e:
                logger.error(f"Error scraping {url}: {e}")
                results.append({
                    'url': url,
                    'html': '',
                    'success': False,
                    'error': str(e),
                    'blocked': False,
                    'snapshot_path': None,
                    'timestamp': datetime.now().isoformat()
                })
        
        # Print summary
        self.print_summary()
        
        return results
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get scraper statistics.
        
        Returns:
            Dictionary with statistics
        """
        success_rate = (
            (self.pages_successful / self.pages_visited * 100)
            if self.pages_visited > 0
            else 0
        )
        
        return {
            'pages_visited': self.pages_visited,
            'pages_successful': self.pages_successful,
            'pages_failed': self.pages_failed,
            'pages_blocked': self.pages_blocked,
            'success_rate': round(success_rate, 2),
            'delay_stats': self.delay_manager.get_stats()
        }
    
    def print_summary(self) -> None:
        """Print scraping summary."""
        stats = self.get_stats()
        
        print("\n" + "=" * 60)
        print("Facebook Scraper Summary")
        print("=" * 60)
        print(f"Pages visited: {stats['pages_visited']}")
        print(f"Successful: {stats['pages_successful']}")
        print(f"Failed: {stats['pages_failed']}")
        print(f"Blocked: {stats['pages_blocked']}")
        print(f"Success rate: {stats['success_rate']}%")
        print("=" * 60 + "\n")
    
    def reset_stats(self) -> None:
        """Reset statistics counters."""
        self.pages_visited = 0
        self.pages_successful = 0
        self.pages_failed = 0
        self.pages_blocked = 0
        logger.info("Statistics reset")
    
    def search_facebook(self, query: str, max_results: int = 50) -> List[Dict[str, str]]:
        """
        Search Facebook directly, click each result, and scrape About tab.
        
        Args:
            query: Search query string
            max_results: Maximum number of pages to scrape
            
        Returns:
            List of dictionaries with business_name, phone, categories, url
        """
        logger.info(f"Searching Facebook for: '{query}'")
        page_urls = []
        
        try:
            # Go to Facebook homepage
            logger.info("Navigating to Facebook...")
            self.driver.get("https://web.facebook.com/")
            self.delay_manager.medium_delay(reason="Facebook homepage load")
            
            # Force web.facebook.com if redirected to m.facebook.com
            current_url = self.driver.current_url
            if 'm.facebook.com' in current_url or 'www.facebook.com' in current_url:
                logger.info(f"Detected redirect to {current_url}, forcing web.facebook.com...")
                
                # Delete all cookies to clear mobile preference
                try:
                    self.driver.delete_all_cookies()
                    logger.info("Cleared cookies to remove mobile preference")
                except Exception as e:
                    logger.debug(f"Could not clear cookies: {e}")
                
                # Navigate again to web.facebook.com
                self.driver.get("https://web.facebook.com/")
                self.delay_manager.medium_delay(reason="Forced web.facebook.com load")
            
            # Check if we're logged in by looking for common logged-in elements
            try:
                # Try to find news feed or profile icon (indicates logged in)
                WebDriverWait(self.driver, 5).until(
                    lambda d: d.find_elements(By.CSS_SELECTOR, "[aria-label='Home']") or 
                              d.find_elements(By.CSS_SELECTOR, "[aria-label='Your profile']") or
                              d.find_elements(By.CSS_SELECTOR, "a[href*='/me']")
                )
                logger.info("Detected logged-in state")
            except TimeoutException:
                logger.warning("May not be logged in to Facebook - search may fail")
            
            # Find and fill search box - try multiple approaches
            logger.info("Finding search box...")
            search_box = None
            
            # Approach 1: Direct CSS selectors
            search_selectors = [
                "input[type='search']",
                "input[aria-label*='Search']",
                "input[placeholder*='Search']",
                "input[name='q']",
                "input[role='combobox']"
            ]
            
            for selector in search_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    # Find visible input
                    for element in elements:
                        if element.is_displayed() and element.is_enabled():
                            search_box = element
                            logger.info(f"Found search box with selector: {selector}")
                            break
                    if search_box:
                        break
                except Exception as e:
                    logger.debug(f"Selector {selector} failed: {e}")
            
            # Approach 2: XPath for search icon/button
            if not search_box:
                try:
                    search_inputs = self.driver.find_elements(By.XPATH, "//input[@type='search' or contains(@placeholder, 'Search')]")
                    for inp in search_inputs:
                        if inp.is_displayed():
                            search_box = inp
                            logger.info("Found search box via XPath")
                            break
                except Exception as e:
                    logger.debug(f"XPath search failed: {e}")
            
            if not search_box:
                logger.error("Could not find Facebook search box")
                logger.info("This might be because:")
                logger.info("  1. Facebook requires login to search")
                logger.info("  2. Facebook's UI has changed")
                logger.info("  3. CAPTCHA or security check is blocking")
                return []
            
            # Type query and submit
            logger.info(f"Typing query: {query}")
            search_box.clear()
            search_box.send_keys(query)
            search_box.send_keys(u'\ue007')  # Enter key
            
            self.delay_manager.medium_delay(reason="Search results load")
            
            # Click on "Pages" tab
            logger.info("Looking for 'Pages' tab...")
            pages_tab_selectors = [
                "a[href*='/search/pages']",
                "a[role='tab']:has-text('Pages')",
                "//a[contains(@href, '/search/pages')]",
                "//span[text()='Pages']/ancestor::a",
                "//div[@role='tab']//span[text()='Pages']"
            ]
            
            pages_tab_clicked = False
            for selector in pages_tab_selectors:
                try:
                    if selector.startswith("//"):
                        tab = WebDriverWait(self.driver, 5).until(
                            EC.element_to_be_clickable((By.XPATH, selector))
                        )
                    else:
                        tab = WebDriverWait(self.driver, 5).until(
                            EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                        )
                    logger.info(f"Found Pages tab, clicking...")
                    tab.click()
                    pages_tab_clicked = True
                    break
                except (TimeoutException, NoSuchElementException):
                    continue
            
            if not pages_tab_clicked:
                logger.warning("Could not find 'Pages' tab, continuing with current results")
            else:
                self.delay_manager.medium_delay(reason="Pages tab load")
            
            # Now click each search result one by one and scrape
            logger.info(f"Will click and scrape up to {max_results} search results...")
            
            # Scroll to load more results first
            for i in range(5):
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                self.delay_manager.scroll_delay()
            
            # Track scraped pages
            scraped_count = 0
            attempted_urls = set()  # Track which URLs we've already tried
            
            while scraped_count < max_results:
                logger.info(f"Looking for search results (scraped {scraped_count}/{max_results})...")
                
                # Strategy: Find search result containers specifically
                # Facebook search results are usually in specific container divs
                # Try multiple approaches to find actual result links
                
                clickable_results = []
                
                # Approach 1: Find divs that look like search result cards
                try:
                    # Look for role="article" which Facebook uses for result cards
                    result_containers = self.driver.find_elements(By.CSS_SELECTOR, 
                        "[role='article'], [role='listitem'], div[class*='search'], div[class*='result']")
                    
                    logger.info(f"Found {len(result_containers)} potential result containers")
                    
                    for container in result_containers:
                        try:
                            # Find the main link within this result card
                            links = container.find_elements(By.TAG_NAME, "a")
                            
                            for link in links:
                                href = link.get_attribute('href')
                                if not href or 'facebook.com' not in href:
                                    continue
                                
                                # Skip navigation and non-page links
                                skip_patterns = [
                                    '/search/', '/photo', '/video', '/posts/', '/events/',
                                    '/groups/', '/marketplace/', '/watch/', '/login',
                                    '/notifications/', '/messages/', 'l.facebook.com',
                                    '/profile.php', '/pages/category/', '/hashtag/',
                                    '/people/', '/saved', '/onthisday', '/policies',
                                    '/help/', '/settings/', '/privacy/', '/terms/',
                                    'facebook.com/?', 'facebook.com/#'
                                ]
                                
                                if any(pattern in href.lower() for pattern in skip_patterns):
                                    continue
                                
                                # Must have actual page path
                                clean_url = href.split('?')[0].split('#')[0].rstrip('/')
                                
                                # Skip if it's just the homepage
                                if clean_url in ['https://www.facebook.com', 'https://web.facebook.com',
                                               'http://www.facebook.com', 'http://web.facebook.com']:
                                    continue
                                
                                # Skip if we already tried this URL
                                if clean_url in attempted_urls:
                                    continue
                                
                                # Check if this link has visible text (likely a page name)
                                link_text = link.text.strip()
                                if link_text and len(link_text) > 2 and link.is_displayed():
                                    clickable_results.append({
                                        'element': link,
                                        'url': clean_url,
                                        'text': link_text
                                    })
                                    logger.debug(f"Found result: {link_text[:50]} -> {clean_url}")
                                    break  # Only take first good link from each container
                        except:
                            continue
                
                except Exception as e:
                    logger.warning(f"Container search failed: {e}")
                
                # Approach 2: If no results from containers, try finding standalone links with specific patterns
                if not clickable_results:
                    logger.info("Trying alternative link detection...")
                    all_links = self.driver.find_elements(By.TAG_NAME, "a")
                    
                    for link in all_links:
                        try:
                            href = link.get_attribute('href')
                            if not href:
                                continue
                            
                            # Look for patterns that indicate a page: facebook.com/PageName
                            # Must have path segments and visible text
                            if 'facebook.com/' in href:
                                clean_url = href.split('?')[0].split('#')[0].rstrip('/')
                                parts = clean_url.split('facebook.com/')
                                
                                if len(parts) > 1 and parts[1]:  # Has something after facebook.com/
                                    path = parts[1]
                                    
                                    # Skip known non-page paths
                                    if any(skip in path for skip in ['search', 'photo', 'video', 'posts',
                                                                      'events', 'groups', 'marketplace',
                                                                      'watch', 'notifications', 'messages',
                                                                      'saved', 'policies', 'help', 'settings']):
                                        continue
                                    
                                    # Check for visible text
                                    link_text = link.text.strip()
                                    if link_text and len(link_text) > 2 and clean_url not in attempted_urls:
                                        if link.is_displayed():
                                            clickable_results.append({
                                                'element': link,
                                                'url': clean_url,
                                                'text': link_text
                                            })
                        except:
                            continue
                
                logger.info(f"Found {len(clickable_results)} clickable search results")
                
                if not clickable_results:
                    logger.warning("No more clickable results found")
                    break
                
                # Try to click results
                for result in clickable_results[:10]:  # Try first 10
                    try:
                        # Check if we've reached the limit
                        if scraped_count >= max_results:
                            logger.info(f"Reached max_results limit: {max_results}")
                            break
                        
                        result_elem = result['element']
                        page_url = result['url']
                        page_name = result['text']
                        
                        # Skip if already attempted
                        if page_url in attempted_urls:
                            continue
                        
                        attempted_urls.add(page_url)
                        
                        # Normalize URL to use web.facebook.com instead of www.facebook.com
                        page_url = page_url.replace('://www.facebook.com', '://web.facebook.com')
                        page_url = page_url.replace('://m.facebook.com', '://web.facebook.com')
                        
                        logger.info(f"Clicking search result {scraped_count + 1}: {page_name}")
                        logger.info(f"URL: {page_url}")
                        
                        # Instead of clicking, navigate directly to /about page
                        # This is more reliable than clicking About tab
                        about_url = page_url.rstrip('/') + '/about'
                        logger.info(f"Navigating directly to About page: {about_url}")
                        
                        self.driver.get(about_url)
                        self.delay_manager.medium_delay(reason="About page load")
                        
                        # Scrape the About page
                        page_data = self._scrape_page_about()
                        
                        if page_data:
                            page_data['url'] = page_url
                            page_urls.append(page_data)
                            scraped_count += 1
                            logger.info(f"Successfully scraped page {scraped_count}/{max_results}")
                        else:
                            logger.warning(f"No data extracted from {page_name}")
                        
                        # Go back to search results
                        logger.info("Going back to search results...")
                        self.driver.back()
                        self.delay_manager.medium_delay(reason="Search results reload")
                    
                    except Exception as e:
                        logger.warning(f"Failed to scrape result: {e}")
                        # Try to go back if we're not on search page
                        try:
                            current_url = self.driver.current_url
                            if '/search/' not in current_url:
                                logger.info("Not on search page, going back...")
                                self.driver.back()
                                time.sleep(2)
                        except:
                            pass
                        continue
                
                # Check if we've scraped enough
                if scraped_count >= max_results:
                    logger.info(f"Completed scraping {scraped_count} pages")
                    break
                
                # If no new results were scraped in this iteration, scroll and try again
                if scraped_count == len(page_urls):
                    logger.info("No new results in this batch, scrolling for more...")
                    self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                    self.delay_manager.scroll_delay()
                else:
                    # Give a small delay before looking for more results
                    time.sleep(2)
            
            logger.info(f"Scraped {len(page_urls)} pages from Facebook search")
            
        except Exception as e:
            logger.error(f"Facebook search failed: {e}")
        
        return page_urls[:max_results]
    
    def _scrape_page_about(self) -> Dict[str, str]:
        """
        Scrape a Facebook page's About section.
        
        Returns:
            Dictionary with business_name, phone (WhatsApp), categories, website, and email
        """
        page_data = {
            'business_name': '',
            'phone': '',
            'categories': '',
            'website': '',
            'email': ''
        }
        
        try:
            # Get page name from title or header
            try:
                # Try multiple selectors for page name
                name_selectors = [
                    "h1",
                    "[role='heading']",
                    "span[dir='auto']"
                ]
                
                for selector in name_selectors:
                    try:
                        elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        for elem in elements[:3]:  # Check first 3 matches
                            text = elem.text.strip()
                            if text and len(text) > 2 and len(text) < 100:
                                page_data['business_name'] = text
                                logger.info(f"Found business name: {text}")
                                break
                        if page_data['business_name']:
                            break
                    except:
                        continue
            except Exception as e:
                logger.debug(f"Could not extract page name: {e}")
            
            # Note: We're already on the /about page from navigation
            logger.info("On About page, extracting data...")
            
            # Scroll down to load all About content
            for i in range(3):
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(0.5)
            
            # Get page source for text extraction
            page_source = self.driver.page_source.lower()
            
            # Extract WhatsApp number
            logger.info("Looking for WhatsApp number...")
            whatsapp_patterns = [
                r'whatsapp[:\s]+(\+?\d[\d\s\-\(\)]{8,})',
                r'wa[:\s]+(\+?\d[\d\s\-\(\)]{8,})',
                r'(\+?\d{1,3}[\s\-]?\(?\d{2,3}\)?[\s\-]?\d{3,4}[\s\-]?\d{4})',
            ]
            
            # Try to find WhatsApp in page text
            import re
            all_text = self.driver.find_element(By.TAG_NAME, "body").text
            
            for pattern in whatsapp_patterns:
                matches = re.findall(pattern, all_text, re.IGNORECASE)
                if matches:
                    # Clean the phone number
                    phone = matches[0].strip()
                    # Remove extra spaces and format
                    phone = re.sub(r'\s+', ' ', phone)
                    page_data['phone'] = phone
                    logger.info(f"Found phone/WhatsApp: {phone}")
                    break
            
            # If no WhatsApp, look for any phone number
            if not page_data['phone']:
                phone_elements = self.driver.find_elements(By.XPATH, 
                    "//*[contains(text(), 'Phone') or contains(text(), 'phone') or contains(text(), 'Tel')]")
                
                for elem in phone_elements:
                    try:
                        # Get parent or next sibling text
                        parent_text = elem.find_element(By.XPATH, "./..").text
                        phone_match = re.search(r'(\+?\d[\d\s\-\(\)]{8,})', parent_text)
                        if phone_match:
                            page_data['phone'] = phone_match.group(1).strip()
                            logger.info(f"Found phone: {page_data['phone']}")
                            break
                    except:
                        continue
            
            # Extract Categories
            logger.info("Looking for categories...")
            category_keywords = ['category', 'categories', 'type', 'business type']
            
            for keyword in category_keywords:
                try:
                    # Find elements containing category keyword
                    category_elements = self.driver.find_elements(By.XPATH,
                        f"//*[contains(translate(text(), 'CATEGORY', 'category'), '{keyword}')]")
                    
                    for elem in category_elements:
                        try:
                            # Get surrounding text
                            parent = elem.find_element(By.XPATH, "./..")
                            text = parent.text.strip()
                            
                            # Extract the category value (text after the keyword)
                            if keyword in text.lower():
                                # Split and get the part after keyword
                                parts = text.lower().split(keyword)
                                if len(parts) > 1:
                                    category_text = parts[1].strip()
                                    # Clean up (remove newlines, extra spaces)
                                    category_text = ' '.join(category_text.split()[:10])  # Max 10 words
                                    if category_text and len(category_text) > 2:
                                        page_data['categories'] = category_text
                                        logger.info(f"Found categories: {category_text}")
                                        break
                        except:
                            continue
                    
                    if page_data['categories']:
                        break
                        
                except Exception as e:
                    logger.debug(f"Category search with '{keyword}' failed: {e}")
            
            # Alternative: Look for category in page structure
            if not page_data['categories']:
                try:
                    # Facebook often shows category near the page name
                    category_candidates = self.driver.find_elements(By.CSS_SELECTOR, 
                        "span[dir='auto']")
                    
                    for candidate in category_candidates[:10]:
                        text = candidate.text.strip()
                        # Check if it looks like a category (short, descriptive)
                        if text and 3 < len(text) < 50 and text != page_data['business_name']:
                            # Common category patterns
                            if any(word in text.lower() for word in 
                                  ['restaurant', 'salon', 'shop', 'store', 'service', 
                                   'company', 'business', 'cafe', 'bar', 'hotel']):
                                page_data['categories'] = text
                                logger.info(f"Found category from structure: {text}")
                                break
                except:
                    pass
            
            # Extract Website
            logger.info("Looking for website...")
            try:
                # Look for links that are likely to be websites (not Facebook links)
                all_links = self.driver.find_elements(By.TAG_NAME, "a")
                
                for link in all_links:
                    try:
                        href = link.get_attribute("href")
                        if href and not any(domain in href.lower() for domain in 
                                          ['facebook.com', 'fb.com', 'messenger.com', 'instagram.com']):
                            # Check if it looks like a business website
                            if href.startswith('http') and '.' in href:
                                # Clean the URL
                                website = href.split('?')[0]  # Remove query parameters
                                page_data['website'] = website
                                logger.info(f"Found website: {website}")
                                break
                    except:
                        continue
                
                # Alternative: Look for text containing website keywords
                if not page_data['website']:
                    website_pattern = r'https?://(?:www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b(?:[-a-zA-Z0-9()@:%_\+.~#?&/=]*)'
                    website_matches = re.findall(website_pattern, all_text, re.IGNORECASE)
                    
                    for match in website_matches:
                        if not any(domain in match.lower() for domain in 
                                  ['facebook.com', 'fb.com', 'messenger.com', 'instagram.com']):
                            page_data['website'] = match
                            logger.info(f"Found website from text: {match}")
                            break
                            
            except Exception as e:
                logger.debug(f"Website extraction failed: {e}")
            
            # Extract Email
            logger.info("Looking for email...")
            try:
                # Pattern for email addresses
                email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
                email_matches = re.findall(email_pattern, all_text)
                
                if email_matches:
                    # Filter out common non-business emails
                    for email in email_matches:
                        email_lower = email.lower()
                        # Skip common placeholder/generic emails
                        if not any(skip in email_lower for skip in 
                                  ['example.com', 'test.com', 'noreply', 'no-reply']):
                            page_data['email'] = email
                            logger.info(f"Found email: {email}")
                            break
                
                # Alternative: Look for email in mailto links
                if not page_data['email']:
                    mailto_links = self.driver.find_elements(By.CSS_SELECTOR, "a[href^='mailto:']")
                    for link in mailto_links:
                        try:
                            href = link.get_attribute("href")
                            if href and href.startswith('mailto:'):
                                email = href.replace('mailto:', '').split('?')[0]
                                page_data['email'] = email
                                logger.info(f"Found email from mailto: {email}")
                                break
                        except:
                            continue
                            
            except Exception as e:
                logger.debug(f"Email extraction failed: {e}")
            
            logger.info(f"Scraped data: {page_data}")
            
        except Exception as e:
            logger.error(f"Error scraping page about: {e}")
        
        return page_data
    
    def __repr__(self) -> str:
        """String representation."""
        return (
            f"FacebookScraper(visited={self.pages_visited}, "
            f"successful={self.pages_successful}, "
            f"success_rate={self.get_stats()['success_rate']}%)"
        )
