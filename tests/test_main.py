"""
Tests for Main Application Entry Point

Tests the complete workflow orchestration, CLI argument parsing,
and integration between all components.
"""

import pytest
import sys
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock, call
from io import StringIO
import argparse

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from main import (
    setup_logging,
    parse_arguments,
    load_queries,
    run_scraper,
    print_summary,
    main
)


class TestSetupLogging:
    """Test logging configuration."""
    
    def test_setup_logging_console_only(self):
        """Test console-only logging setup."""
        import logging
        
        setup_logging(verbose=False, log_file=None)
        
        logger = logging.getLogger()
        assert logger.level == logging.INFO
        assert len(logger.handlers) >= 1
    
    def test_setup_logging_verbose(self):
        """Test verbose logging setup."""
        import logging
        
        setup_logging(verbose=True, log_file=None)
        
        logger = logging.getLogger()
        assert logger.level == logging.DEBUG
    
    def test_setup_logging_with_file(self):
        """Test logging with file output."""
        import logging
        
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = Path(tmpdir) / "test.log"
            
            setup_logging(verbose=False, log_file=str(log_file))
            
            logger = logging.getLogger()
            assert len(logger.handlers) >= 2  # Console + file
            
            # Test that file was created
            assert log_file.parent.exists()


class TestParseArguments:
    """Test command line argument parsing."""
    
    def test_parse_arguments_defaults(self):
        """Test default argument values."""
        with patch('sys.argv', ['main.py']):
            args = parse_arguments()
            
            assert args.query is None
            assert args.query_file == 'config/queries.txt'
            assert args.output == 'output/facebook_businesses.xlsx'
            assert args.format == 'excel'
            assert args.append is False
            assert args.no_duplicates is True
            assert args.max_results == 20
            assert args.max_scroll == 3
            assert args.headless is False
            assert args.browser == 'chrome'
            assert args.verbose is False
    
    def test_parse_arguments_single_query(self):
        """Test single query argument."""
        with patch('sys.argv', ['main.py', '--query', 'test query']):
            args = parse_arguments()
            
            assert args.query == 'test query'
    
    def test_parse_arguments_query_file(self):
        """Test query file argument."""
        with patch('sys.argv', ['main.py', '--query-file', 'custom.txt']):
            args = parse_arguments()
            
            assert args.query_file == 'custom.txt'
    
    def test_parse_arguments_output_options(self):
        """Test output-related arguments."""
        with patch('sys.argv', [
            'main.py',
            '--output', 'results.csv',
            '--format', 'csv',
            '--append',
            '--no-style'
        ]):
            args = parse_arguments()
            
            assert args.output == 'results.csv'
            assert args.format == 'csv'
            assert args.append is True
            assert args.no_style is True
    
    def test_parse_arguments_browser_options(self):
        """Test browser-related arguments."""
        with patch('sys.argv', [
            'main.py',
            '--headless',
            '--browser', 'edge'
        ]):
            args = parse_arguments()
            
            assert args.headless is True
            assert args.browser == 'edge'
    
    def test_parse_arguments_scraping_options(self):
        """Test scraping-related arguments."""
        with patch('sys.argv', [
            'main.py',
            '--max-results', '50',
            '--max-scroll', '5',
            '--save-snapshots'
        ]):
            args = parse_arguments()
            
            assert args.max_results == 50
            assert args.max_scroll == 5
            assert args.save_snapshots is True
    
    def test_parse_arguments_logging_options(self):
        """Test logging-related arguments."""
        with patch('sys.argv', [
            'main.py',
            '--verbose',
            '--log-file', 'app.log',
            '--no-progress'
        ]):
            args = parse_arguments()
            
            assert args.verbose is True
            assert args.log_file == 'app.log'
            assert args.no_progress is True


class TestLoadQueries:
    """Test query loading functionality."""
    
    def test_load_queries_single_query(self):
        """Test loading single query from command line."""
        args = Mock()
        args.query = 'test query'
        args.query_file = 'queries.txt'
        
        queries = load_queries(args)
        
        assert queries == ['test query']
    
    def test_load_queries_from_file(self):
        """Test loading queries from file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            query_file = Path(tmpdir) / "queries.txt"
            query_file.write_text("query 1\nquery 2\nquery 3\n")
            
            args = Mock()
            args.query = None
            args.query_file = str(query_file)
            
            queries = load_queries(args)
            
            assert queries == ['query 1', 'query 2', 'query 3']
    
    def test_load_queries_skip_empty_lines(self):
        """Test that empty lines are skipped."""
        with tempfile.TemporaryDirectory() as tmpdir:
            query_file = Path(tmpdir) / "queries.txt"
            query_file.write_text("query 1\n\nquery 2\n  \nquery 3\n")
            
            args = Mock()
            args.query = None
            args.query_file = str(query_file)
            
            queries = load_queries(args)
            
            assert queries == ['query 1', 'query 2', 'query 3']
    
    def test_load_queries_skip_comments(self):
        """Test that comment lines are skipped."""
        with tempfile.TemporaryDirectory() as tmpdir:
            query_file = Path(tmpdir) / "queries.txt"
            query_file.write_text("# Comment\nquery 1\n# Another comment\nquery 2\n")
            
            args = Mock()
            args.query = None
            args.query_file = str(query_file)
            
            queries = load_queries(args)
            
            assert queries == ['query 1', 'query 2']
    
    def test_load_queries_file_not_found(self):
        """Test handling of missing query file."""
        args = Mock()
        args.query = None
        args.query_file = 'nonexistent.txt'
        
        with pytest.raises(SystemExit):
            load_queries(args)
    
    def test_load_queries_empty_file(self):
        """Test handling of empty query file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            query_file = Path(tmpdir) / "queries.txt"
            query_file.write_text("")
            
            args = Mock()
            args.query = None
            args.query_file = str(query_file)
            
            with pytest.raises(SystemExit):
                load_queries(args)


class TestRunScraper:
    """Test main scraping orchestration."""
    
    @patch('main.BrowserManager')
    @patch('main.GoogleSearcher')
    @patch('main.FacebookScraper')
    @patch('main.BusinessExtractor')
    @patch('main.PhoneExtractor')
    @patch('main.ExcelExporter')
    def test_run_scraper_success_flow(
        self,
        mock_exporter_class,
        mock_phone_class,
        mock_business_class,
        mock_fb_scraper_class,
        mock_searcher_class,
        mock_browser_class
    ):
        """Test successful scraping workflow."""
        # Setup mocks
        mock_driver = Mock()
        mock_browser = Mock()
        mock_browser.start.return_value = mock_driver
        mock_browser_class.return_value = mock_browser
        
        mock_searcher = Mock()
        mock_searcher.search.return_value = [
            'https://www.facebook.com/page1',
            'https://www.facebook.com/page2'
        ]
        mock_searcher_class.return_value = mock_searcher
        
        mock_scraper = Mock()
        mock_scraper.scrape_pages.return_value = [
            {'url': 'https://www.facebook.com/page1', 'html': '<html>1</html>', 'success': True},
            {'url': 'https://www.facebook.com/page2', 'html': '<html>2</html>', 'success': True}
        ]
        mock_scraper.pages_failed = 0
        mock_scraper.pages_blocked = 0
        mock_fb_scraper_class.return_value = mock_scraper
        
        mock_business_extractor = Mock()
        mock_business_extractor.extract.return_value = {
            'name': 'Test Business',
            'url': 'https://www.facebook.com/page1'
        }
        mock_business_extractor.extraction_stats = {
            'name_extracted': 2,
            'description_extracted': 2,
            'website_extracted': 1
        }
        mock_business_class.return_value = mock_business_extractor
        
        mock_phone_extractor = Mock()
        mock_phone_extractor.extract.return_value = {
            'phones': ['+1234567890']
        }
        mock_phone_extractor.extraction_stats = {
            'pages_with_phones': 1
        }
        mock_phone_class.return_value = mock_phone_extractor
        
        mock_exporter = Mock()
        mock_exporter.export_to_excel.return_value = {
            'success': True,
            'output_file': 'output.xlsx',
            'records_exported': 2,
            'duplicates_removed': 0,
            'file_size': 5000
        }
        mock_exporter_class.return_value = mock_exporter
        
        # Create args
        with tempfile.TemporaryDirectory() as tmpdir:
            query_file = Path(tmpdir) / "queries.txt"
            query_file.write_text("query 1\n")
            
            args = Mock()
            args.query = None
            args.query_file = str(query_file)
            args.output = 'output.xlsx'
            args.format = 'excel'
            args.append = False
            args.no_duplicates = True
            args.no_style = False
            args.max_results = 20
            args.max_scroll = 3
            args.headless = False
            args.browser = 'chrome'
            args.save_snapshots = False
            args.no_progress = True
            
            # Run scraper
            result = run_scraper(args)
            
            # Verify result
            assert result['success'] is True
            assert result['queries'] == 1
            assert result['urls_found'] == 2
            assert result['pages_scraped'] == 2
            assert result['businesses_extracted'] == 2
            assert result['records_exported'] == 2
            
            # Verify browser was started and stopped
            mock_browser.start.assert_called_once()
            mock_browser.stop.assert_called_once()
            
            # Verify search was called
            mock_searcher.search.assert_called_once()
            
            # Verify scraping was called
            mock_scraper.scrape_pages.assert_called_once()
            
            # Verify export was called
            mock_exporter.export_to_excel.assert_called_once()
    
    @patch('main.BrowserManager')
    def test_run_scraper_initialization_failure(self, mock_browser_class):
        """Test handling of initialization failure."""
        mock_browser_class.side_effect = Exception("Browser failed")
        
        with tempfile.TemporaryDirectory() as tmpdir:
            query_file = Path(tmpdir) / "queries.txt"
            query_file.write_text("query 1\n")
            
            args = Mock()
            args.query = None
            args.query_file = str(query_file)
            args.browser = 'chrome'
            args.headless = False
            
            result = run_scraper(args)
            
            assert result['success'] is False
            assert 'error' in result
    
    @patch('main.BrowserManager')
    @patch('main.GoogleSearcher')
    def test_run_scraper_no_urls_found(self, mock_searcher_class, mock_browser_class):
        """Test handling when no URLs are found."""
        mock_driver = Mock()
        mock_browser = Mock()
        mock_browser.start.return_value = mock_driver
        mock_browser_class.return_value = mock_browser
        
        mock_searcher = Mock()
        mock_searcher.search.return_value = []
        mock_searcher_class.return_value = mock_searcher
        
        with tempfile.TemporaryDirectory() as tmpdir:
            query_file = Path(tmpdir) / "queries.txt"
            query_file.write_text("query 1\n")
            
            args = Mock()
            args.query = None
            args.query_file = str(query_file)
            args.max_results = 20
            args.max_scroll = 3
            args.browser = 'chrome'
            args.headless = False
            args.no_progress = True
            
            result = run_scraper(args)
            
            assert result['success'] is False
            assert result['error'] == 'No pages found'
            mock_browser.stop.assert_called_once()


class TestPrintSummary:
    """Test summary printing."""
    
    def test_print_summary_success(self, capsys):
        """Test printing successful summary."""
        results = {
            'success': True,
            'queries': 5,
            'urls_found': 25,
            'pages_scraped': 20,
            'businesses_extracted': 18,
            'records_exported': 18,
            'output_file': 'output.xlsx'
        }
        
        print_summary(results)
        
        captured = capsys.readouterr()
        assert 'SUCCESS' in captured.out
        assert 'Queries processed: 5' in captured.out
        assert 'Facebook pages found: 25' in captured.out
        assert 'output.xlsx' in captured.out
    
    def test_print_summary_failure(self, capsys):
        """Test printing failure summary."""
        results = {
            'success': False,
            'error': 'Test error message'
        }
        
        print_summary(results)
        
        captured = capsys.readouterr()
        assert 'FAILED' in captured.out
        assert 'Test error message' in captured.out


class TestMainFunction:
    """Test main entry point."""
    
    @patch('main.run_scraper')
    @patch('main.parse_arguments')
    @patch('main.setup_logging')
    def test_main_success(self, mock_setup_logging, mock_parse_args, mock_run_scraper):
        """Test successful main execution."""
        mock_args = Mock()
        mock_args.verbose = False
        mock_args.log_file = None
        mock_parse_args.return_value = mock_args
        
        mock_run_scraper.return_value = {
            'success': True,
            'queries': 1,
            'urls_found': 5,
            'pages_scraped': 5,
            'businesses_extracted': 5,
            'records_exported': 5,
            'output_file': 'output.xlsx'
        }
        
        with pytest.raises(SystemExit) as exc_info:
            main()
        
        assert exc_info.value.code == 0
        mock_setup_logging.assert_called_once()
        mock_run_scraper.assert_called_once()
    
    @patch('main.run_scraper')
    @patch('main.parse_arguments')
    @patch('main.setup_logging')
    def test_main_failure(self, mock_setup_logging, mock_parse_args, mock_run_scraper):
        """Test failed main execution."""
        mock_args = Mock()
        mock_args.verbose = False
        mock_args.log_file = None
        mock_parse_args.return_value = mock_args
        
        mock_run_scraper.return_value = {
            'success': False,
            'error': 'Test error'
        }
        
        with pytest.raises(SystemExit) as exc_info:
            main()
        
        assert exc_info.value.code == 1


class TestIntegrationScenarios:
    """Test complete workflow scenarios."""
    
    @patch('main.BrowserManager')
    @patch('main.GoogleSearcher')
    @patch('main.FacebookScraper')
    @patch('main.BusinessExtractor')
    @patch('main.PhoneExtractor')
    @patch('main.ExcelExporter')
    def test_complete_workflow_excel_export(
        self,
        mock_exporter_class,
        mock_phone_class,
        mock_business_class,
        mock_fb_scraper_class,
        mock_searcher_class,
        mock_browser_class
    ):
        """Test complete workflow with Excel export."""
        # Setup all mocks
        mock_driver = Mock()
        mock_browser = Mock()
        mock_browser.start.return_value = mock_driver
        mock_browser_class.return_value = mock_browser
        
        mock_searcher = Mock()
        mock_searcher.search.return_value = ['https://www.facebook.com/page1']
        mock_searcher_class.return_value = mock_searcher
        
        mock_scraper = Mock()
        mock_scraper.scrape_pages.return_value = [
            {'url': 'https://www.facebook.com/page1', 'html': '<html>test</html>', 'success': True}
        ]
        mock_scraper.pages_failed = 0
        mock_scraper.pages_blocked = 0
        mock_fb_scraper_class.return_value = mock_scraper
        
        mock_business_extractor = Mock()
        mock_business_extractor.extract.return_value = {'name': 'Test'}
        mock_business_extractor.extraction_stats = {
            'name_extracted': 1,
            'description_extracted': 1,
            'website_extracted': 1
        }
        mock_business_class.return_value = mock_business_extractor
        
        mock_phone_extractor = Mock()
        mock_phone_extractor.extract.return_value = {'phones': []}
        mock_phone_extractor.extraction_stats = {'pages_with_phones': 0}
        mock_phone_class.return_value = mock_phone_extractor
        
        mock_exporter = Mock()
        mock_exporter.export_to_excel.return_value = {
            'success': True,
            'output_file': 'output.xlsx',
            'records_exported': 1,
            'duplicates_removed': 0,
            'file_size': 1000
        }
        mock_exporter_class.return_value = mock_exporter
        
        with tempfile.TemporaryDirectory() as tmpdir:
            query_file = Path(tmpdir) / "queries.txt"
            query_file.write_text("test query\n")
            
            args = Mock()
            args.query = None
            args.query_file = str(query_file)
            args.output = 'output.xlsx'
            args.format = 'excel'
            args.append = False
            args.no_duplicates = True
            args.no_style = False
            args.max_results = 20
            args.max_scroll = 3
            args.headless = True
            args.browser = 'chrome'
            args.save_snapshots = False
            args.no_progress = True
            
            result = run_scraper(args)
            
            assert result['success'] is True
            mock_exporter.export_to_excel.assert_called_once()
    
    @patch('main.BrowserManager')
    @patch('main.GoogleSearcher')
    @patch('main.FacebookScraper')
    @patch('main.BusinessExtractor')
    @patch('main.PhoneExtractor')
    @patch('main.ExcelExporter')
    def test_complete_workflow_csv_export(
        self,
        mock_exporter_class,
        mock_phone_class,
        mock_business_class,
        mock_fb_scraper_class,
        mock_searcher_class,
        mock_browser_class
    ):
        """Test complete workflow with CSV export."""
        # Setup all mocks (similar to Excel test)
        mock_driver = Mock()
        mock_browser = Mock()
        mock_browser.start.return_value = mock_driver
        mock_browser_class.return_value = mock_browser
        
        mock_searcher = Mock()
        mock_searcher.search.return_value = ['https://www.facebook.com/page1']
        mock_searcher_class.return_value = mock_searcher
        
        mock_scraper = Mock()
        mock_scraper.scrape_pages.return_value = [
            {'url': 'https://www.facebook.com/page1', 'html': '<html>test</html>', 'success': True}
        ]
        mock_scraper.pages_failed = 0
        mock_scraper.pages_blocked = 0
        mock_fb_scraper_class.return_value = mock_scraper
        
        mock_business_extractor = Mock()
        mock_business_extractor.extract.return_value = {'name': 'Test'}
        mock_business_extractor.extraction_stats = {
            'name_extracted': 1,
            'description_extracted': 1,
            'website_extracted': 1
        }
        mock_business_class.return_value = mock_business_extractor
        
        mock_phone_extractor = Mock()
        mock_phone_extractor.extract.return_value = {'phones': []}
        mock_phone_extractor.extraction_stats = {'pages_with_phones': 0}
        mock_phone_class.return_value = mock_phone_extractor
        
        mock_exporter = Mock()
        mock_exporter.export_to_csv.return_value = {
            'success': True,
            'output_file': 'output.csv',
            'records_exported': 1,
            'duplicates_removed': 0,
            'file_size': 500
        }
        mock_exporter_class.return_value = mock_exporter
        
        with tempfile.TemporaryDirectory() as tmpdir:
            query_file = Path(tmpdir) / "queries.txt"
            query_file.write_text("test query\n")
            
            args = Mock()
            args.query = None
            args.query_file = str(query_file)
            args.output = 'output.csv'
            args.format = 'csv'
            args.append = False
            args.no_duplicates = True
            args.no_style = False
            args.max_results = 20
            args.max_scroll = 3
            args.headless = True
            args.browser = 'chrome'
            args.save_snapshots = False
            args.no_progress = True
            
            result = run_scraper(args)
            
            assert result['success'] is True
            mock_exporter.export_to_csv.assert_called_once()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
