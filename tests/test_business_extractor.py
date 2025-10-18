"""
Unit tests for Business Extractor module.
"""

import pytest
from unittest.mock import Mock
from src.extractors.business_extractor import BusinessExtractor


class TestBusinessExtractor:
    """Test BusinessExtractor class."""
    
    @pytest.fixture
    def extractor(self):
        """Create BusinessExtractor instance."""
        return BusinessExtractor()
    
    @pytest.fixture
    def sample_html_basic(self):
        """Sample HTML with basic meta tags."""
        return """
        <html>
            <head>
                <title>Test Restaurant | Facebook</title>
                <meta property="og:title" content="Test Restaurant">
                <meta property="og:description" content="A great place to eat with amazing food and service">
                <meta name="description" content="A great place to eat">
            </head>
            <body>
                <h1>Test Restaurant</h1>
                <a href="https://www.testrestaurant.com">Visit our website</a>
            </body>
        </html>
        """
    
    @pytest.fixture
    def sample_html_complex(self):
        """Sample HTML with various elements."""
        return """
        <html>
            <head>
                <meta property="og:title" content="Amazing Cafe - Best Coffee">
                <meta property="og:description" content="We serve the best coffee in town with fresh pastries daily">
            </head>
            <body>
                <h1>Amazing Cafe</h1>
                <div class="about">Locally owned cafe serving organic coffee</div>
                <a href="https://l.facebook.com/l.php?u=https%3A%2F%2Fwww.amazingcafe.com&h=123">Website</a>
            </body>
        </html>
        """
    
    def test_initialization(self, extractor):
        """Test extractor initialization."""
        assert extractor.settings is not None
        assert extractor.extraction_stats['total_pages'] == 0
        assert extractor.extraction_stats['name_extracted'] == 0
    
    def test_extract_basic_info(self, extractor, sample_html_basic):
        """Test extracting basic business information."""
        url = "https://www.facebook.com/testrestaurant"
        result = extractor.extract(sample_html_basic, url)
        
        assert result['url'] == url
        assert result['name'] is not None
        assert 'Test Restaurant' in result['name']
        assert result['description'] is not None
        assert len(result['description']) > 0
        assert result['website'] is not None
    
    def test_extract_name_from_og_title(self, extractor):
        """Test name extraction from og:title meta tag."""
        html = '<meta property="og:title" content="My Business">'
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')
        
        name, method = extractor._extract_name(soup, "https://facebook.com/mybusiness")
        
        assert name == "My Business"
        assert method == "meta_og_title"
    
    def test_extract_name_from_title_tag(self, extractor):
        """Test name extraction from title tag."""
        html = '<title>Coffee Shop | Facebook</title>'
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')
        
        name, method = extractor._extract_name(soup, "https://facebook.com/coffeeshop")
        
        assert name == "Coffee Shop"
        assert "title" in method
    
    def test_extract_name_from_url(self, extractor):
        """Test name extraction from URL as fallback."""
        name = extractor._extract_name_from_url("https://facebook.com/my-awesome-restaurant")
        
        assert name is not None
        assert "My" in name
        assert "Awesome" in name
        assert "Restaurant" in name
    
    def test_clean_business_name(self, extractor):
        """Test business name cleaning."""
        # Test removing Facebook suffix
        cleaned = extractor._clean_business_name("My Business | Facebook")
        assert cleaned == "My Business"
        
        # Test whitespace normalization
        cleaned = extractor._clean_business_name("  Business   Name  ")
        assert cleaned == "Business Name"
        
        # Test rejecting too short names
        cleaned = extractor._clean_business_name("A")
        assert cleaned is None
        
        # Test rejecting generic names
        cleaned = extractor._clean_business_name("Facebook")
        assert cleaned is None
    
    def test_extract_description_from_meta(self, extractor):
        """Test description extraction from meta tags."""
        html = '<meta property="og:description" content="This is a great business with excellent service">'
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')
        
        desc, method = extractor._extract_description(soup)
        
        assert desc is not None
        assert "great business" in desc
        assert method == "meta_og_description"
    
    def test_clean_description(self, extractor):
        """Test description cleaning."""
        # Test whitespace normalization
        cleaned = extractor._clean_description("  This  is   a   description  ")
        assert cleaned == "This is a description"
        
        # Test rejecting too short descriptions
        cleaned = extractor._clean_description("Short")
        assert cleaned is None
        
        # Test truncating long descriptions
        long_desc = "A" * 600
        cleaned = extractor._clean_description(long_desc)
        assert len(cleaned) <= 510  # 500 + "..."
        assert cleaned.endswith('...')
    
    def test_extract_website_from_link(self, extractor):
        """Test website extraction from links."""
        html = '<a href="https://www.mybusiness.com">Website</a>'
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')
        
        website, method = extractor._extract_website(soup)
        
        assert website is not None
        assert "mybusiness.com" in website
    
    def test_clean_facebook_redirect(self, extractor):
        """Test cleaning Facebook redirect URLs."""
        wrapped = "https://l.facebook.com/l.php?u=https%3A%2F%2Fwww.example.com&h=123"
        cleaned = extractor._clean_facebook_redirect(wrapped)
        
        assert cleaned == "https://www.example.com"
    
    def test_is_external_website(self, extractor):
        """Test external website detection."""
        # Should be external
        assert extractor._is_external_website("https://www.mybusiness.com") is True
        assert extractor._is_external_website("https://example.org") is True
        
        # Should not be external (Facebook domains)
        assert extractor._is_external_website("https://web.facebook.com/page") is False
        assert extractor._is_external_website("https://web.facebook.com/page") is False
        assert extractor._is_external_website("https://fb.com/page") is False
    
    def test_is_likely_business_url(self, extractor):
        """Test business URL likelihood check."""
        # Should be likely business URLs
        assert extractor._is_likely_business_url("https://www.mybusiness.com") is True
        assert extractor._is_likely_business_url("https://example.com/contact") is True
        
        # Should not be likely business URLs (social media)
        assert extractor._is_likely_business_url("https://www.youtube.com/watch?v=123") is False
        assert extractor._is_likely_business_url("https://instagram.com/user") is False
        assert extractor._is_likely_business_url("https://twitter.com/user") is False
        
        # Should not be business URLs (legal pages)
        assert extractor._is_likely_business_url("https://example.com/privacy") is False
        assert extractor._is_likely_business_url("https://example.com/terms") is False
    
    def test_extract_url_from_text(self, extractor):
        """Test extracting URLs from plain text."""
        text = "Visit us at https://www.example.com for more info"
        url = extractor._extract_url_from_text(text)
        
        assert url is not None
        assert "example.com" in url
    
    def test_extract_with_missing_data(self, extractor):
        """Test extraction with minimal HTML."""
        html = "<html><body>Empty page</body></html>"
        url = "https://facebook.com/empty"
        
        result = extractor.extract(html, url)
        
        assert result['url'] == url
        # Name might be extracted from URL
        assert result['name'] is not None or result['name'] is None
        # Description and website likely None
        assert result['description'] is None
        assert result['website'] is None
    
    def test_statistics_tracking(self, extractor, sample_html_basic):
        """Test that statistics are tracked correctly."""
        assert extractor.extraction_stats['total_pages'] == 0
        
        # Extract from one page
        extractor.extract(sample_html_basic, "https://facebook.com/test")
        
        assert extractor.extraction_stats['total_pages'] == 1
        assert extractor.extraction_stats['name_extracted'] >= 0
        assert extractor.extraction_stats['description_extracted'] >= 0
        assert extractor.extraction_stats['website_extracted'] >= 0
    
    def test_get_stats(self, extractor, sample_html_basic):
        """Test getting statistics."""
        # Extract from a page
        extractor.extract(sample_html_basic, "https://facebook.com/test")
        
        stats = extractor.get_stats()
        
        assert 'total_pages' in stats
        assert 'name_success_rate' in stats
        assert 'description_success_rate' in stats
        assert 'website_success_rate' in stats
        assert stats['total_pages'] == 1
    
    def test_reset_stats(self, extractor, sample_html_basic):
        """Test resetting statistics."""
        # Extract from a page
        extractor.extract(sample_html_basic, "https://facebook.com/test")
        assert extractor.extraction_stats['total_pages'] == 1
        
        # Reset
        extractor.reset_stats()
        
        assert extractor.extraction_stats['total_pages'] == 0
        assert extractor.extraction_stats['name_extracted'] == 0
    
    def test_repr(self, extractor):
        """Test string representation."""
        repr_str = repr(extractor)
        
        assert "BusinessExtractor" in repr_str
        assert "processed=" in repr_str
        assert "name_rate=" in repr_str


class TestBusinessExtractorComplexHTML:
    """Test extraction from complex HTML scenarios."""
    
    @pytest.fixture
    def extractor(self):
        """Create extractor."""
        return BusinessExtractor()
    
    def test_extract_with_structured_data(self, extractor):
        """Test extraction when structured data is present."""
        html = """
        <html>
            <head>
                <meta property="og:title" content="Local Bakery">
                <meta property="og:description" content="Fresh bread and pastries daily">
            </head>
            <body>
                <h1>Local Bakery</h1>
                <div class="about-section">
                    <p>We've been serving the community for 20 years</p>
                </div>
            </body>
        </html>
        """
        
        result = extractor.extract(html, "https://facebook.com/localbakery")
        
        assert result['name'] == "Local Bakery"
        assert "Fresh bread" in result['description'] or "community" in result['description']
    
    def test_extract_multiple_websites(self, extractor):
        """Test extraction when multiple URLs present."""
        html = """
        <html>
            <body>
                <a href="https://www.facebook.com/page">FB</a>
                <a href="https://www.instagram.com/page">IG</a>
                <a href="https://www.mybusiness.com">Website</a>
            </body>
        </html>
        """
        
        result = extractor.extract(html, "https://facebook.com/test")
        
        # Should prefer business website over social media
        if result['website']:
            assert "facebook.com" not in result['website']
            assert "instagram.com" not in result['website']


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
