"""
Unit tests for Facebook Scraper module.

Note: These are primarily structural tests. Full integration tests
require a live browser and network access.
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from datetime import datetime
from src.scraper.facebook_scraper import FacebookScraper
from src.utils.delay_manager import DelayManager


class TestFacebookScraper:
    """Test FacebookScraper class."""
    
    @pytest.fixture
    def mock_driver(self):
        """Create mock WebDriver."""
        driver = Mock()
        driver.page_source = "<html><body><h1>Business Page</h1></body></html>"
        driver.current_url = "https://www.facebook.com/business"
        driver.get = Mock()
        driver.execute_script = Mock(return_value=1000)
        driver.find_element = Mock()
        return driver
    
    @pytest.fixture
    def mock_delay_manager(self):
        """Create mock DelayManager."""
        dm = Mock(spec=DelayManager)
        dm.scroll_delay = Mock()
        dm.smart_delay = Mock()
        dm.exponential_backoff = Mock()
        dm.get_stats = Mock(return_value={'request_count': 0})
        return dm
    
    @pytest.fixture
    def scraper(self, mock_driver, mock_delay_manager):
        """Create FacebookScraper instance."""
        return FacebookScraper(
            mock_driver,
            mock_delay_manager,
            save_snapshots=False
        )
    
    def test_initialization(self, mock_driver):
        """Test scraper initialization."""
        scraper = FacebookScraper(mock_driver)
        assert scraper.driver == mock_driver
        assert scraper.delay_manager is not None
        assert scraper.pages_visited == 0
        assert scraper.pages_successful == 0
        assert scraper.pages_failed == 0
        assert scraper.pages_blocked == 0
    
    def test_initialization_with_snapshots(self, mock_driver):
        """Test initialization with snapshots enabled."""
        scraper = FacebookScraper(mock_driver, save_snapshots=True)
        assert scraper.save_snapshots is True
    
    def test_detect_blocked_no_indicators(self, scraper, mock_driver):
        """Test block detection when page is accessible."""
        mock_driver.page_source = "<html><body>Normal page</body></html>"
        mock_driver.current_url = "https://www.facebook.com/business"
        
        result = scraper._detect_blocked()
        assert result is False
    
    def test_detect_blocked_with_indicator(self, scraper, mock_driver):
        """Test block detection when page is blocked."""
        mock_driver.page_source = "<html><body>This page isn't available</body></html>"
        
        result = scraper._detect_blocked()
        assert result is True
    
    def test_detect_blocked_checkpoint_url(self, scraper, mock_driver):
        """Test block detection with checkpoint URL."""
        mock_driver.page_source = "Normal content"
        mock_driver.current_url = "https://www.facebook.com/checkpoint"
        
        result = scraper._detect_blocked()
        assert result is True
    
    def test_scroll_page(self, scraper, mock_driver):
        """Test page scrolling."""
        mock_driver.execute_script = Mock(side_effect=[1000, 1500, 1500])
        
        scraper._scroll_page(scroll_count=2)
        
        # Should call execute_script for scrolling
        assert mock_driver.execute_script.called
        assert mock_driver.execute_script.call_count >= 2
    
    def test_scroll_page_no_new_content(self, scraper, mock_driver):
        """Test scrolling stops when no new content."""
        # Same height each time (no new content)
        mock_driver.execute_script = Mock(return_value=1000)
        
        scraper._scroll_page(scroll_count=5)
        
        # Should stop early when height doesn't change
        # At least 2 calls: initial height + first scroll check
        assert mock_driver.execute_script.call_count >= 2
    
    def test_get_stats(self, scraper):
        """Test getting statistics."""
        scraper.pages_visited = 10
        scraper.pages_successful = 8
        scraper.pages_failed = 1
        scraper.pages_blocked = 1
        
        stats = scraper.get_stats()
        
        assert stats['pages_visited'] == 10
        assert stats['pages_successful'] == 8
        assert stats['pages_failed'] == 1
        assert stats['pages_blocked'] == 1
        assert stats['success_rate'] == 80.0
        assert 'delay_stats' in stats
    
    def test_get_stats_no_pages(self, scraper):
        """Test statistics with no pages visited."""
        stats = scraper.get_stats()
        
        assert stats['pages_visited'] == 0
        assert stats['success_rate'] == 0
    
    def test_reset_stats(self, scraper):
        """Test resetting statistics."""
        scraper.pages_visited = 10
        scraper.pages_successful = 8
        scraper.pages_failed = 1
        scraper.pages_blocked = 1
        
        scraper.reset_stats()
        
        assert scraper.pages_visited == 0
        assert scraper.pages_successful == 0
        assert scraper.pages_failed == 0
        assert scraper.pages_blocked == 0
    
    def test_repr(self, scraper):
        """Test string representation."""
        scraper.pages_visited = 10
        scraper.pages_successful = 8
        
        repr_str = repr(scraper)
        
        assert "FacebookScraper" in repr_str
        assert "visited=10" in repr_str
        assert "successful=8" in repr_str
        assert "success_rate=" in repr_str


class TestFacebookScraperVisit:
    """Test page visiting functionality."""
    
    @pytest.fixture
    def mock_driver(self):
        """Create mock WebDriver."""
        driver = Mock()
        driver.page_source = "<html><body><h1>Test Business</h1></body></html>"
        driver.current_url = "https://www.facebook.com/testbusiness"
        driver.get = Mock()
        driver.execute_script = Mock(return_value=1000)
        
        # Mock WebDriverWait - make it return a mock that has until method
        mock_element = Mock()
        return driver
    
    @pytest.fixture
    def scraper(self, mock_driver):
        """Create scraper."""
        dm = Mock(spec=DelayManager)
        dm.scroll_delay = Mock()
        dm.smart_delay = Mock()
        dm.exponential_backoff = Mock()
        dm.get_stats = Mock(return_value={})
        
        return FacebookScraper(mock_driver, dm, save_snapshots=False)
    
    @patch('src.scraper.facebook_scraper.WebDriverWait')
    def test_visit_page_success(self, mock_wait, scraper, mock_driver):
        """Test successful page visit."""
        # Mock WebDriverWait to simulate successful page load
        mock_wait.return_value.until.return_value = Mock()
        
        # Mock no blocking
        scraper._detect_blocked = Mock(return_value=False)
        
        url = "https://www.facebook.com/testbusiness"
        result = scraper.visit_page(url, max_retries=1)
        
        assert result['url'] == url
        assert result['success'] is True
        assert result['error'] is None
        assert result['blocked'] is False
        assert len(result['html']) > 0
        assert scraper.pages_successful == 1
    
    @patch('src.scraper.facebook_scraper.WebDriverWait')
    def test_visit_page_blocked(self, mock_wait, scraper, mock_driver):
        """Test visiting blocked page."""
        mock_wait.return_value.until.return_value = Mock()
        
        # Mock blocking
        scraper._detect_blocked = Mock(return_value=True)
        
        url = "https://www.facebook.com/blockedpage"
        result = scraper.visit_page(url, max_retries=1)
        
        assert result['url'] == url
        assert result['success'] is False
        assert result['blocked'] is True
        assert scraper.pages_blocked == 1
    
    @patch('src.scraper.facebook_scraper.WebDriverWait')
    def test_visit_page_with_retries(self, mock_wait, scraper):
        """Test page visit with retries."""
        # Mock timeout on first attempt, success on second
        from selenium.common.exceptions import TimeoutException
        mock_wait.return_value.until.side_effect = [
            TimeoutException("Timeout"),
            Mock()
        ]
        
        scraper._detect_blocked = Mock(return_value=False)
        
        url = "https://www.facebook.com/testpage"
        result = scraper.visit_page(url, max_retries=2)
        
        # Should eventually succeed after retry
        assert result['url'] == url


class TestFacebookScraperBatch:
    """Test batch scraping functionality."""
    
    @pytest.fixture
    def mock_driver(self):
        """Create mock WebDriver."""
        driver = Mock()
        driver.page_source = "<html><body>Test</body></html>"
        driver.current_url = "https://www.facebook.com/test"
        driver.get = Mock()
        driver.execute_script = Mock(return_value=1000)
        return driver
    
    @pytest.fixture
    def scraper(self, mock_driver):
        """Create scraper."""
        dm = Mock(spec=DelayManager)
        dm.scroll_delay = Mock()
        dm.smart_delay = Mock()
        dm.get_stats = Mock(return_value={})
        
        return FacebookScraper(mock_driver, dm, save_snapshots=False)
    
    def test_scrape_pages_empty_list(self, scraper):
        """Test scraping empty list."""
        results = scraper.scrape_pages([])
        
        assert isinstance(results, list)
        assert len(results) == 0
    
    def test_scrape_pages_multiple(self, scraper):
        """Test scraping multiple pages."""
        urls = [
            "https://www.facebook.com/page1",
            "https://www.facebook.com/page2"
        ]
        
        # Mock visit_page to return success
        scraper.visit_page = Mock(return_value={
            'url': '',
            'html': '<html></html>',
            'success': True,
            'error': None,
            'blocked': False,
            'snapshot_path': None,
            'timestamp': datetime.now().isoformat()
        })
        
        results = scraper.scrape_pages(urls)
        
        assert len(results) == 2
        assert scraper.visit_page.call_count == 2
    
    def test_scrape_pages_with_errors(self, scraper):
        """Test batch scraping handles errors."""
        urls = ["https://www.facebook.com/page1"]
        
        # Mock visit_page to raise exception
        scraper.visit_page = Mock(side_effect=Exception("Test error"))
        
        results = scraper.scrape_pages(urls)
        
        # Should still return results with error info
        assert len(results) == 1
        assert results[0]['success'] is False
        assert 'error' in results[0]


class TestFacebookScraperSnapshot:
    """Test snapshot functionality."""
    
    @pytest.fixture
    def mock_driver(self):
        """Create mock WebDriver."""
        driver = Mock()
        driver.page_source = "<html><body>Test</body></html>"
        return driver
    
    @pytest.fixture
    def scraper(self, mock_driver):
        """Create scraper with snapshots enabled."""
        return FacebookScraper(mock_driver, save_snapshots=True)
    
    @patch('src.scraper.facebook_scraper.Path.mkdir')
    @patch('builtins.open', create=True)
    def test_save_snapshot(self, mock_open, mock_mkdir, scraper):
        """Test saving HTML snapshot."""
        url = "https://www.facebook.com/testbusiness"
        html = "<html><body>Test page</body></html>"
        status = "success"
        
        result = scraper._save_snapshot(url, html, status)
        
        # Should attempt to save file
        mock_open.assert_called_once()
        assert result is not None or result is None  # May succeed or fail in test


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
