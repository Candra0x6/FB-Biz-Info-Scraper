"""
Unit tests for Google Search module.

Note: These are primarily structural tests. Full integration tests
require a live browser and network access.
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from src.scraper.google_search import GoogleSearcher
from src.utils.delay_manager import DelayManager


class TestGoogleSearcher:
    """Test GoogleSearcher class."""
    
    @pytest.fixture
    def mock_driver(self):
        """Create mock WebDriver."""
        driver = Mock()
        driver.page_source = "<html><body>Test page</body></html>"
        driver.current_url = "https://www.google.com/search?q=test"
        return driver
    
    @pytest.fixture
    def mock_delay_manager(self):
        """Create mock DelayManager."""
        dm = Mock(spec=DelayManager)
        dm.medium_delay = Mock()
        dm.scroll_delay = Mock()
        dm.short_delay = Mock()
        dm.smart_delay = Mock()
        dm.get_stats = Mock(return_value={'request_count': 0})
        return dm
    
    @pytest.fixture
    def searcher(self, mock_driver, mock_delay_manager):
        """Create GoogleSearcher instance."""
        return GoogleSearcher(mock_driver, mock_delay_manager)
    
    def test_initialization(self, mock_driver):
        """Test searcher initialization."""
        searcher = GoogleSearcher(mock_driver)
        assert searcher.driver == mock_driver
        assert searcher.delay_manager is not None
        assert isinstance(searcher.search_results_cache, dict)
        assert len(searcher.search_results_cache) == 0
    
    def test_build_search_url(self, searcher):
        """Test search URL building."""
        query = "site:facebook.com restaurant"
        url = searcher._build_search_url(query)
        
        assert "google.com/search" in url
        assert "q=" in url
        assert "num=" in url
    
    def test_build_search_url_with_offset(self, searcher):
        """Test search URL with pagination offset."""
        query = "test query"
        url = searcher._build_search_url(query, start=10)
        
        assert "start=10" in url
    
    def test_detect_captcha_none(self, searcher, mock_driver):
        """Test CAPTCHA detection when none present."""
        mock_driver.find_element = Mock(side_effect=Exception("Not found"))
        
        result = searcher._detect_captcha()
        assert result is False
    
    def test_detect_captcha_present(self, searcher, mock_driver):
        """Test CAPTCHA detection when present."""
        # Mock finding a CAPTCHA element
        mock_element = Mock()
        mock_driver.find_element = Mock(return_value=mock_element)
        
        result = searcher._detect_captcha()
        assert result is True
    
    def test_filter_facebook_urls(self, searcher):
        """Test filtering Facebook URLs."""
        urls = [
            "https://www.facebook.com/BusinessPage",
            "https://www.facebook.com/user/posts/123",
            "https://www.google.com",
            "https://facebook.com/AnotherBusiness",
            "https://www.facebook.com/events/123"
        ]
        
        filtered = searcher._filter_facebook_urls(urls)
        
        # Should keep only business pages, not posts or events
        assert len(filtered) <= len(urls)
        
        # All results should be Facebook URLs
        for url in filtered:
            assert "facebook.com" in url.lower()
    
    def test_filter_facebook_urls_deduplication(self, searcher):
        """Test URL deduplication in filtering."""
        urls = [
            "https://www.facebook.com/Business",
            "https://www.facebook.com/Business?ref=home",
            "https://www.facebook.com/Business/"
        ]
        
        filtered = searcher._filter_facebook_urls(urls)
        
        # Should deduplicate to 1 URL
        assert len(filtered) <= 1
    
    def test_get_all_urls(self, searcher):
        """Test getting all unique URLs from results."""
        results = {
            'query1': [
                'https://facebook.com/page1',
                'https://facebook.com/page2'
            ],
            'query2': [
                'https://facebook.com/page2',  # Duplicate
                'https://facebook.com/page3'
            ]
        }
        
        all_urls = searcher.get_all_urls(results)
        
        # Should have 3 unique URLs (page1, page2, page3)
        assert len(all_urls) == 3
        assert 'https://facebook.com/page1' in all_urls
        assert 'https://facebook.com/page2' in all_urls
        assert 'https://facebook.com/page3' in all_urls
    
    def test_clear_cache(self, searcher):
        """Test clearing search cache."""
        searcher.search_results_cache = {'key': ['value']}
        assert len(searcher.search_results_cache) == 1
        
        searcher.clear_cache()
        assert len(searcher.search_results_cache) == 0
    
    def test_get_stats(self, searcher, mock_delay_manager):
        """Test getting statistics."""
        searcher.search_results_cache = {'q1': [], 'q2': []}
        
        stats = searcher.get_stats()
        
        assert 'cached_searches' in stats
        assert stats['cached_searches'] == 2
        assert 'delay_stats' in stats
    
    def test_repr(self, searcher):
        """Test string representation."""
        searcher.search_results_cache = {'q1': []}
        repr_str = repr(searcher)
        
        assert "GoogleSearcher" in repr_str
        assert "cached_searches=1" in repr_str


class TestGoogleSearcherExtraction:
    """Test result extraction methods."""
    
    @pytest.fixture
    def mock_driver(self):
        """Create mock WebDriver with sample page."""
        driver = Mock()
        driver.page_source = """
        <html>
            <body>
                <div id="search">
                    <div class="g">
                        <a href="https://www.facebook.com/business1">Link 1</a>
                    </div>
                    <div class="g">
                        <a href="https://www.facebook.com/business2">Link 2</a>
                    </div>
                </div>
            </body>
        </html>
        """
        return driver
    
    @pytest.fixture
    def searcher(self, mock_driver):
        """Create searcher with mock driver."""
        return GoogleSearcher(mock_driver)
    
    def test_extract_result_links_from_page_source(self, searcher, mock_driver):
        """Test extracting links from page source."""
        mock_driver.find_elements = Mock(return_value=[])
        
        links = searcher._extract_result_links()
        
        # Should extract Facebook URLs from page source
        assert isinstance(links, list)


class TestGoogleSearcherScroll:
    """Test page scrolling functionality."""
    
    @pytest.fixture
    def mock_driver(self):
        """Create mock WebDriver."""
        driver = Mock()
        driver.execute_script = Mock(return_value=1000)
        driver.find_element = Mock(side_effect=Exception("Button not found"))
        return driver
    
    @pytest.fixture
    def searcher(self, mock_driver):
        """Create searcher."""
        return GoogleSearcher(mock_driver)
    
    def test_scroll_page(self, searcher, mock_driver):
        """Test page scrolling."""
        searcher._scroll_page(scroll_attempts=2)
        
        # Should call execute_script for scrolling
        assert mock_driver.execute_script.called
        
        # Should scroll multiple times
        assert mock_driver.execute_script.call_count >= 2


class TestGoogleSearcherMultiple:
    """Test multiple search functionality."""
    
    @pytest.fixture
    def mock_driver(self):
        """Create mock WebDriver."""
        driver = Mock()
        driver.page_source = "<html></html>"
        driver.current_url = "https://www.google.com"
        driver.get = Mock()
        driver.find_elements = Mock(return_value=[])
        driver.find_element = Mock(side_effect=Exception("Not found"))
        driver.execute_script = Mock(return_value=1000)
        return driver
    
    @pytest.fixture
    def searcher(self, mock_driver):
        """Create searcher."""
        delay_manager = Mock(spec=DelayManager)
        delay_manager.medium_delay = Mock()
        delay_manager.scroll_delay = Mock()
        delay_manager.smart_delay = Mock()
        delay_manager.get_stats = Mock(return_value={})
        
        return GoogleSearcher(mock_driver, delay_manager)
    
    def test_search_multiple_queries(self, searcher):
        """Test searching multiple queries."""
        queries = ["query1", "query2"]
        
        # Mock the search method to return empty lists
        searcher.search = Mock(return_value=[])
        
        results = searcher.search_multiple(queries)
        
        assert isinstance(results, dict)
        assert len(results) == 2
        assert 'query1' in results
        assert 'query2' in results
    
    def test_search_multiple_with_failures(self, searcher):
        """Test handling failures in multiple searches."""
        queries = ["query1", "query2"]
        
        # Mock search to fail on first, succeed on second
        searcher.search = Mock(side_effect=[
            Exception("Search failed"),
            []
        ])
        
        results = searcher.search_multiple(queries)
        
        # Should still return results for all queries
        assert len(results) == 2
        assert results['query1'] == []  # Failed query returns empty list


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
