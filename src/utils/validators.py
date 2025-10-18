"""
Validators - Data validation and cleaning utilities.

Provides validation functions for URLs, phone numbers, text cleaning,
and business data completeness checks.
"""

import re
import logging
from typing import Optional, List, Dict, Any
from urllib.parse import urlparse, parse_qs

from config.settings import Settings

logger = logging.getLogger(__name__)


def is_valid_url(url: str) -> bool:
    """
    Check if a string is a valid URL.
    
    Args:
        url: URL string to validate
        
    Returns:
        True if valid URL, False otherwise
    """
    if not url or not isinstance(url, str):
        return False
    
    try:
        result = urlparse(url.strip())
        return all([result.scheme, result.netloc])
    except Exception:
        return False


def is_facebook_url(url: str) -> bool:
    """
    Check if a URL is a Facebook URL.
    
    Args:
        url: URL to check
        
    Returns:
        True if Facebook URL, False otherwise
    """
    if not is_valid_url(url):
        return False
    
    try:
        parsed = urlparse(url.lower())
        return 'facebook.com' in parsed.netloc or 'fb.com' in parsed.netloc
    except Exception:
        return False


def is_facebook_page_url(url: str) -> bool:
    """
    Check if a URL is a Facebook Business Page (not profile, post, etc.).
    
    Args:
        url: URL to check
        
    Returns:
        True if Facebook Business Page, False otherwise
    """
    if not is_facebook_url(url):
        return False
    
    url_lower = url.lower()
    
    # First, check reject patterns (posts, photos, events, etc.)
    for pattern in Settings.FB_REJECT_PATTERNS:
        if re.search(pattern, url_lower):
            logger.debug(f"URL rejected by pattern {pattern}: {url}")
            return False
    
    # Then, check accept patterns (pages, business profiles)
    for pattern in Settings.FB_PAGE_PATTERNS:
        if re.search(pattern, url_lower):
            logger.debug(f"URL accepted by pattern {pattern}: {url}")
            return True
    
    # Default: if it's facebook.com/something and not explicitly rejected, accept
    # This handles various page formats
    if re.match(r'https?://(?:www\.)?facebook\.com/[^/]+/?$', url_lower):
        return True
    
    return False


def normalize_facebook_url(url: str) -> str:
    """
    Normalize Facebook URL by removing query parameters and fragments.
    
    Args:
        url: Facebook URL to normalize
        
    Returns:
        Normalized URL (canonical form)
    """
    if not url:
        return url
    
    try:
        parsed = urlparse(url)
        
        # Remove query parameters except 'id' for profile.php URLs
        if 'profile.php' in parsed.path:
            query_params = parse_qs(parsed.query)
            if 'id' in query_params:
                query = f"id={query_params['id'][0]}"
            else:
                query = ''
        else:
            query = ''
        
        # Reconstruct URL without fragment and most query params
        normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        if query:
            normalized += f"?{query}"
        
        # Remove trailing slash
        normalized = normalized.rstrip('/')
        
        return normalized
    except Exception as e:
        logger.warning(f"Error normalizing URL {url}: {e}")
        return url


def clean_text(text: Optional[str]) -> str:
    """
    Clean and normalize text.
    
    Args:
        text: Text to clean
        
    Returns:
        Cleaned text
    """
    if not text:
        return ""
    
    # Convert to string if not already
    text = str(text)
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Trim
    text = text.strip()
    
    # Remove common unwanted characters
    text = text.replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
    
    # Remove extra spaces again after replacements
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text


def is_valid_phone(phone: str) -> bool:
    """
    Validate phone number format.
    
    Args:
        phone: Phone number string
        
    Returns:
        True if valid phone format, False otherwise
    """
    if not phone or not isinstance(phone, str):
        return False
    
    # Remove common formatting characters
    cleaned = re.sub(r'[\s\-\(\)\.]', '', phone)
    
    # Check if it's mostly digits (allowing + at start)
    if not re.match(r'^\+?\d{7,15}$', cleaned):
        return False
    
    return True


def normalize_phone(phone: str) -> str:
    """
    Normalize phone number to a consistent format.
    
    Args:
        phone: Phone number to normalize
        
    Returns:
        Normalized phone number
    """
    if not phone:
        return ""
    
    # Keep only digits and leading +
    normalized = re.sub(r'[^\d+]', '', phone)
    
    # Ensure + is only at the start
    if '+' in normalized:
        normalized = '+' + normalized.replace('+', '')
    
    return normalized


def validate_business_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate and score business data completeness.
    
    Args:
        data: Dictionary with business data fields
        
    Returns:
        Dictionary with validation results and completeness score
    """
    required_fields = ['business_name', 'source_url']
    optional_fields = ['description', 'website', 'phone']
    
    validation = {
        'is_valid': True,
        'errors': [],
        'warnings': [],
        'completeness_score': 0,
        'has_contact': False
    }
    
    # Check required fields
    for field in required_fields:
        if not data.get(field):
            validation['is_valid'] = False
            validation['errors'].append(f"Missing required field: {field}")
    
    # Calculate completeness score (0-100)
    total_fields = len(required_fields) + len(optional_fields)
    filled_fields = sum(1 for f in required_fields + optional_fields if data.get(f))
    validation['completeness_score'] = int((filled_fields / total_fields) * 100)
    
    # Check for at least one contact method
    has_website = bool(data.get('website'))
    has_phone = bool(data.get('phone'))
    validation['has_contact'] = has_website or has_phone
    
    if not validation['has_contact']:
        validation['warnings'].append("No contact method found (website or phone)")
    
    # Validate URL format
    if data.get('source_url') and not is_valid_url(data['source_url']):
        validation['errors'].append("Invalid source URL format")
    
    if data.get('website') and not is_valid_url(data['website']):
        validation['warnings'].append("Invalid website URL format")
    
    # Validate phone format
    if data.get('phone') and not is_valid_phone(data['phone']):
        validation['warnings'].append("Invalid phone number format")
    
    return validation


def deduplicate_urls(urls: List[str]) -> List[str]:
    """
    Remove duplicate URLs using canonical comparison.
    
    Args:
        urls: List of URLs
        
    Returns:
        List of unique URLs
    """
    seen = set()
    unique_urls = []
    
    for url in urls:
        if not url:
            continue
        
        # Normalize for comparison
        if is_facebook_url(url):
            canonical = normalize_facebook_url(url)
        else:
            canonical = url.lower().rstrip('/')
        
        if canonical not in seen:
            seen.add(canonical)
            unique_urls.append(url)  # Keep original URL
    
    logger.debug(f"Deduplicated {len(urls)} URLs to {len(unique_urls)} unique URLs")
    return unique_urls


def extract_domain(url: str) -> Optional[str]:
    """
    Extract domain from URL.
    
    Args:
        url: URL string
        
    Returns:
        Domain string or None if invalid
    """
    if not is_valid_url(url):
        return None
    
    try:
        parsed = urlparse(url)
        return parsed.netloc
    except Exception:
        return None


def is_external_website(url: str) -> bool:
    """
    Check if URL is an external website (not Facebook).
    
    Args:
        url: URL to check
        
    Returns:
        True if external website, False otherwise
    """
    if not is_valid_url(url):
        return False
    
    # Not a Facebook URL
    return not is_facebook_url(url)


def sanitize_filename(filename: str, max_length: int = 255) -> str:
    """
    Sanitize filename by removing invalid characters.
    
    Args:
        filename: Filename to sanitize
        max_length: Maximum filename length
        
    Returns:
        Sanitized filename
    """
    if not filename:
        return "unnamed"
    
    # Remove invalid filename characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Remove control characters
    sanitized = re.sub(r'[\x00-\x1f\x7f]', '', sanitized)
    
    # Trim to max length
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length]
    
    # Remove leading/trailing spaces and dots
    sanitized = sanitized.strip('. ')
    
    return sanitized or "unnamed"


def truncate_text(text: str, max_length: int = 200, suffix: str = "...") -> str:
    """
    Truncate text to maximum length.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated
        
    Returns:
        Truncated text
    """
    if not text:
        return ""
    
    text = clean_text(text)
    
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


class DataValidator:
    """
    Data validator class for batch validation.
    """
    
    def __init__(self):
        """Initialize validator."""
        self.validation_results = []
    
    def validate_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate a single business record.
        
        Args:
            record: Business data record
            
        Returns:
            Validation results
        """
        result = validate_business_data(record)
        self.validation_results.append(result)
        return result
    
    def get_summary(self) -> Dict[str, Any]:
        """
        Get validation summary statistics.
        
        Returns:
            Summary dictionary
        """
        if not self.validation_results:
            return {
                'total_records': 0,
                'valid_records': 0,
                'invalid_records': 0,
                'average_completeness': 0,
                'records_with_contact': 0
            }
        
        total = len(self.validation_results)
        valid = sum(1 for r in self.validation_results if r['is_valid'])
        avg_completeness = sum(r['completeness_score'] for r in self.validation_results) / total
        with_contact = sum(1 for r in self.validation_results if r['has_contact'])
        
        return {
            'total_records': total,
            'valid_records': valid,
            'invalid_records': total - valid,
            'average_completeness': round(avg_completeness, 2),
            'records_with_contact': with_contact,
            'contact_rate': round((with_contact / total) * 100, 2) if total > 0 else 0
        }
    
    def reset(self) -> None:
        """Reset validation results."""
        self.validation_results = []
