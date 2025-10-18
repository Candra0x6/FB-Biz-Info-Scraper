"""
Test Excel Export - Verify Excel file generation works
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.export.excel_exporter import ExcelExporter

# Sample business data
test_businesses = [
    {
        'name': 'Starbucks Coffee',
        'phone': '+1 206-447-1575',
        'website': 'https://www.starbucks.com',
        'about': 'Seattle-based coffeehouse chain known for signature roasts',
        'category': 'Coffee Shop',
        'address': '1912 Pike Place, Seattle, WA',
        'hours': 'Mon-Fri: 6am-9pm',
        'rating': '4.5',
        'facebook_url': 'https://www.facebook.com/starbucks',
        'email': 'customer.service@starbucks.com'
    },
    {
        'name': 'Pizza Hut',
        'phone': '+1 800-948-8488',
        'website': 'https://www.pizzahut.com',
        'about': 'American restaurant chain offering pizza and Italian-American cuisine',
        'category': 'Pizza Restaurant',
        'address': '7100 Corporate Dr, Plano, TX',
        'hours': 'Mon-Sun: 10am-11pm',
        'rating': '4.2',
        'facebook_url': 'https://www.facebook.com/pizzahut',
        'email': 'customerservice@pizzahut.com'
    },
    {
        'name': 'McDonald\'s',
        'phone': '+1 800-244-6227',
        'website': 'https://www.mcdonalds.com',
        'about': 'Classic, long-running fast-food chain known for burgers & fries',
        'category': 'Fast Food Restaurant',
        'address': '110 N Carpenter St, Chicago, IL',
        'hours': 'Open 24 hours',
        'rating': '4.0',
        'facebook_url': 'https://www.facebook.com/McDonalds',
        'email': 'contact@mcdonalds.com'
    }
]

def main():
    """Test Excel export functionality."""
    print("="*70)
    print("TESTING EXCEL EXPORT")
    print("="*70)
    
    # Create exporter
    exporter = ExcelExporter()
    
    # Test 1: Export to Excel
    print("\n[*] Test 1: Export to Excel with styling")
    output_path = Path('output/test_export.xlsx')
    
    result = exporter.export_to_excel(
        test_businesses,
        output_path,
        append=False,
        remove_duplicates=True,
        style=True
    )
    
    if result['success']:
        print(f"  [OK] Export successful!")
        print(f"  Records exported: {result['records_exported']}")
        print(f"  File location: {output_path.absolute()}")
        print(f"  File size: {output_path.stat().st_size:,} bytes")
    else:
        print(f"  [X] Export failed: {result.get('error', 'Unknown error')}")
    
    # Test 2: Export to CSV
    print("\n[*] Test 2: Export to CSV")
    csv_path = Path('output/test_export.csv')
    
    result = exporter.export_to_csv(
        test_businesses,
        csv_path,
        append=False,
        remove_duplicates=True
    )
    
    if result['success']:
        print(f"  [OK] Export successful!")
        print(f"  Records exported: {result['records_exported']}")
        print(f"  File location: {csv_path.absolute()}")
        print(f"  File size: {csv_path.stat().st_size:,} bytes")
    else:
        print(f"  [X] Export failed: {result.get('error', 'Unknown error')}")
    
    # Test 3: Append mode
    print("\n[*] Test 3: Append mode (adding 3 more records)")
    result = exporter.export_to_excel(
        test_businesses,
        output_path,
        append=True,
        remove_duplicates=False,
        style=True
    )
    
    if result['success']:
        print(f"  [OK] Append successful!")
        print(f"  Total records in file: {result['records_exported']}")
        print(f"  File size: {output_path.stat().st_size:,} bytes")
    else:
        print(f"  [X] Append failed: {result.get('error', 'Unknown error')}")
    
    print("\n" + "="*70)
    print("EXCEL EXPORT TEST COMPLETE")
    print("="*70)
    print(f"\n[TIP] Open the files:")
    print(f"  Excel: {output_path.absolute()}")
    print(f"  CSV:   {csv_path.absolute()}")
    print()

if __name__ == '__main__':
    main()
