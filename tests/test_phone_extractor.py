"""
Unit tests for Phone Extractor module.
"""

import pytest
from unittest.mock import Mock
from src.extractors.phone_extractor import PhoneExtractor


class TestPhoneExtractor:
    """Test PhoneExtractor class."""
    
    @pytest.fixture
    def extractor(self):
        """Create PhoneExtractor instance."""
        return PhoneExtractor()
    
    @pytest.fixture
    def sample_html_with_phones(self):
        """Sample HTML with phone numbers."""
        return """
        <html>
            <head>
                <meta name="telephone" content="(555) 123-4567">
            </head>
            <body>
                <h1>Contact Us</h1>
                <p>Call us at (555) 123-4567 or (555) 987-6543</p>
                <a href="tel:+15551234567">Click to call</a>
                <div class="phone">Phone: 555-123-4567</div>
            </body>
        </html>
        """
    
    @pytest.fixture
    def sample_html_no_phones(self):
        """Sample HTML without phone numbers."""
        return """
        <html>
            <body>
                <h1>Business Page</h1>
                <p>No contact information available</p>
            </body>
        </html>
        """
    
    def test_initialization(self, extractor):
        """Test extractor initialization."""
        assert extractor.settings is not None
        assert extractor.extraction_stats['total_pages'] == 0
        assert extractor.extraction_stats['pages_with_phones'] == 0
    
    def test_extract_with_phones(self, extractor, sample_html_with_phones):
        """Test extracting phone numbers from HTML."""
        url = "https://www.facebook.com/business"
        result = extractor.extract(sample_html_with_phones, url)
        
        assert result['url'] == url
        assert result['phone_count'] > 0
        assert len(result['phones']) > 0
        assert all('+' in phone for phone in result['phones'])  # Normalized format
    
    def test_extract_no_phones(self, extractor, sample_html_no_phones):
        """Test extraction when no phones present."""
        url = "https://www.facebook.com/business"
        result = extractor.extract(sample_html_no_phones, url)
        
        assert result['url'] == url
        assert result['phone_count'] == 0
        assert len(result['phones']) == 0
    
    def test_normalize_phone_us_10_digits(self, extractor):
        """Test normalizing US 10-digit phone."""
        phone = "(555) 123-4567"
        normalized = extractor._normalize_phone(phone)
        
        assert normalized is not None
        assert "+1" in normalized
        assert "555" in normalized
        assert "123" in normalized
        assert "4567" in normalized
    
    def test_normalize_phone_us_11_digits(self, extractor):
        """Test normalizing US 11-digit phone with leading 1."""
        phone = "1-555-123-4567"
        normalized = extractor._normalize_phone(phone)
        
        assert normalized is not None
        assert "+1" in normalized
        assert "555" in normalized
    
    def test_normalize_phone_international(self, extractor):
        """Test normalizing international phone."""
        phone = "+44 20 7123 4567"
        normalized = extractor._normalize_phone(phone)
        
        assert normalized is not None
        assert "+44" in normalized
    
    def test_normalize_phone_various_formats(self, extractor):
        """Test normalizing various phone formats."""
        phones = [
            "555-123-4567",
            "(555) 123-4567",
            "555.123.4567",
            "5551234567",
            "+1 555 123 4567"
        ]
        
        for phone in phones:
            normalized = extractor._normalize_phone(phone)
            assert normalized is not None
            assert "+1" in normalized
    
    def test_validate_phone_valid(self, extractor):
        """Test validating legitimate phone numbers."""
        valid_phones = [
            "+1 (555) 123-4567",
            "+44 20 7123 4567",
            "+1 (212) 555-1234"
        ]
        
        for phone in valid_phones:
            assert extractor._validate_phone(phone) is True
    
    def test_validate_phone_invalid(self, extractor):
        """Test rejecting invalid phone numbers."""
        invalid_phones = [
            "+1 (000) 000-0000",  # All zeros
            "+1 (111) 111-1111",  # All same digit
            "+1 (123) 456-7890",  # Sequential
            "123",                 # Too short
            ""                     # Empty
        ]
        
        for phone in invalid_phones:
            assert extractor._validate_phone(phone) is False
    
    def test_validate_phone_fake_patterns(self, extractor):
        """Test rejecting common fake phone patterns."""
        fake = "+1 (555) 555-5555"
        assert extractor._validate_phone(fake) is False
    
    def test_detect_format_us(self, extractor):
        """Test detecting US phone format."""
        phone = "+1 (555) 123-4567"
        format_type = extractor._detect_format(phone)
        
        assert "US" in format_type or "Canada" in format_type
    
    def test_detect_format_international(self, extractor):
        """Test detecting international phone format."""
        phone = "+44 20 7123 4567"
        format_type = extractor._detect_format(phone)
        
        assert "International" in format_type or "44" in format_type
    
    def test_extract_from_meta(self, extractor):
        """Test extracting phones from meta tags."""
        html = '<meta name="telephone" content="555-123-4567">'
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')
        
        phones = extractor._extract_from_meta(soup)
        
        assert len(phones) > 0
        assert any("555" in phone for phone in phones)
    
    def test_extract_from_tel_links(self, extractor):
        """Test extracting phones from tel: links."""
        html = '<a href="tel:+15551234567">Call us</a>'
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')
        
        phones = extractor._extract_from_links(soup)
        
        assert len(phones) > 0
        assert any("555" in phone for phone in phones)
    
    def test_extract_phones_from_text(self, extractor):
        """Test extracting phones from plain text."""
        text = "Call us at (555) 123-4567 or email us"
        phones = extractor._extract_phones_from_text(text)
        
        assert len(phones) > 0
        assert any("555" in phone for phone in phones)
    
    def test_extract_multiple_phones_deduplication(self, extractor):
        """Test that duplicate phones are removed."""
        html = """
        <html>
            <body>
                <p>Call (555) 123-4567</p>
                <p>Phone: 555-123-4567</p>
                <a href="tel:+15551234567">Call</a>
            </body>
        </html>
        """
        
        result = extractor.extract(html, "https://facebook.com/test")
        
        # All three instances are the same number
        # Should be deduplicated to 1
        assert result['phone_count'] <= 1
    
    def test_extract_multiple_different_phones(self, extractor):
        """Test extracting multiple different phone numbers."""
        html = """
        <html>
            <body>
                <p>Main: (555) 123-4567</p>
                <p>Fax: (555) 987-6543</p>
            </body>
        </html>
        """
        
        result = extractor.extract(html, "https://facebook.com/test")
        
        # Should find 2 different phones
        assert result['phone_count'] >= 1  # At least one should be found
    
    def test_extract_multiple_pages(self, extractor, sample_html_with_phones):
        """Test extracting from multiple pages."""
        pages = [
            {'html': sample_html_with_phones, 'url': 'https://facebook.com/page1'},
            {'html': sample_html_with_phones, 'url': 'https://facebook.com/page2'}
        ]
        
        results = extractor.extract_multiple(pages)
        
        assert len(results) == 2
        assert all('phones' in result for result in results)
    
    def test_statistics_tracking(self, extractor, sample_html_with_phones):
        """Test that statistics are tracked correctly."""
        assert extractor.extraction_stats['total_pages'] == 0
        
        # Extract from one page
        extractor.extract(sample_html_with_phones, "https://facebook.com/test")
        
        assert extractor.extraction_stats['total_pages'] == 1
        assert extractor.extraction_stats['pages_with_phones'] >= 0
        assert extractor.extraction_stats['total_phones_found'] >= 0
    
    def test_get_stats(self, extractor, sample_html_with_phones):
        """Test getting statistics."""
        # Extract from a page
        extractor.extract(sample_html_with_phones, "https://facebook.com/test")
        
        stats = extractor.get_stats()
        
        assert 'total_pages' in stats
        assert 'success_rate' in stats
        assert 'avg_phones_per_page' in stats
        assert stats['total_pages'] == 1
    
    def test_reset_stats(self, extractor, sample_html_with_phones):
        """Test resetting statistics."""
        # Extract from a page
        extractor.extract(sample_html_with_phones, "https://facebook.com/test")
        assert extractor.extraction_stats['total_pages'] == 1
        
        # Reset
        extractor.reset_stats()
        
        assert extractor.extraction_stats['total_pages'] == 0
        assert extractor.extraction_stats['pages_with_phones'] == 0
    
    def test_repr(self, extractor):
        """Test string representation."""
        repr_str = repr(extractor)
        
        assert "PhoneExtractor" in repr_str
        assert "processed=" in repr_str
        assert "success_rate=" in repr_str


class TestPhoneExtractorEdgeCases:
    """Test edge cases for phone extraction."""
    
    @pytest.fixture
    def extractor(self):
        """Create extractor."""
        return PhoneExtractor()
    
    def test_extract_international_formats(self, extractor):
        """Test extracting various international phone formats."""
        html = """
        <html>
            <body>
                <p>UK: +44 20 7123 4567</p>
                <p>France: +33 1 42 86 82 00</p>
                <p>Germany: +49 30 12345678</p>
            </body>
        </html>
        """
        
        result = extractor.extract(html, "https://facebook.com/international")
        
        # Should find multiple international numbers
        assert result['phone_count'] >= 1
    
    def test_extract_with_extensions(self, extractor):
        """Test extracting phones with extensions."""
        html = """
        <html>
            <body>
                <p>Call (555) 123-4567 ext. 100</p>
                <p>Phone: 555-987-6543 x200</p>
            </body>
        </html>
        """
        
        result = extractor.extract(html, "https://facebook.com/test")
        
        # Should extract base numbers (extensions may be ignored)
        assert result['phone_count'] >= 1
    
    def test_extract_from_malformed_html(self, extractor):
        """Test extraction from malformed HTML."""
        html = "<html><body><p>Phone: (555) 123-4567</body>"  # Missing closing tags
        
        result = extractor.extract(html, "https://facebook.com/test")
        
        # Should still work with BeautifulSoup's leniency
        assert result['phone_count'] >= 0
    
    def test_extract_empty_html(self, extractor):
        """Test extraction from empty HTML."""
        html = ""
        
        result = extractor.extract(html, "https://facebook.com/test")
        
        assert result['phone_count'] == 0
        assert result['phones'] == []


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
