"""
Excel/CSV exporter for business data.

Exports scraped business information to Excel files with professional
formatting, or CSV for simpler data transfer.
"""

import logging
from typing import List, Dict, Optional, Set
from pathlib import Path
from datetime import datetime
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from config.settings import Settings

# Configure logging
logger = logging.getLogger(__name__)


class ExcelExporter:
    """
    Export business data to Excel or CSV files.
    
    Features:
    - Professional Excel formatting
    - Auto-width columns
    - Header styling
    - Data validation
    - Incremental saving (append to existing files)
    - Duplicate detection and removal
    - CSV export option
    
    Attributes:
        settings: Application settings
        export_stats: Statistics on exports performed
    """
    
    def __init__(self, settings: Optional[Settings] = None):
        """
        Initialize the Excel exporter.
        
        Args:
            settings: Application settings (uses defaults if None)
        """
        self.settings = settings or Settings()
        self.export_stats = {
            'total_exports': 0,
            'total_records': 0,
            'duplicates_removed': 0,
            'files_created': 0,
            'files_updated': 0
        }
    
    def export_to_excel(
        self,
        data: List[Dict],
        output_file: str,
        append: bool = False,
        remove_duplicates: bool = True,
        style: bool = True
    ) -> Dict[str, any]:
        """
        Export business data to Excel file.
        
        Args:
            data: List of business data dictionaries
            output_file: Path to output Excel file (.xlsx)
            append: If True, append to existing file
            remove_duplicates: If True, remove duplicate entries
            style: If True, apply professional styling
        
        Returns:
            Dictionary with export results and statistics
        """
        if not data:
            logger.warning("No data to export")
            return {
                'success': False,
                'error': 'No data provided',
                'records_exported': 0
            }
        
        try:
            # Convert to DataFrame
            df = self._prepare_dataframe(data)
            
            # Ensure output directory exists
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Handle append mode
            if append and output_path.exists():
                existing_df = pd.read_excel(output_file)
                df = pd.concat([existing_df, df], ignore_index=True)
                logger.info(f"Appending to existing file: {output_file}")
                self.export_stats['files_updated'] += 1
            else:
                logger.info(f"Creating new file: {output_file}")
                self.export_stats['files_created'] += 1
            
            # Remove duplicates if requested
            duplicates_removed = 0
            if remove_duplicates:
                original_count = len(df)
                df = self._remove_duplicates(df)
                duplicates_removed = original_count - len(df)
                if duplicates_removed > 0:
                    logger.info(f"Removed {duplicates_removed} duplicate records")
                    self.export_stats['duplicates_removed'] += duplicates_removed
            
            # Export to Excel
            df.to_excel(output_file, index=False, engine='openpyxl')
            
            # Apply styling if requested
            if style:
                self._apply_excel_styling(output_file)
            
            # Update statistics
            self.export_stats['total_exports'] += 1
            self.export_stats['total_records'] += len(df)
            
            logger.info(f"Successfully exported {len(df)} records to {output_file}")
            
            return {
                'success': True,
                'output_file': str(output_path.absolute()),
                'records_exported': len(df),
                'duplicates_removed': duplicates_removed,
                'file_size': output_path.stat().st_size if output_path.exists() else 0
            }
            
        except Exception as e:
            logger.error(f"Failed to export to Excel: {e}")
            return {
                'success': False,
                'error': str(e),
                'records_exported': 0
            }
    
    def export_to_csv(
        self,
        data: List[Dict],
        output_file: str,
        append: bool = False,
        remove_duplicates: bool = True
    ) -> Dict[str, any]:
        """
        Export business data to CSV file.
        
        Args:
            data: List of business data dictionaries
            output_file: Path to output CSV file (.csv)
            append: If True, append to existing file
            remove_duplicates: If True, remove duplicate entries
        
        Returns:
            Dictionary with export results and statistics
        """
        if not data:
            logger.warning("No data to export")
            return {
                'success': False,
                'error': 'No data provided',
                'records_exported': 0
            }
        
        try:
            # Convert to DataFrame
            df = self._prepare_dataframe(data)
            
            # Ensure output directory exists
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Handle append mode
            if append and output_path.exists():
                existing_df = pd.read_csv(output_file)
                df = pd.concat([existing_df, df], ignore_index=True)
                logger.info(f"Appending to existing file: {output_file}")
                self.export_stats['files_updated'] += 1
            else:
                logger.info(f"Creating new file: {output_file}")
                self.export_stats['files_created'] += 1
            
            # Remove duplicates if requested
            duplicates_removed = 0
            if remove_duplicates:
                original_count = len(df)
                df = self._remove_duplicates(df)
                duplicates_removed = original_count - len(df)
                if duplicates_removed > 0:
                    logger.info(f"Removed {duplicates_removed} duplicate records")
                    self.export_stats['duplicates_removed'] += duplicates_removed
            
            # Export to CSV
            df.to_csv(output_file, index=False, encoding='utf-8-sig')
            
            # Update statistics
            self.export_stats['total_exports'] += 1
            self.export_stats['total_records'] += len(df)
            
            logger.info(f"Successfully exported {len(df)} records to {output_file}")
            
            return {
                'success': True,
                'output_file': str(output_path.absolute()),
                'records_exported': len(df),
                'duplicates_removed': duplicates_removed,
                'file_size': output_path.stat().st_size if output_path.exists() else 0
            }
            
        except Exception as e:
            logger.error(f"Failed to export to CSV: {e}")
            return {
                'success': False,
                'error': str(e),
                'records_exported': 0
            }
    
    def _prepare_dataframe(self, data: List[Dict]) -> pd.DataFrame:
        """
        Prepare data for export by converting to DataFrame and cleaning.
        
        Args:
            data: List of business data dictionaries
        
        Returns:
            Cleaned pandas DataFrame
        """
        # Define column order
        columns = [
            'Business Name',
            'Phone',
            'Website',
            'Email',
            'Description',
            'URL',
            'Timestamp'
        ]
        
        # Prepare records
        records = []
        for item in data:
            record = {}
            
            # Handle both old and new data formats
            # New format: business_name, phone, categories, website, email, url
            # Old format: name, phones, website, description, etc.
            
            # Business Name
            record['Business Name'] = (
                item.get('business_name') or 
                item.get('name') or 
                ''
            )
            
            # URL
            record['URL'] = item.get('url', '')
            
            # Phone (handle both 'phone' and 'phones')
            phone = item.get('phone', '')
            if not phone:
                phones = item.get('phones', [])
                if isinstance(phones, list):
                    phone = ', '.join(phones) if phones else ''
                else:
                    phone = str(phones) if phones else ''
            record['Phone'] = phone
            
            # Website
            record['Website'] = item.get('website', '')
            
            # Email
            record['Email'] = item.get('email', '')
            
            # Description (previously Categories)
            record['Description'] = (
                item.get('categories') or 
                item.get('description') or 
                ''
            )
            
            # Add timestamp if not present
            timestamp = item.get('timestamp')
            if timestamp:
                record['Timestamp'] = timestamp
            else:
                record['Timestamp'] = datetime.now().isoformat()
            
            records.append(record)
        
        # Create DataFrame
        df = pd.DataFrame(records, columns=columns)
        
        # Clean data
        df = self._clean_dataframe(df)
        
        return df
    
    def _clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean DataFrame by removing empty rows and normalizing data.
        
        Args:
            df: DataFrame to clean
        
        Returns:
            Cleaned DataFrame
        """
        # Remove rows where both Business Name and URL are empty
        if 'Business Name' in df.columns and 'URL' in df.columns:
            df = df[~((df['Business Name'].isna() | (df['Business Name'] == '')) & 
                      (df['URL'].isna() | (df['URL'] == '')))]
        
        # Fill NaN values with empty strings
        df = df.fillna('')
        
        # Strip whitespace from string columns
        for col in df.columns:
            if df[col].dtype == 'object':  # String columns
                df[col] = df[col].astype(str).str.strip()
        
        # Sort by Business Name (case-insensitive)
        if 'Business Name' in df.columns and not df.empty:
            df = df.sort_values('Business Name', key=lambda x: x.str.lower(), ignore_index=True)
        
        return df
    
    def _remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Remove duplicate records based on URL and Business Name.
        
        Args:
            df: DataFrame with potential duplicates
        
        Returns:
            DataFrame with duplicates removed
        """
        # Remove exact duplicates
        df = df.drop_duplicates()
        
        # Remove duplicates based on URL (primary key)
        if 'URL' in df.columns:
            df = df.drop_duplicates(subset=['URL'], keep='first')
        
        # Remove duplicates based on Business Name (if URL is empty)
        if 'Business Name' in df.columns and 'URL' in df.columns:
            # Only consider name duplicates where URL is empty
            mask = df['URL'] == ''
            if mask.any():
                df_with_url = df[~mask]
                df_without_url = df[mask]
                df_without_url = df_without_url.drop_duplicates(subset=['Business Name'], keep='first')
                df = pd.concat([df_with_url, df_without_url], ignore_index=True)
        
        return df
    
    def _apply_excel_styling(self, file_path: str) -> None:
        """
        Apply professional styling to Excel file.
        
        Args:
            file_path: Path to Excel file
        """
        try:
            # Load workbook
            wb = load_workbook(file_path)
            ws = wb.active
            
            # Define styles
            header_font = Font(bold=True, size=12, color="FFFFFF")
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            
            cell_alignment = Alignment(vertical="top", wrap_text=True)
            thin_border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )
            
            # Style header row
            for cell in ws[1]:
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border
            
            # Style data cells
            for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
                for cell in row:
                    cell.alignment = cell_alignment
                    cell.border = thin_border
            
            # Auto-adjust column widths
            self._auto_adjust_columns(ws)
            
            # Freeze header row
            ws.freeze_panes = "A2"
            
            # Save workbook
            wb.save(file_path)
            logger.debug(f"Applied styling to {file_path}")
            
        except Exception as e:
            logger.warning(f"Failed to apply styling: {e}")
    
    def _auto_adjust_columns(self, worksheet) -> None:
        """
        Auto-adjust column widths based on content.
        
        Args:
            worksheet: openpyxl worksheet
        """
        try:
            for column in worksheet.columns:
                max_length = 0
                column_letter = get_column_letter(column[0].column)
                
                for cell in column:
                    try:
                        if cell.value:
                            # Calculate length
                            cell_length = len(str(cell.value))
                            if cell_length > max_length:
                                max_length = cell_length
                    except:
                        pass
                
                # Set column width with limits
                adjusted_width = min(max(max_length + 2, 10), 80)
                worksheet.column_dimensions[column_letter].width = adjusted_width
                
        except Exception as e:
            logger.warning(f"Failed to auto-adjust columns: {e}")
    
    def export_batch(
        self,
        data: List[Dict],
        output_dir: str,
        base_filename: str = "facebook_businesses",  # Base name for batch files (query-based name recommended)
        batch_size: int = 100,
        format: str = "excel"
    ) -> Dict[str, any]:
        """
        Export data in batches (multiple files).
        
        Useful for large datasets that should be split into multiple files.
        
        Args:
            data: List of business data dictionaries
            output_dir: Directory to save files
            base_filename: Base name for output files (without extension)
            batch_size: Number of records per file
            format: 'excel' or 'csv'
        
        Returns:
            Dictionary with batch export results
        """
        if not data:
            return {
                'success': False,
                'error': 'No data provided',
                'files_created': 0
            }
        
        try:
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            files_created = []
            total_exported = 0
            
            # Split data into batches
            for i in range(0, len(data), batch_size):
                batch = data[i:i + batch_size]
                batch_num = (i // batch_size) + 1
                
                # Generate filename
                if format.lower() == 'csv':
                    filename = f"{base_filename}_batch_{batch_num}.csv"
                    file_path = output_path / filename
                    result = self.export_to_csv(batch, str(file_path))
                else:
                    filename = f"{base_filename}_batch_{batch_num}.xlsx"
                    file_path = output_path / filename
                    result = self.export_to_excel(batch, str(file_path))
                
                if result['success']:
                    files_created.append(str(file_path))
                    total_exported += result['records_exported']
                    logger.info(f"Batch {batch_num}: Exported {result['records_exported']} records")
            
            return {
                'success': True,
                'files_created': files_created,
                'total_files': len(files_created),
                'total_records': total_exported,
                'batch_size': batch_size
            }
            
        except Exception as e:
            logger.error(f"Failed to export batches: {e}")
            return {
                'success': False,
                'error': str(e),
                'files_created': 0
            }
    
    def get_stats(self) -> Dict[str, any]:
        """
        Get export statistics.
        
        Returns:
            Dictionary with export statistics
        """
        return self.export_stats.copy()
    
    def reset_stats(self) -> None:
        """Reset export statistics."""
        self.export_stats = {
            'total_exports': 0,
            'total_records': 0,
            'duplicates_removed': 0,
            'files_created': 0,
            'files_updated': 0
        }
    
    def print_stats(self) -> None:
        """Print export statistics to console."""
        stats = self.get_stats()
        
        print("\n" + "="*60)
        print("EXCEL EXPORT STATISTICS")
        print("="*60)
        print(f"Total exports: {stats['total_exports']}")
        print(f"Total records exported: {stats['total_records']}")
        print(f"Duplicates removed: {stats['duplicates_removed']}")
        print(f"Files created: {stats['files_created']}")
        print(f"Files updated: {stats['files_updated']}")
        print("="*60 + "\n")
    
    def __repr__(self) -> str:
        """String representation."""
        stats = self.get_stats()
        return (f"ExcelExporter(exports={stats['total_exports']}, "
                f"records={stats['total_records']}, "
                f"files={stats['files_created'] + stats['files_updated']})")
