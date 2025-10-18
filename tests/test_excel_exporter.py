"""
Unit tests for Excel Exporter module.
"""

import pytest
import pandas as pd
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from src.export.excel_exporter import ExcelExporter


class TestExcelExporter:
    """Test ExcelExporter class."""
    
    @pytest.fixture
    def exporter(self):
        """Create ExcelExporter instance."""
        return ExcelExporter()
    
    @pytest.fixture
    def sample_data(self):
        """Sample business data."""
        return [
            {
                'name': 'Restaurant A',
                'url': 'https://facebook.com/restaurantA',
                'phones': ['+1 (555) 123-4567'],
                'website': 'https://www.restauranta.com',
                'description': 'Great food and service',
                'extraction_method': 'meta_tags',
                'timestamp': '2025-10-17T10:00:00'
            },
            {
                'name': 'Cafe B',
                'url': 'https://facebook.com/cafeB',
                'phones': ['+1 (555) 987-6543', '+1 (555) 111-2222'],
                'website': 'https://www.cafeb.com',
                'description': 'Best coffee in town',
                'extraction_method': 'selectors',
                'timestamp': '2025-10-17T10:05:00'
            }
        ]
    
    @pytest.fixture
    def temp_output_dir(self, tmp_path):
        """Create temporary output directory."""
        output_dir = tmp_path / "exports"
        output_dir.mkdir()
        return output_dir
    
    def test_initialization(self, exporter):
        """Test exporter initialization."""
        assert exporter.settings is not None
        assert exporter.export_stats['total_exports'] == 0
        assert exporter.export_stats['total_records'] == 0
    
    def test_prepare_dataframe(self, exporter, sample_data):
        """Test preparing DataFrame from data."""
        df = exporter._prepare_dataframe(sample_data)
        
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 2
        assert 'name' in df.columns
        assert 'url' in df.columns
        assert 'phones' in df.columns
        assert 'website' in df.columns
        assert 'description' in df.columns
    
    def test_prepare_dataframe_phones_list(self, exporter):
        """Test handling phone numbers as list."""
        data = [{
            'name': 'Test',
            'url': 'https://facebook.com/test',
            'phones': ['+1 (555) 123-4567', '+1 (555) 987-6543']
        }]
        
        df = exporter._prepare_dataframe(data)
        
        # Phones should be joined with comma
        assert '+1 (555) 123-4567' in df.iloc[0]['phones']
        assert ', ' in df.iloc[0]['phones']
    
    def test_prepare_dataframe_empty_phones(self, exporter):
        """Test handling empty phone numbers."""
        data = [{
            'name': 'Test',
            'url': 'https://facebook.com/test',
            'phones': []
        }]
        
        df = exporter._prepare_dataframe(data)
        
        assert df.iloc[0]['phones'] == ''
    
    def test_clean_dataframe(self, exporter):
        """Test DataFrame cleaning."""
        df = pd.DataFrame([
            {'name': 'Test', 'url': 'https://facebook.com/test', 'phones': ''},
            {'name': '', 'url': '', 'phones': ''},  # Empty row
            {'name': '  Spaced  ', 'url': '  url  ', 'phones': ''}
        ])
        
        cleaned = exporter._clean_dataframe(df)
        
        # Empty row should be removed
        assert len(cleaned) == 2
        
        # Whitespace should be stripped
        assert cleaned.iloc[1]['name'] == 'Spaced'
    
    def test_remove_duplicates_by_url(self, exporter):
        """Test removing duplicates based on URL."""
        df = pd.DataFrame([
            {'name': 'Test1', 'url': 'https://facebook.com/same'},
            {'name': 'Test2', 'url': 'https://facebook.com/same'},  # Duplicate URL
            {'name': 'Test3', 'url': 'https://facebook.com/different'}
        ])
        
        deduplicated = exporter._remove_duplicates(df)
        
        # Should keep only first occurrence of duplicate URL
        assert len(deduplicated) == 2
    
    def test_remove_duplicates_by_name(self, exporter):
        """Test removing duplicates by name when URL is empty."""
        df = pd.DataFrame([
            {'name': 'SameName', 'url': ''},
            {'name': 'SameName', 'url': ''},  # Duplicate name
            {'name': 'DifferentName', 'url': ''}
        ])
        
        deduplicated = exporter._remove_duplicates(df)
        
        # Should keep only first occurrence of duplicate name
        assert len(deduplicated) == 2
    
    def test_export_to_excel(self, exporter, sample_data, temp_output_dir):
        """Test exporting to Excel file."""
        output_file = temp_output_dir / "test.xlsx"
        
        result = exporter.export_to_excel(sample_data, str(output_file))
        
        assert result['success'] is True
        assert result['records_exported'] == 2
        assert Path(output_file).exists()
        
        # Verify statistics updated
        assert exporter.export_stats['total_exports'] == 1
        assert exporter.export_stats['total_records'] == 2
    
    def test_export_to_excel_empty_data(self, exporter, temp_output_dir):
        """Test exporting empty data."""
        output_file = temp_output_dir / "empty.xlsx"
        
        result = exporter.export_to_excel([], str(output_file))
        
        assert result['success'] is False
        assert 'error' in result
        assert result['records_exported'] == 0
    
    def test_export_to_excel_append_mode(self, exporter, sample_data, temp_output_dir):
        """Test appending to existing Excel file."""
        output_file = temp_output_dir / "append.xlsx"
        
        # First export
        exporter.export_to_excel(sample_data[:1], str(output_file))
        
        # Append more data
        result = exporter.export_to_excel(sample_data[1:], str(output_file), append=True)
        
        assert result['success'] is True
        
        # Read back and verify
        df = pd.read_excel(output_file)
        assert len(df) == 2
    
    def test_export_to_csv(self, exporter, sample_data, temp_output_dir):
        """Test exporting to CSV file."""
        output_file = temp_output_dir / "test.csv"
        
        result = exporter.export_to_csv(sample_data, str(output_file))
        
        assert result['success'] is True
        assert result['records_exported'] == 2
        assert Path(output_file).exists()
    
    def test_export_to_csv_append_mode(self, exporter, sample_data, temp_output_dir):
        """Test appending to existing CSV file."""
        output_file = temp_output_dir / "append.csv"
        
        # First export
        exporter.export_to_csv(sample_data[:1], str(output_file))
        
        # Append more data
        result = exporter.export_to_csv(sample_data[1:], str(output_file), append=True)
        
        assert result['success'] is True
        
        # Read back and verify
        df = pd.read_csv(output_file)
        assert len(df) == 2
    
    def test_export_with_duplicates_removal(self, exporter, temp_output_dir):
        """Test duplicate removal during export."""
        data = [
            {'name': 'Test', 'url': 'https://facebook.com/test'},
            {'name': 'Test', 'url': 'https://facebook.com/test'},  # Duplicate
            {'name': 'Different', 'url': 'https://facebook.com/different'}
        ]
        
        output_file = temp_output_dir / "dedup.xlsx"
        result = exporter.export_to_excel(data, str(output_file), remove_duplicates=True)
        
        assert result['success'] is True
        assert result['records_exported'] == 2  # One duplicate removed
        assert result['duplicates_removed'] == 1
    
    def test_export_batch(self, exporter, temp_output_dir):
        """Test batch export."""
        # Generate test data
        data = [
            {'name': f'Business {i}', 'url': f'https://facebook.com/biz{i}'}
            for i in range(25)
        ]
        
        result = exporter.export_batch(
            data,
            str(temp_output_dir),
            base_filename="batch_test",
            batch_size=10,
            format="excel"
        )
        
        assert result['success'] is True
        assert result['total_files'] == 3  # 25 records / 10 per batch = 3 files
        assert result['total_records'] == 25
        
        # Verify files exist
        for file_path in result['files_created']:
            assert Path(file_path).exists()
    
    def test_export_batch_csv(self, exporter, temp_output_dir):
        """Test batch export to CSV."""
        data = [
            {'name': f'Business {i}', 'url': f'https://facebook.com/biz{i}'}
            for i in range(15)
        ]
        
        result = exporter.export_batch(
            data,
            str(temp_output_dir),
            batch_size=10,
            format="csv"
        )
        
        assert result['success'] is True
        assert result['total_files'] == 2  # 15 / 10 = 2 files
        
        # Verify CSV files
        for file_path in result['files_created']:
            assert file_path.endswith('.csv')
    
    def test_get_stats(self, exporter, sample_data, temp_output_dir):
        """Test getting statistics."""
        output_file = temp_output_dir / "stats.xlsx"
        
        exporter.export_to_excel(sample_data, str(output_file))
        
        stats = exporter.get_stats()
        
        assert stats['total_exports'] == 1
        assert stats['total_records'] == 2
        assert stats['files_created'] == 1
    
    def test_reset_stats(self, exporter, sample_data, temp_output_dir):
        """Test resetting statistics."""
        output_file = temp_output_dir / "reset.xlsx"
        
        exporter.export_to_excel(sample_data, str(output_file))
        assert exporter.export_stats['total_exports'] == 1
        
        exporter.reset_stats()
        
        assert exporter.export_stats['total_exports'] == 0
        assert exporter.export_stats['total_records'] == 0
    
    def test_repr(self, exporter):
        """Test string representation."""
        repr_str = repr(exporter)
        
        assert "ExcelExporter" in repr_str
        assert "exports=" in repr_str
        assert "records=" in repr_str


class TestExcelStyling:
    """Test Excel styling functionality."""
    
    @pytest.fixture
    def exporter(self):
        """Create exporter."""
        return ExcelExporter()
    
    @pytest.fixture
    def sample_data(self):
        """Sample data for styling tests."""
        return [
            {'name': 'Test', 'url': 'https://facebook.com/test', 'phones': '+1 (555) 123-4567'}
        ]
    
    def test_export_with_styling(self, exporter, sample_data, tmp_path):
        """Test export with styling enabled."""
        output_file = tmp_path / "styled.xlsx"
        
        result = exporter.export_to_excel(sample_data, str(output_file), style=True)
        
        assert result['success'] is True
        assert Path(output_file).exists()
    
    def test_export_without_styling(self, exporter, sample_data, tmp_path):
        """Test export without styling."""
        output_file = tmp_path / "unstyled.xlsx"
        
        result = exporter.export_to_excel(sample_data, str(output_file), style=False)
        
        assert result['success'] is True
        assert Path(output_file).exists()
    
    @patch('src.export.excel_exporter.load_workbook')
    def test_apply_excel_styling(self, mock_load_wb, exporter):
        """Test styling application."""
        # Mock workbook
        mock_wb = MagicMock()
        mock_ws = MagicMock()
        mock_wb.active = mock_ws
        mock_load_wb.return_value = mock_wb
        
        # Mock cells
        mock_ws.__getitem__ = MagicMock(return_value=[MagicMock(), MagicMock()])
        mock_ws.iter_rows = MagicMock(return_value=[])
        mock_ws.columns = []
        
        # Should not raise exception
        exporter._apply_excel_styling("test.xlsx")
        
        mock_wb.save.assert_called_once()


class TestExcelExporterEdgeCases:
    """Test edge cases for Excel exporter."""
    
    @pytest.fixture
    def exporter(self):
        """Create exporter."""
        return ExcelExporter()
    
    def test_export_with_missing_fields(self, exporter, tmp_path):
        """Test export with missing fields."""
        data = [
            {'name': 'Test1'},  # Missing fields
            {'url': 'https://facebook.com/test2'},  # Missing name
        ]
        
        output_file = tmp_path / "missing.xlsx"
        result = exporter.export_to_excel(data, str(output_file))
        
        assert result['success'] is True
        
        # Verify data was exported
        df = pd.read_excel(output_file)
        assert len(df) >= 1  # At least one valid row
    
    def test_export_with_special_characters(self, exporter, tmp_path):
        """Test export with special characters."""
        data = [
            {
                'name': 'Café Résumé',
                'url': 'https://facebook.com/cafe',
                'description': 'Special chars: é, ñ, ü, €, ©'
            }
        ]
        
        output_file = tmp_path / "special.xlsx"
        result = exporter.export_to_excel(data, str(output_file))
        
        assert result['success'] is True
    
    def test_export_with_long_text(self, exporter, tmp_path):
        """Test export with very long text."""
        data = [
            {
                'name': 'Test',
                'url': 'https://facebook.com/test',
                'description': 'A' * 1000  # Very long description
            }
        ]
        
        output_file = tmp_path / "long.xlsx"
        result = exporter.export_to_excel(data, str(output_file))
        
        assert result['success'] is True
    
    def test_export_creates_directory(self, exporter, tmp_path):
        """Test that export creates output directory if needed."""
        output_file = tmp_path / "new_dir" / "subdir" / "test.xlsx"
        data = [{'name': 'Test', 'url': 'https://facebook.com/test'}]
        
        result = exporter.export_to_excel(data, str(output_file))
        
        assert result['success'] is True
        assert Path(output_file).exists()
        assert Path(output_file).parent.exists()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
