"""
Unit tests for validators module.
"""

import pytest
from src.utils.validators import (
    is_valid_url,
    is_facebook_url,
    is_facebook_page_url,
    normalize_facebook_url,
    clean_text,
    is_valid_phone,
    normalize_phone,
    validate_business_data,
    deduplicate_urls,
    extract_domain,
    is_external_website,
    sanitize_filename,
    truncate_text,
    DataValidator
)


class TestURLValidation:
    """Test URL validation functions."""
    
    def test_is_valid_url_valid(self):
        """Test valid URLs."""
        assert is_valid_url("https://www.google.com")
        assert is_valid_url("http://facebook.com")
        assert is_valid_url("https://example.com/path?query=value")
    
    def test_is_valid_url_invalid(self):
        """Test invalid URLs."""
        assert not is_valid_url("")
        assert not is_valid_url(None)
        assert not is_valid_url("not a url")
        assert not is_valid_url("www.example.com")  # No scheme
    
    def test_is_facebook_url(self):
        """Test Facebook URL detection."""
        assert is_facebook_url("https://www.facebook.com/page")
        assert is_facebook_url("http://facebook.com")
        assert is_facebook_url("https://fb.com/page")
        assert not is_facebook_url("https://www.google.com")
        assert not is_facebook_url("invalid")
    
    def test_is_facebook_page_url(self):
        """Test Facebook page URL detection."""
        # Valid page URLs
        assert is_facebook_page_url("https://www.facebook.com/BusinessName")
        assert is_facebook_page_url("https://facebook.com/pages/Business/123456")
        assert is_facebook_page_url("https://facebook.com/profile.php?id=123456")
        
        # Invalid (posts, photos, events, etc.)
        assert not is_facebook_page_url("https://facebook.com/user/posts/123")
        assert not is_facebook_page_url("https://facebook.com/user/photos/123")
        assert not is_facebook_page_url("https://facebook.com/events/123")
        assert not is_facebook_page_url("https://facebook.com/groups/123")
        assert not is_facebook_page_url("https://www.google.com")
    
    def test_normalize_facebook_url(self):
        """Test Facebook URL normalization."""
        # Remove query params
        url = "https://facebook.com/page?ref=bookmarks"
        normalized = normalize_facebook_url(url)
        assert "?" not in normalized or "id=" in normalized
        assert normalized.startswith("https://facebook.com/page")
        
        # Keep id for profile.php
        url = "https://facebook.com/profile.php?id=123&ref=home"
        normalized = normalize_facebook_url(url)
        assert "id=123" in normalized
        
        # Remove trailing slash
        url = "https://facebook.com/page/"
        normalized = normalize_facebook_url(url)
        assert not normalized.endswith("/")
    
    def test_extract_domain(self):
        """Test domain extraction."""
        assert extract_domain("https://www.facebook.com/page") == "www.facebook.com"
        assert extract_domain("http://example.com:8080/path") == "example.com:8080"
        assert extract_domain("invalid") is None
    
    def test_is_external_website(self):
        """Test external website detection."""
        assert is_external_website("https://www.example.com")
        assert is_external_website("https://www.business-site.com")
        assert not is_external_website("https://www.facebook.com/page")
        assert not is_external_website("invalid")


class TestTextCleaning:
    """Test text cleaning functions."""
    
    def test_clean_text(self):
        """Test text cleaning."""
        assert clean_text("  Hello   World  ") == "Hello World"
        assert clean_text("Line1\nLine2\tLine3") == "Line1 Line2 Line3"
        assert clean_text("") == ""
        assert clean_text(None) == ""
        assert clean_text("Multiple   spaces") == "Multiple spaces"
    
    def test_truncate_text(self):
        """Test text truncation."""
        text = "This is a very long text that needs to be truncated"
        truncated = truncate_text(text, max_length=20)
        assert len(truncated) <= 20
        assert truncated.endswith("...")
        
        short_text = "Short"
        assert truncate_text(short_text, max_length=20) == "Short"
    
    def test_sanitize_filename(self):
        """Test filename sanitization."""
        assert sanitize_filename("valid_filename.txt") == "valid_filename.txt"
        assert sanitize_filename("invalid:name<>?.txt") == "invalid_name__.txt"
        assert sanitize_filename("  spaces  ") == "spaces"
        assert sanitize_filename("") == "unnamed"
        
        # Test max length
        long_name = "a" * 300
        sanitized = sanitize_filename(long_name, max_length=255)
        assert len(sanitized) <= 255


class TestPhoneValidation:
    """Test phone validation and normalization."""
    
    def test_is_valid_phone(self):
        """Test phone validation."""
        # Valid formats
        assert is_valid_phone("+1234567890")
        assert is_valid_phone("(123) 456-7890")
        assert is_valid_phone("123-456-7890")
        assert is_valid_phone("1234567890")
        
        # Invalid formats
        assert not is_valid_phone("")
        assert not is_valid_phone(None)
        assert not is_valid_phone("123")  # Too short
        assert not is_valid_phone("abc-def-ghij")
    
    def test_normalize_phone(self):
        """Test phone normalization."""
        assert normalize_phone("(123) 456-7890") == "1234567890"
        assert normalize_phone("+1 (123) 456-7890") == "+11234567890"
        assert normalize_phone("123.456.7890") == "1234567890"
        assert normalize_phone("") == ""


class TestBusinessDataValidation:
    """Test business data validation."""
    
    def test_validate_complete_data(self):
        """Test validation of complete business data."""
        data = {
            'business_name': 'Test Business',
            'source_url': 'https://facebook.com/test',
            'description': 'A test business',
            'website': 'https://www.testbusiness.com',
            'phone': '123-456-7890'
        }
        
        result = validate_business_data(data)
        assert result['is_valid']
        assert result['completeness_score'] == 100
        assert result['has_contact']
        assert len(result['errors']) == 0
    
    def test_validate_minimal_data(self):
        """Test validation of minimal business data."""
        data = {
            'business_name': 'Test Business',
            'source_url': 'https://facebook.com/test'
        }
        
        result = validate_business_data(data)
        assert result['is_valid']
        assert result['completeness_score'] < 100
        assert not result['has_contact']
        assert 'No contact method' in str(result['warnings'])
    
    def test_validate_missing_required(self):
        """Test validation with missing required fields."""
        data = {
            'description': 'A business without name'
        }
        
        result = validate_business_data(data)
        assert not result['is_valid']
        assert len(result['errors']) > 0
        assert any('business_name' in err for err in result['errors'])
    
    def test_validate_invalid_url(self):
        """Test validation with invalid URL."""
        data = {
            'business_name': 'Test',
            'source_url': 'not-a-url',
            'website': 'also-not-a-url'
        }
        
        result = validate_business_data(data)
        assert len(result['errors']) > 0 or len(result['warnings']) > 0


class TestURLDeduplication:
    """Test URL deduplication."""
    
    def test_deduplicate_urls(self):
        """Test deduplication of URLs."""
        urls = [
            "https://facebook.com/page1",
            "https://facebook.com/page1?ref=home",
            "https://facebook.com/page1/",
            "https://facebook.com/page2",
            "https://facebook.com/page2?ref=search"
        ]
        
        unique = deduplicate_urls(urls)
        assert len(unique) == 2  # page1 and page2
    
    def test_deduplicate_empty(self):
        """Test deduplication with empty list."""
        assert deduplicate_urls([]) == []
        assert deduplicate_urls([None, "", None]) == []
    
    def test_deduplicate_mixed(self):
        """Test deduplication with mixed URLs."""
        urls = [
            "https://facebook.com/page1",
            "https://example.com/page",
            "https://example.com/page/",
            "https://facebook.com/page1?ref=x"
        ]
        
        unique = deduplicate_urls(urls)
        assert len(unique) == 2  # One Facebook, one example.com


class TestDataValidator:
    """Test DataValidator class."""
    
    def test_validator_batch(self):
        """Test batch validation."""
        validator = DataValidator()
        
        records = [
            {
                'business_name': 'Business 1',
                'source_url': 'https://facebook.com/b1',
                'phone': '123-456-7890'
            },
            {
                'business_name': 'Business 2',
                'source_url': 'https://facebook.com/b2',
                'website': 'https://example.com'
            },
            {
                'description': 'Missing name'
            }
        ]
        
        for record in records:
            validator.validate_record(record)
        
        summary = validator.get_summary()
        assert summary['total_records'] == 3
        assert summary['valid_records'] == 2
        assert summary['invalid_records'] == 1
        assert summary['records_with_contact'] == 2
    
    def test_validator_reset(self):
        """Test validator reset."""
        validator = DataValidator()
        validator.validate_record({
            'business_name': 'Test',
            'source_url': 'https://facebook.com/test'
        })
        
        assert validator.get_summary()['total_records'] == 1
        
        validator.reset()
        assert validator.get_summary()['total_records'] == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
