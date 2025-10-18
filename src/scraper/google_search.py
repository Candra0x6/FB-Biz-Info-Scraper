"""
Google Search Module - Automated Facebook page discovery via Google.

Performs Google searches to discover Facebook Business Pages and extracts
their URLs for subsequent scraping.
"""

import logging
import time
import re
from typing import List, Optional, Dict, Any
from urllib.parse import urlencode, quote_plus
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    WebDriverException
)

from config.settings import Settings
from src.utils.validators import (
    is_facebook_page_url,
    normalize_facebook_url,
    deduplicate_urls
)
from src.utils.delay_manager import DelayManager

logger = logging.getLogger(__name__)


class GoogleSearcher:
    """
    Automates Google searches to discover Facebook Business Pages.
    
    Features:
    - Execute Google searches with custom queries
    - Extract result links
    - Filter for Facebook Business Pages
    - Handle pagination via scrolling
    - CAPTCHA detection
    - Result deduplication
    """
    
    def __init__(self, driver, delay_manager: Optional[DelayManager] = None):
        """
        Initialize Google searcher.
        
        Args:
            driver: Selenium WebDriver instance
            delay_manager: Optional DelayManager for rate limiting
        """
        self.driver = driver
        self.delay_manager = delay_manager or DelayManager()
        self.search_results_cache = {}
        
        logger.info("GoogleSearcher initialized")
    
    def _build_search_url(self, query: str, start: int = 0) -> str:
        """
        Build Google search URL.
        
        Args:
            query: Search query
            start: Result offset for pagination
            
        Returns:
            Complete Google search URL
        """
        params = {
            'q': query,
            'num': Settings.GOOGLE_RESULTS_PER_PAGE,
            'start': start
        }
        
        url = f"{Settings.GOOGLE_SEARCH_URL}?{urlencode(params)}"
        logger.debug(f"Built search URL: {url}")
        return url
    
    def _detect_captcha(self) -> bool:
        """
        Detect if Google is showing a CAPTCHA.
        
        Returns:
            True if CAPTCHA detected, False otherwise
        """
        try:
            # Check for common CAPTCHA indicators
            captcha_indicators = [
                "//iframe[contains(@src, 'recaptcha')]",
                "//*[contains(text(), 'unusual traffic')]",
                "//*[contains(text(), 'not a robot')]",
                "//form[@id='captcha-form']"
            ]
            
            for indicator in captcha_indicators:
                try:
                    self.driver.find_element(By.XPATH, indicator)
                    logger.warning("CAPTCHA detected!")
                    return True
                except NoSuchElementException:
                    continue
            
            return False
            
        except Exception as e:
            logger.error(f"Error detecting CAPTCHA: {e}")
            return False
    
    def _wait_for_captcha_solve(self, max_wait_seconds: int = 30) -> bool:
        """
        Wait for user to manually solve CAPTCHA.
        
        Args:
            max_wait_seconds: Maximum seconds to wait for CAPTCHA solving
            
        Returns:
            True if CAPTCHA was solved, False if timeout
        """
        print("\n" + "="*70)
        print("[!] CAPTCHA DETECTED!")
        print("="*70)
        print("Please solve the CAPTCHA manually in the browser window.")
        print(f"Waiting up to {max_wait_seconds} seconds for you to complete it...")
        print("="*70 + "\n")
        
        start_time = time.time()
        check_interval = 2  # Check every 2 seconds
        
        while (time.time() - start_time) < max_wait_seconds:
            # Check if CAPTCHA is still present
            if not self._detect_captcha():
                elapsed = int(time.time() - start_time)
                print(f"[OK] CAPTCHA solved! (took {elapsed} seconds)")
                print("Continuing with search...\n")
                logger.info(f"CAPTCHA solved after {elapsed} seconds")
                return True
            
            # Show countdown
            remaining = int(max_wait_seconds - (time.time() - start_time))
            print(f"\r  Waiting... {remaining} seconds remaining", end='', flush=True)
            
            time.sleep(check_interval)
        
        # Timeout
        print("\n\n[X] Timeout waiting for CAPTCHA solve.")
        print("    Please try again or increase the wait time.\n")
        logger.warning(f"CAPTCHA solve timeout after {max_wait_seconds} seconds")
        return False
    
    def _extract_result_links(self) -> List[str]:
        """
        Extract links from Google search results.
        
        Returns:
            List of URLs from search results
        """
        links = []
        
        try:
            # Common Google result selectors
            selectors = [
                "div#search div.g a[href]",
                "div#rso div.g a[href]",
                "div.yuRUbf a[href]",
                "a[jsname='UWckNb']",
                "h3 a[href]"
            ]
            
            for selector in selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    
                    for element in elements:
                        try:
                            href = element.get_attribute('href')
                            if href and href.startswith('http'):
                                # Avoid Google redirect links
                                if '/url?q=' not in href and 'google.com' not in href:
                                    links.append(href)
                        except Exception as e:
                            logger.debug(f"Error extracting href: {e}")
                            continue
                    
                    if links:
                        logger.debug(f"Extracted {len(links)} links with selector: {selector}")
                        break
                        
                except NoSuchElementException:
                    continue
            
            # Fallback: Try to extract from page source using regex
            if not links:
                logger.debug("Using regex fallback for link extraction")
                page_source = self.driver.page_source
                # Match facebook.com URLs in the page
                fb_pattern = r'https?://(?:www\.)?facebook\.com/[^\s"\'>]+'
                matches = re.findall(fb_pattern, page_source)
                links.extend(matches)
            
            logger.info(f"Extracted {len(links)} total links from page")
            return links
            
        except Exception as e:
            logger.error(f"Error extracting result links: {e}")
            return []
    
    def _scroll_page(self, scroll_attempts: int = 3) -> None:
        """
        Scroll page to load more results.
        
        Args:
            scroll_attempts: Number of scroll attempts
        """
        try:
            for i in range(scroll_attempts):
                # Scroll to bottom
                self.driver.execute_script(
                    "window.scrollTo(0, document.body.scrollHeight);"
                )
                
                logger.debug(f"Scroll attempt {i+1}/{scroll_attempts}")
                self.delay_manager.scroll_delay()
                
                # Check if "More results" button exists and click it
                try:
                    more_button = self.driver.find_element(
                        By.XPATH,
                        "//*[contains(text(), 'More results')] | "
                        "//a[contains(@aria-label, 'More results')]"
                    )
                    more_button.click()
                    logger.debug("Clicked 'More results' button")
                    self.delay_manager.short_delay()
                except NoSuchElementException:
                    pass
                    
        except Exception as e:
            logger.warning(f"Error during page scroll: {e}")
    
    def _filter_facebook_urls(self, urls: List[str]) -> List[str]:
        """
        Filter URLs to keep only Facebook Business Pages.
        
        Args:
            urls: List of URLs to filter
            
        Returns:
            Filtered list of Facebook page URLs
        """
        facebook_urls = []
        
        for url in urls:
            if is_facebook_page_url(url):
                # Normalize to canonical form
                normalized = normalize_facebook_url(url)
                facebook_urls.append(normalized)
                logger.debug(f"Accepted: {normalized}")
            else:
                logger.debug(f"Rejected: {url}")
        
        # Deduplicate
        unique_urls = deduplicate_urls(facebook_urls)
        
        logger.info(
            f"Filtered {len(urls)} URLs -> {len(facebook_urls)} Facebook pages -> "
            f"{len(unique_urls)} unique"
        )
        
        return unique_urls
    
    def search(
        self,
        query: str,
        max_results: int = None,
        scroll: bool = True,
        captcha_wait_time: int = 30,
        max_retries: int = 2
    ) -> List[str]:
        """
        Perform Google search and extract Facebook page URLs.
        
        Args:
            query: Search query string
            max_results: Maximum number of results to return
            scroll: Whether to scroll for more results
            captcha_wait_time: Seconds to wait for manual CAPTCHA solving
            max_retries: Maximum retry attempts if CAPTCHA solving fails
            
        Returns:
            List of Facebook page URLs
            
        Raises:
            Exception: If search fails after all retries
        """
        max_results = max_results or Settings.MAX_RESULTS_PER_QUERY
        
        logger.info(f"Searching Google: '{query}' (max_results={max_results})")
        
        # Check cache
        cache_key = f"{query}_{max_results}"
        if cache_key in self.search_results_cache:
            logger.info("Returning cached results")
            return self.search_results_cache[cache_key]
        
        all_urls = []
        retry_count = 0
        
        while retry_count <= max_retries:
            try:
                # Build and navigate to search URL
                search_url = self._build_search_url(query)
                logger.debug(f"Navigating to: {search_url}")
                
                self.driver.get(search_url)
                self.delay_manager.medium_delay(reason="After search page load")
                
                # Check for CAPTCHA
                if self._detect_captcha():
                    logger.warning("CAPTCHA detected on search page")
                    
                    # Wait for user to solve CAPTCHA
                    if self._wait_for_captcha_solve(max_wait_seconds=captcha_wait_time):
                        # CAPTCHA solved, give page time to reload
                        logger.info("Waiting for page to reload after CAPTCHA solve...")
                        time.sleep(2)
                    else:
                        # CAPTCHA not solved in time
                        retry_count += 1
                        if retry_count <= max_retries:
                            print(f"[!] Retrying... (Attempt {retry_count}/{max_retries})")
                            logger.info(f"Retry attempt {retry_count}/{max_retries}")
                            time.sleep(5)  # Wait before retry
                            continue
                        else:
                            logger.error("Max retries reached for CAPTCHA solving")
                            raise Exception(
                                "Google CAPTCHA could not be solved. Please:\n"
                                "1. Try again later\n"
                                "2. Use a different IP/proxy\n"
                                "3. Reduce scraping frequency"
                            )
                
                # Scroll to load more results if enabled
                if scroll:
                    self._scroll_page(scroll_attempts=Settings.GOOGLE_MAX_SCROLL_ATTEMPTS)
                
                # Extract all links from page
                links = self._extract_result_links()
                
                # Filter for Facebook Business Pages
                facebook_urls = self._filter_facebook_urls(links)
                all_urls.extend(facebook_urls)
                
                # Limit to max_results
                all_urls = all_urls[:max_results]
                
                logger.info(f"Search completed: Found {len(all_urls)} Facebook pages")
                
                # Cache results
                self.search_results_cache[cache_key] = all_urls
                
                return all_urls
                
            except Exception as e:
                # If it's not a CAPTCHA error, raise immediately
                if "CAPTCHA" not in str(e):
                    logger.error(f"Search failed: {e}")
                    raise
                # If it is a CAPTCHA error and we're out of retries, raise
                if retry_count >= max_retries:
                    logger.error(f"Search failed after {max_retries} retries: {e}")
                    raise
        
        # Should not reach here, but just in case
        return all_urls
    
    def search_multiple(
        self,
        queries: List[str],
        max_per_query: int = None
    ) -> Dict[str, List[str]]:
        """
        Perform multiple Google searches.
        
        Args:
            queries: List of search query strings
            max_per_query: Maximum results per query
            
        Returns:
            Dictionary mapping query to list of URLs
        """
        results = {}
        max_per_query = max_per_query or Settings.MAX_RESULTS_PER_QUERY
        
        logger.info(f"Processing {len(queries)} search queries")
        
        for i, query in enumerate(queries, 1):
            try:
                logger.info(f"Query {i}/{len(queries)}: {query}")
                
                urls = self.search(query, max_results=max_per_query)
                results[query] = urls
                
                logger.info(f"Query '{query}': Found {len(urls)} pages")
                
                # Smart delay between queries
                if i < len(queries):
                    self.delay_manager.smart_delay(reason="Between queries")
                    
            except Exception as e:
                logger.error(f"Query '{query}' failed: {e}")
                results[query] = []
                
                # If CAPTCHA detected, stop processing
                if "CAPTCHA" in str(e):
                    logger.error("Stopping due to CAPTCHA")
                    break
        
        # Summary
        total_urls = sum(len(urls) for urls in results.values())
        logger.info(f"Search complete: {len(results)} queries, {total_urls} total URLs")
        
        return results
    
    def get_all_urls(self, results: Dict[str, List[str]]) -> List[str]:
        """
        Get all unique URLs from search results.
        
        Args:
            results: Dictionary from search_multiple()
            
        Returns:
            Deduplicated list of all URLs
        """
        all_urls = []
        for urls in results.values():
            all_urls.extend(urls)
        
        unique_urls = deduplicate_urls(all_urls)
        
        logger.info(f"Total unique URLs: {len(unique_urls)} from {len(all_urls)} total")
        return unique_urls
    
    def clear_cache(self) -> None:
        """Clear search results cache."""
        self.search_results_cache = {}
        logger.info("Search cache cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get searcher statistics.
        
        Returns:
            Dictionary with statistics
        """
        return {
            'cached_searches': len(self.search_results_cache),
            'delay_stats': self.delay_manager.get_stats()
        }
    
    def __repr__(self) -> str:
        """String representation."""
        return f"GoogleSearcher(cached_searches={len(self.search_results_cache)})"
