"""
Phone number extractor.

Extracts and normalizes phone numbers from Facebook page HTML using
regex patterns and validation.
"""

import re
import logging
from typing import List, Optional, Dict, Set
from bs4 import BeautifulSoup

from config.settings import Settings

# Configure logging
logger = logging.getLogger(__name__)


class PhoneExtractor:
    """
    Extract and normalize phone numbers from Facebook page HTML.
    
    Supports multiple phone formats:
    - US: (123) 456-7890, 123-456-7890, 123.456.7890, +1 123 456 7890
    - International: +XX XXX XXX XXXX
    
    Features:
    - Multiple extraction strategies
    - Phone number normalization
    - Duplicate removal
    - Format validation
    
    Attributes:
        settings: Application settings
        extraction_stats: Statistics on extraction success
    """
    
    def __init__(self, settings: Optional[Settings] = None):
        """
        Initialize the phone extractor.
        
        Args:
            settings: Application settings (uses defaults if None)
        """
        self.settings = settings or Settings()
        self.extraction_stats = {
            'total_pages': 0,
            'pages_with_phones': 0,
            'total_phones_found': 0,
            'format_distribution': {}
        }
    
    def extract(self, html: str, url: str) -> Dict[str, any]:
        """
        Extract all phone numbers from HTML.
        
        Args:
            html: Raw HTML content of Facebook page
            url: URL of the Facebook page
        
        Returns:
            Dictionary with keys: url, phones, phone_count, extraction_method
        """
        self.extraction_stats['total_pages'] += 1
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # Extract using multiple strategies
        phones = set()
        extraction_methods = []
        
        # Strategy 1: Meta tags
        meta_phones = self._extract_from_meta(soup)
        if meta_phones:
            phones.update(meta_phones)
            extraction_methods.append('meta_tags')
        
        # Strategy 2: Phone number selectors
        selector_phones = self._extract_from_selectors(soup)
        if selector_phones:
            phones.update(selector_phones)
            extraction_methods.append('selectors')
        
        # Strategy 3: Text content with regex
        text_phones = self._extract_from_text(soup.get_text())
        if text_phones:
            phones.update(text_phones)
            extraction_methods.append('text_regex')
        
        # Strategy 4: Link href attributes (tel: links)
        link_phones = self._extract_from_links(soup)
        if link_phones:
            phones.update(link_phones)
            extraction_methods.append('tel_links')
        
        # Normalize and validate all found phones
        normalized_phones = []
        for phone in phones:
            normalized = self._normalize_phone(phone)
            if normalized and self._validate_phone(normalized):
                normalized_phones.append(normalized)
        
        # Remove duplicates and sort
        unique_phones = sorted(list(set(normalized_phones)))
        
        # Update statistics
        if unique_phones:
            self.extraction_stats['pages_with_phones'] += 1
            self.extraction_stats['total_phones_found'] += len(unique_phones)
            
            # Track format distribution
            for phone in unique_phones:
                format_type = self._detect_format(phone)
                self.extraction_stats['format_distribution'][format_type] = \
                    self.extraction_stats['format_distribution'].get(format_type, 0) + 1
        
        result = {
            'url': url,
            'phones': unique_phones,
            'phone_count': len(unique_phones),
            'extraction_methods': extraction_methods
        }
        
        logger.info(f"Extracted {len(unique_phones)} phone(s) from {url}")
        
        return result
    
    def _extract_from_meta(self, soup: BeautifulSoup) -> Set[str]:
        """
        Extract phone numbers from meta tags.
        
        Args:
            soup: BeautifulSoup parsed HTML
        
        Returns:
            Set of phone numbers found
        """
        phones = set()
        
        # Common meta tags for phone numbers
        meta_tags = [
            {'property': 'og:phone_number'},
            {'name': 'telephone'},
            {'name': 'phone'},
            {'itemprop': 'telephone'}
        ]
        
        for attrs in meta_tags:
            meta = soup.find('meta', attrs=attrs)
            if meta and meta.get('content'):
                phone = meta['content'].strip()
                if phone:
                    phones.add(phone)
                    logger.debug(f"Phone from meta tag: {phone}")
        
        return phones
    
    def _extract_from_selectors(self, soup: BeautifulSoup) -> Set[str]:
        """
        Extract phone numbers using CSS selectors from settings.
        
        Args:
            soup: BeautifulSoup parsed HTML
        
        Returns:
            Set of phone numbers found
        """
        phones = set()
        
        for selector in self.settings.FB_SELECTORS.get('phone', []):
            try:
                elements = soup.select(selector)
                for element in elements:
                    text = element.get_text().strip()
                    if text:
                        # Extract phone from text using regex
                        found_phones = self._extract_phones_from_text(text)
                        phones.update(found_phones)
                        if found_phones:
                            logger.debug(f"Phone from selector {selector}: {found_phones}")
            except Exception as e:
                logger.debug(f"Selector {selector} failed: {e}")
        
        return phones
    
    def _extract_from_text(self, text: str) -> Set[str]:
        """
        Extract phone numbers from plain text using regex.
        
        Args:
            text: Plain text content
        
        Returns:
            Set of phone numbers found
        """
        return self._extract_phones_from_text(text)
    
    def _extract_from_links(self, soup: BeautifulSoup) -> Set[str]:
        """
        Extract phone numbers from tel: links.
        
        Args:
            soup: BeautifulSoup parsed HTML
        
        Returns:
            Set of phone numbers found
        """
        phones = set()
        
        tel_links = soup.find_all('a', href=re.compile(r'^tel:', re.IGNORECASE))
        for link in tel_links:
            href = link.get('href', '')
            # Remove 'tel:' prefix
            phone = re.sub(r'^tel:', '', href, flags=re.IGNORECASE)
            if phone:
                phones.add(phone)
                logger.debug(f"Phone from tel link: {phone}")
        
        return phones
    
    def _extract_phones_from_text(self, text: str) -> Set[str]:
        """
        Extract phone numbers from text using multiple regex patterns.
        
        Args:
            text: Text to search for phone numbers
        
        Returns:
            Set of phone numbers found
        """
        phones = set()
        
        if not text:
            return phones
        
        # Use patterns from settings
        for pattern_name, pattern in self.settings.PHONE_PATTERNS.items():
            try:
                matches = re.finditer(pattern, text)
                for match in matches:
                    phone = match.group(0)
                    phones.add(phone)
                    logger.debug(f"Phone matched by {pattern_name}: {phone}")
            except Exception as e:
                logger.debug(f"Pattern {pattern_name} failed: {e}")
        
        return phones
    
    def _normalize_phone(self, phone: str) -> Optional[str]:
        """
        Normalize phone number to a consistent format.
        
        Converts various formats to: +1 (XXX) XXX-XXXX or +XX XXX XXX XXXX
        
        Args:
            phone: Raw phone number
        
        Returns:
            Normalized phone number or None if invalid
        """
        if not phone:
            return None
        
        # Remove common non-digit characters except +
        cleaned = re.sub(r'[^\d+]', '', phone)
        
        # Must have at least 10 digits
        digits_only = re.sub(r'[^\d]', '', cleaned)
        if len(digits_only) < 10:
            return None
        
        # Handle US phone numbers (10-11 digits)
        if len(digits_only) == 10:
            # Format: +1 (XXX) XXX-XXXX
            return f"+1 ({digits_only[:3]}) {digits_only[3:6]}-{digits_only[6:]}"
        elif len(digits_only) == 11 and digits_only[0] == '1':
            # Remove leading 1 and format
            return f"+1 ({digits_only[1:4]}) {digits_only[4:7]}-{digits_only[7:]}"
        
        # Handle international numbers (12+ digits with country code)
        if len(digits_only) >= 11:
            # Check if starts with +
            if cleaned.startswith('+'):
                # Keep the + and format with spaces
                # Format: +XX XXX XXX XXXX (or similar)
                country_code = digits_only[:2]
                rest = digits_only[2:]
                
                # Split rest into groups of 3 or 4
                if len(rest) <= 9:
                    # Format: +XX XXX XXX XXX
                    groups = [rest[i:i+3] for i in range(0, len(rest), 3)]
                else:
                    # Format: +XX XXXX XXXX...
                    groups = [rest[i:i+4] for i in range(0, len(rest), 4)]
                
                return f"+{country_code} {' '.join(groups)}"
            else:
                # Assume international but missing +
                # Add + and format
                return f"+{digits_only[:2]} {' '.join([digits_only[i:i+3] for i in range(2, len(digits_only), 3)])}"
        
        # Fallback: return digits with + prefix if not present
        if not cleaned.startswith('+'):
            cleaned = '+' + cleaned
        
        return cleaned
    
    def _validate_phone(self, phone: str) -> bool:
        """
        Validate that a phone number is likely legitimate.
        
        Args:
            phone: Normalized phone number
        
        Returns:
            True if valid, False otherwise
        """
        if not phone:
            return False
        
        # Extract digits only
        digits = re.sub(r'[^\d]', '', phone)
        
        # Must have at least 10 digits
        if len(digits) < 10:
            return False
        
        # Check for obviously fake patterns
        # All same digit
        if len(set(digits)) == 1:
            return False
        
        # Sequential digits (123456789)
        if digits in '01234567890123456789':
            return False
        
        # Common fake numbers
        fake_patterns = [
            '0000000000',
            '1111111111',
            '5555555555',
            '1234567890'
        ]
        
        for fake in fake_patterns:
            if fake in digits:
                return False
        
        # Check US area codes (first 3 digits shouldn't be 0 or 1)
        if len(digits) >= 10:
            area_code = digits[-10:-7]  # Get area code from US position
            if area_code[0] in '01':
                return False
        
        return True
    
    def _detect_format(self, phone: str) -> str:
        """
        Detect the format/origin of a phone number.
        
        Args:
            phone: Normalized phone number
        
        Returns:
            Format descriptor (e.g., 'US', 'International')
        """
        digits = re.sub(r'[^\d]', '', phone)
        
        if len(digits) == 10 or (len(digits) == 11 and digits[0] == '1'):
            return 'US/Canada'
        elif phone.startswith('+1'):
            return 'US/Canada (+1)'
        elif phone.startswith('+'):
            # Extract country code
            country_code = digits[:2]
            return f'International (+{country_code})'
        else:
            return 'Unknown format'
    
    def extract_multiple(self, pages: List[Dict[str, str]]) -> List[Dict[str, any]]:
        """
        Extract phone numbers from multiple pages.
        
        Args:
            pages: List of dictionaries with 'html' and 'url' keys
        
        Returns:
            List of extraction results
        """
        results = []
        
        for page in pages:
            html = page.get('html', '')
            url = page.get('url', '')
            
            if html and url:
                result = self.extract(html, url)
                results.append(result)
            else:
                logger.warning(f"Skipping page with missing html or url: {page}")
        
        return results
    
    def get_stats(self) -> Dict[str, any]:
        """
        Get extraction statistics.
        
        Returns:
            Dictionary with extraction statistics
        """
        stats = self.extraction_stats.copy()
        
        if stats['total_pages'] > 0:
            stats['success_rate'] = (stats['pages_with_phones'] / stats['total_pages']) * 100
            stats['avg_phones_per_page'] = stats['total_phones_found'] / stats['total_pages']
        else:
            stats['success_rate'] = 0
            stats['avg_phones_per_page'] = 0
        
        return stats
    
    def reset_stats(self) -> None:
        """Reset extraction statistics."""
        self.extraction_stats = {
            'total_pages': 0,
            'pages_with_phones': 0,
            'total_phones_found': 0,
            'format_distribution': {}
        }
    
    def print_stats(self) -> None:
        """Print extraction statistics to console."""
        stats = self.get_stats()
        
        print("\n" + "="*60)
        print("PHONE NUMBER EXTRACTION STATISTICS")
        print("="*60)
        print(f"Total pages processed: {stats['total_pages']}")
        print(f"Pages with phones: {stats['pages_with_phones']} ({stats['success_rate']:.1f}%)")
        print(f"Total phones found: {stats['total_phones_found']}")
        print(f"Average phones per page: {stats['avg_phones_per_page']:.2f}")
        
        if stats['format_distribution']:
            print("\nPhone number formats:")
            for format_type, count in sorted(stats['format_distribution'].items(), 
                                            key=lambda x: x[1], reverse=True):
                print(f"  {format_type}: {count}")
        
        print("="*60 + "\n")
    
    def __repr__(self) -> str:
        """String representation."""
        stats = self.get_stats()
        return (f"PhoneExtractor(processed={stats['total_pages']}, "
                f"success_rate={stats['success_rate']:.1f}%, "
                f"total_found={stats['total_phones_found']})")
