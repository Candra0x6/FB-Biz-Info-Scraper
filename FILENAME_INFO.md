# Excel Filename Generation

## How It Works

The scraper automatically generates filenames based on your search query.

### Automatic Filename Format
```
{sanitized_query}_{timestamp}.{extension}
```

### Examples

| Search Query | Generated Filename |
|--------------|-------------------|
| `"hair salon Chicago"` | `hair_salon_chicago_20251018_151030.xlsx` |
| `"restaurant New York"` | `restaurant_new_york_20251018_151030.xlsx` |
| `"Best Pizza NYC!"` | `best_pizza_nyc__20251018_151030.xlsx` |
| `"dentist@miami#florida"` | `dentist_miami_florida_20251018_151030.xlsx` |

### Filename Rules

1. **Sanitization**: Special characters are replaced with underscores
2. **Spaces**: Converted to underscores
3. **Lowercase**: All letters converted to lowercase
4. **Length Limit**: Query part limited to 30 characters
5. **Timestamp**: Format `YYYYMMDD_HHMMSS` ensures unique filenames
6. **Extension**: `.xlsx` for Excel, `.csv` for CSV

### Usage Examples

#### Basic Usage (Auto-generated filename)
```bash
python main.py --query "hair salon Chicago" --max-results 10
# Creates: output/hair_salon_chicago_20251018_151030.xlsx
```

#### Custom Output Filename
```bash
python main.py --query "hair salon Chicago" --max-results 10 --output my_results.xlsx
# Creates: my_results.xlsx
```

#### CSV Format
```bash
python main.py --query "hair salon Chicago" --max-results 10 --format csv
# Creates: output/hair_salon_chicago_20251018_151030.csv
```

## File Location

All files are saved in the `output/` directory unless you specify a custom path with `--output`.

## Code Location

The filename generation logic is in `main.py`, lines 500-518:
- Sanitizes the query text
- Adds timestamp for uniqueness
- Passes the filename to `ExcelExporter.export_to_excel()`
