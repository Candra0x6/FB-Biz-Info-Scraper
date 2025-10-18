"""
Business information extractor.

Extracts business name, description, and website URL from Facebook page HTML
using multiple strategies and fallbacks.
"""

import re
import logging
from typing import Dict, Optional, List
from bs4 import BeautifulSoup
from urllib.parse import urlparse, unquote

from config.settings import Settings

# Configure logging
logger = logging.getLogger(__name__)


class BusinessExtractor:
    """
    Extract business information from Facebook page HTML.
    
    Uses multiple extraction strategies with fallbacks:
    1. Meta tags (og:title, og:description)
    2. Structured data (JSON-LD)
    3. Visible page elements (headers, About section)
    4. Page title parsing
    
    Attributes:
        settings: Application settings
        extraction_stats: Statistics on extraction success rates
    """
    
    def __init__(self, settings: Optional[Settings] = None):
        """
        Initialize the business extractor.
        
        Args:
            settings: Application settings (uses defaults if None)
        """
        self.settings = settings or Settings()
        self.extraction_stats = {
            'total_pages': 0,
            'name_extracted': 0,
            'description_extracted': 0,
            'website_extracted': 0,
            'extraction_methods': {}
        }
    
    def extract(self, html: str, url: str) -> Dict[str, Optional[str]]:
        """
        Extract all business information from HTML.
        
        Args:
            html: Raw HTML content of Facebook page
            url: URL of the Facebook page
        
        Returns:
            Dictionary with keys: name, description, website, extraction_method
        """
        self.extraction_stats['total_pages'] += 1
        
        soup = BeautifulSoup(html, 'html.parser')
        
        result = {
            'url': url,
            'name': None,
            'description': None,
            'website': None,
            'extraction_method': None
        }
        
        # Extract business name
        name, name_method = self._extract_name(soup, url)
        result['name'] = name
        if name:
            self.extraction_stats['name_extracted'] += 1
        
        # Extract description
        description, desc_method = self._extract_description(soup)
        result['description'] = description
        if description:
            self.extraction_stats['description_extracted'] += 1
        
        # Extract website
        website, web_method = self._extract_website(soup)
        result['website'] = website
        if website:
            self.extraction_stats['website_extracted'] += 1
        
        # Track extraction method used
        method = f"name:{name_method},desc:{desc_method},web:{web_method}"
        result['extraction_method'] = method
        self.extraction_stats['extraction_methods'][method] = \
            self.extraction_stats['extraction_methods'].get(method, 0) + 1
        
        logger.info(f"Extracted from {url}: name={bool(name)}, "
                   f"desc={bool(description)}, website={bool(website)}")
        
        return result
    
    def _extract_name(self, soup: BeautifulSoup, url: str) -> tuple[Optional[str], str]:
        """
        Extract business name using multiple strategies.
        
        Args:
            soup: BeautifulSoup parsed HTML
            url: Facebook page URL
        
        Returns:
            Tuple of (business_name, extraction_method)
        """
        # Strategy 1: Meta og:title tag
        meta_title = soup.find('meta', property='og:title')
        if meta_title and meta_title.get('content'):
            name = self._clean_business_name(meta_title['content'])
            if name:
                logger.debug(f"Name from og:title: {name}")
                return name, "meta_og_title"
        
        # Strategy 2: Twitter title meta tag
        twitter_title = soup.find('meta', attrs={'name': 'twitter:title'})
        if twitter_title and twitter_title.get('content'):
            name = self._clean_business_name(twitter_title['content'])
            if name:
                logger.debug(f"Name from twitter:title: {name}")
                return name, "meta_twitter_title"
        
        # Strategy 3: Page title tag
        title_tag = soup.find('title')
        if title_tag and title_tag.string:
            name = self._clean_business_name(title_tag.string)
            if name:
                logger.debug(f"Name from title tag: {name}")
                return name, "title_tag"
        
        # Strategy 4: H1 headers with business name selectors
        for selector in self.settings.FB_SELECTORS.get('name', []):
            try:
                element = soup.select_one(selector)
                if element:
                    name = self._clean_business_name(element.get_text())
                    if name:
                        logger.debug(f"Name from selector {selector}: {name}")
                        return name, f"selector_{selector[:20]}"
            except Exception as e:
                logger.debug(f"Selector {selector} failed: {e}")
        
        # Strategy 5: Extract from URL (last resort)
        url_name = self._extract_name_from_url(url)
        if url_name:
            logger.debug(f"Name from URL: {url_name}")
            return url_name, "url_extraction"
        
        logger.warning(f"Could not extract business name from page")
        return None, "failed"
    
    def _extract_description(self, soup: BeautifulSoup) -> tuple[Optional[str], str]:
        """
        Extract business description using multiple strategies.
        
        Args:
            soup: BeautifulSoup parsed HTML
        
        Returns:
            Tuple of (description, extraction_method)
        """
        # Strategy 1: Meta og:description tag
        meta_desc = soup.find('meta', property='og:description')
        if meta_desc and meta_desc.get('content'):
            desc = self._clean_description(meta_desc['content'])
            if desc and len(desc) > 20:  # Ensure meaningful description
                logger.debug(f"Description from og:description: {desc[:50]}...")
                return desc, "meta_og_description"
        
        # Strategy 2: Meta description tag
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc and meta_desc.get('content'):
            desc = self._clean_description(meta_desc['content'])
            if desc and len(desc) > 20:
                logger.debug(f"Description from meta description: {desc[:50]}...")
                return desc, "meta_description"
        
        # Strategy 3: About section selectors
        for selector in self.settings.FB_SELECTORS.get('description', []):
            try:
                element = soup.select_one(selector)
                if element:
                    desc = self._clean_description(element.get_text())
                    if desc and len(desc) > 20:
                        logger.debug(f"Description from selector: {desc[:50]}...")
                        return desc, f"selector_{selector[:20]}"
            except Exception as e:
                logger.debug(f"Description selector {selector} failed: {e}")
        
        # Strategy 4: Look for common "About" text patterns
        about_patterns = [
            r'<div[^>]*class="[^"]*about[^"]*"[^>]*>(.*?)</div>',
            r'<section[^>]*class="[^"]*about[^"]*"[^>]*>(.*?)</section>',
        ]
        
        html_str = str(soup)
        for pattern in about_patterns:
            match = re.search(pattern, html_str, re.IGNORECASE | re.DOTALL)
            if match:
                # Parse the matched HTML
                about_soup = BeautifulSoup(match.group(1), 'html.parser')
                desc = self._clean_description(about_soup.get_text())
                if desc and len(desc) > 20:
                    logger.debug(f"Description from pattern: {desc[:50]}...")
                    return desc, "pattern_match"
        
        logger.debug("Could not extract business description")
        return None, "failed"
    
    def _extract_website(self, soup: BeautifulSoup) -> tuple[Optional[str], str]:
        """
        Extract business website URL using multiple strategies.
        
        Args:
            soup: BeautifulSoup parsed HTML
        
        Returns:
            Tuple of (website_url, extraction_method)
        """
        # Strategy 1: Link tags with rel="canonical" or "alternate"
        link_tag = soup.find('link', rel='canonical')
        if link_tag and link_tag.get('href'):
            url = link_tag['href']
            if self._is_external_website(url):
                logger.debug(f"Website from canonical link: {url}")
                return url, "link_canonical"
        
        # Strategy 2: Website selectors from settings
        for selector in self.settings.FB_SELECTORS.get('website', []):
            try:
                elements = soup.select(selector)
                for element in elements:
                    # Check href attribute
                    url = element.get('href')
                    if url and self._is_external_website(url):
                        # Clean Facebook redirect URLs
                        clean_url = self._clean_facebook_redirect(url)
                        logger.debug(f"Website from selector: {clean_url}")
                        return clean_url, f"selector_{selector[:20]}"
                    
                    # Check text content for URLs
                    text = element.get_text()
                    url = self._extract_url_from_text(text)
                    if url:
                        logger.debug(f"Website from text: {url}")
                        return url, f"selector_text_{selector[:20]}"
            except Exception as e:
                logger.debug(f"Website selector {selector} failed: {e}")
        
        # Strategy 3: Find external links in entire page
        all_links = soup.find_all('a', href=True)
        for link in all_links:
            url = link['href']
            if self._is_external_website(url):
                clean_url = self._clean_facebook_redirect(url)
                # Verify it's likely a business website
                if self._is_likely_business_url(clean_url):
                    logger.debug(f"Website from page links: {clean_url}")
                    return clean_url, "page_links"
        
        # Strategy 4: Extract URLs from all text content
        all_text = soup.get_text()
        url = self._extract_url_from_text(all_text)
        if url:
            logger.debug(f"Website from text extraction: {url}")
            return url, "text_extraction"
        
        logger.debug("Could not extract business website")
        return None, "failed"
    
    def _clean_business_name(self, name: str) -> Optional[str]:
        """
        Clean and normalize business name.
        
        Args:
            name: Raw business name
        
        Returns:
            Cleaned business name or None if invalid
        """
        if not name:
            return None
        
        # Remove common suffixes like " | Facebook"
        name = re.sub(r'\s*[|\-]\s*Facebook.*$', '', name, flags=re.IGNORECASE)
        
        # Remove extra whitespace
        name = ' '.join(name.split())
        
        # Remove leading/trailing punctuation
        name = name.strip(' .-_|')
        
        # Validate: must have at least 2 characters
        if len(name) < 2:
            return None
        
        # Reject generic names
        generic_names = ['facebook', 'page not found', 'error', 'home']
        if name.lower() in generic_names:
            return None
        
        return name
    
    def _clean_description(self, description: str) -> Optional[str]:
        """
        Clean and normalize business description.
        
        Args:
            description: Raw description text
        
        Returns:
            Cleaned description or None if invalid
        """
        if not description:
            return None
        
        # Remove extra whitespace and normalize
        description = ' '.join(description.split())
        
        # Remove very short descriptions (likely not useful)
        if len(description) < 10:
            return None
        
        # Truncate very long descriptions
        max_length = 500
        if len(description) > max_length:
            description = description[:max_length].rsplit(' ', 1)[0] + '...'
        
        return description
    
    def _extract_name_from_url(self, url: str) -> Optional[str]:
        """
        Extract business name from Facebook page URL.
        
        Args:
            url: Facebook page URL
        
        Returns:
            Business name extracted from URL or None
        """
        try:
            parsed = urlparse(url)
            path = parsed.path.strip('/')
            
            # Remove "pages/" prefix if present
            path = re.sub(r'^pages/', '', path)
            
            # Get the first segment (business name)
            segments = path.split('/')
            if segments:
                name = segments[0]
                
                # URL decode
                name = unquote(name)
                
                # Replace hyphens/underscores with spaces
                name = re.sub(r'[-_]+', ' ', name)
                
                # Capitalize words
                name = ' '.join(word.capitalize() for word in name.split())
                
                return name
        except Exception as e:
            logger.debug(f"Failed to extract name from URL: {e}")
        
        return None
    
    def _is_external_website(self, url: str) -> bool:
        """
        Check if URL is an external website (not Facebook).
        
        Args:
            url: URL to check
        
        Returns:
            True if external website, False otherwise
        """
        if not url:
            return False
        
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            
            # Exclude Facebook domains
            fb_domains = ['facebook.com', 'fb.com', 'fb.me', 'm.facebook.com']
            for fb_domain in fb_domains:
                if fb_domain in domain:
                    return False
            
            # Must have a valid domain
            return bool(domain and '.' in domain)
        except:
            return False
    
    def _clean_facebook_redirect(self, url: str) -> str:
        """
        Clean Facebook redirect URL to get actual destination.
        
        Facebook often wraps external links like:
        https://l.facebook.com/l.php?u=https%3A%2F%2Fexample.com&...
        
        Args:
            url: Potentially wrapped URL
        
        Returns:
            Clean destination URL
        """
        if not url:
            return url
        
        # Check for Facebook redirect pattern
        if 'l.facebook.com/l.php' in url or 'lm.facebook.com/l.php' in url:
            # Extract 'u' parameter
            match = re.search(r'[?&]u=([^&]+)', url)
            if match:
                clean_url = unquote(match.group(1))
                return clean_url
        
        return url
    
    def _extract_url_from_text(self, text: str) -> Optional[str]:
        """
        Extract URL from plain text.
        
        Args:
            text: Text that may contain a URL
        
        Returns:
            Extracted URL or None
        """
        if not text:
            return None
        
        # URL pattern
        url_pattern = r'https?://(?:www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b(?:[-a-zA-Z0-9()@:%_\+.~#?&/=]*)'
        
        matches = re.findall(url_pattern, text)
        for match in matches:
            if self._is_external_website(match):
                return match
        
        return None
    
    def _is_likely_business_url(self, url: str) -> bool:
        """
        Check if URL is likely a business website.
        
        Args:
            url: URL to check
        
        Returns:
            True if likely a business URL
        """
        if not url:
            return False
        
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            path = parsed.path.lower()
            
            # Exclude common social media and non-business domains
            excluded_domains = [
                'youtube.com', 'youtu.be',
                'instagram.com', 'instagr.am',
                'twitter.com', 'x.com',
                'linkedin.com',
                'pinterest.com',
                'tiktok.com',
                'snapchat.com',
                'reddit.com',
                'tumblr.com'
            ]
            
            for excluded in excluded_domains:
                if excluded in domain:
                    return False
            
            # Exclude terms of service, privacy policy, etc.
            excluded_paths = ['terms', 'privacy', 'policy', 'legal', 'disclaimer']
            for excluded in excluded_paths:
                if excluded in path:
                    return False
            
            return True
        except:
            return False
    
    def get_stats(self) -> Dict[str, any]:
        """
        Get extraction statistics.
        
        Returns:
            Dictionary with extraction statistics
        """
        stats = self.extraction_stats.copy()
        
        if stats['total_pages'] > 0:
            stats['name_success_rate'] = (stats['name_extracted'] / stats['total_pages']) * 100
            stats['description_success_rate'] = (stats['description_extracted'] / stats['total_pages']) * 100
            stats['website_success_rate'] = (stats['website_extracted'] / stats['total_pages']) * 100
        else:
            stats['name_success_rate'] = 0
            stats['description_success_rate'] = 0
            stats['website_success_rate'] = 0
        
        return stats
    
    def reset_stats(self) -> None:
        """Reset extraction statistics."""
        self.extraction_stats = {
            'total_pages': 0,
            'name_extracted': 0,
            'description_extracted': 0,
            'website_extracted': 0,
            'extraction_methods': {}
        }
    
    def print_stats(self) -> None:
        """Print extraction statistics to console."""
        stats = self.get_stats()
        
        print("\n" + "="*60)
        print("BUSINESS EXTRACTION STATISTICS")
        print("="*60)
        print(f"Total pages processed: {stats['total_pages']}")
        print(f"Names extracted: {stats['name_extracted']} ({stats['name_success_rate']:.1f}%)")
        print(f"Descriptions extracted: {stats['description_extracted']} ({stats['description_success_rate']:.1f}%)")
        print(f"Websites extracted: {stats['website_extracted']} ({stats['website_success_rate']:.1f}%)")
        
        if stats['extraction_methods']:
            print("\nExtraction methods used:")
            for method, count in sorted(stats['extraction_methods'].items(), 
                                       key=lambda x: x[1], reverse=True)[:5]:
                print(f"  {method}: {count}")
        
        print("="*60 + "\n")
    
    def __repr__(self) -> str:
        """String representation."""
        stats = self.get_stats()
        return (f"BusinessExtractor(processed={stats['total_pages']}, "
                f"name_rate={stats['name_success_rate']:.1f}%, "
                f"desc_rate={stats['description_success_rate']:.1f}%, "
                f"web_rate={stats['website_success_rate']:.1f}%)")
