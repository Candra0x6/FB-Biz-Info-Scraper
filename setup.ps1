# Facebook Business Info Scraper - Setup Script for Windows
# This script sets up the Python environment and installs dependencies

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Facebook Business Info Scraper - Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if Python is installed
Write-Host "Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "[OK] Found: $pythonVersion" -ForegroundColor Green
    
    # Check Python version (need 3.10+)
    $versionMatch = $pythonVersion -match "Python (\d+)\.(\d+)"
    if ($versionMatch) {
        $major = [int]$Matches[1]
        $minor = [int]$Matches[2]
        
        if ($major -lt 3 -or ($major -eq 3 -and $minor -lt 10)) {
            Write-Host "[ERROR] Python 3.10 or higher is required. You have Python $major.$minor" -ForegroundColor Red
            Write-Host "Please install Python 3.10+ from https://www.python.org/downloads/" -ForegroundColor Yellow
            exit 1
        }
    }
} catch {
    Write-Host "[ERROR] Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python 3.10+ from https://www.python.org/downloads/" -ForegroundColor Yellow
    exit 1
}

Write-Host ""

# Check if virtual environment already exists
if (Test-Path "venv") {
    Write-Host "Virtual environment already exists." -ForegroundColor Yellow
    $response = Read-Host "Do you want to recreate it? (y/N)"
    if ($response -eq 'y' -or $response -eq 'Y') {
        Write-Host "Removing existing virtual environment..." -ForegroundColor Yellow
        Remove-Item -Recurse -Force "venv"
    } else {
        Write-Host "Skipping virtual environment creation." -ForegroundColor Yellow
        Write-Host ""
        Write-Host "To activate the existing environment, run:" -ForegroundColor Cyan
        Write-Host ".\venv\Scripts\Activate.ps1" -ForegroundColor White
        exit 0
    }
}

# Create virtual environment
Write-Host "Creating virtual environment..." -ForegroundColor Yellow
python -m venv venv

if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Failed to create virtual environment" -ForegroundColor Red
    exit 1
}

Write-Host "[OK] Virtual environment created" -ForegroundColor Green
Write-Host ""

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& ".\venv\Scripts\Activate.ps1"

if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Failed to activate virtual environment" -ForegroundColor Red
    Write-Host "You may need to run: Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser" -ForegroundColor Yellow
    exit 1
}

Write-Host "[OK] Virtual environment activated" -ForegroundColor Green
Write-Host ""

# Upgrade pip
Write-Host "Upgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip --quiet

if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Failed to upgrade pip" -ForegroundColor Red
    exit 1
}

Write-Host "[OK] pip upgraded" -ForegroundColor Green
Write-Host ""

# Install dependencies
Write-Host "Installing dependencies from requirements.txt..." -ForegroundColor Yellow
pip install -r requirements.txt

if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Failed to install dependencies" -ForegroundColor Red
    exit 1
}

Write-Host "[OK] Dependencies installed" -ForegroundColor Green
Write-Host ""

# Create .env file if it doesn't exist
if (-not (Test-Path ".env")) {
    Write-Host "Creating .env file from .env.example..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "[OK] .env file created" -ForegroundColor Green
    Write-Host "  Please edit .env file to configure your settings" -ForegroundColor Cyan
} else {
    Write-Host ".env file already exists" -ForegroundColor Yellow
}

Write-Host ""

# Verify installation
Write-Host "Verifying installation..." -ForegroundColor Yellow
$packages = @("selenium", "pandas", "openpyxl", "python-dotenv", "fake_useragent", "webdriver_manager", "tqdm", "pytest")
$allInstalled = $true

foreach ($package in $packages) {
    try {
        $moduleName = $package.Replace('-', '_')
        python -c "import $moduleName" 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  [OK] $package" -ForegroundColor Green
        } else {
            Write-Host "  [FAIL] $package" -ForegroundColor Red
            $allInstalled = $false
        }
    } catch {
        Write-Host "  [FAIL] $package" -ForegroundColor Red
        $allInstalled = $false
    }
}

Write-Host ""

if ($allInstalled) {
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "Setup completed successfully!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "1. Edit config/queries.txt with your search queries" -ForegroundColor White
    Write-Host "2. Edit .env to configure settings (optional)" -ForegroundColor White
    Write-Host "3. Run the scraper:" -ForegroundColor White
    Write-Host "   python main.py" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "For dry-run mode (no actual scraping):" -ForegroundColor White
    Write-Host "   python main.py --dry-run" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "For help:" -ForegroundColor White
    Write-Host "   python main.py --help" -ForegroundColor Yellow
} else {
    Write-Host "========================================" -ForegroundColor Red
    Write-Host "Setup completed with errors" -ForegroundColor Red
    Write-Host "========================================" -ForegroundColor Red
    Write-Host "Some packages failed to install. Please check the errors above." -ForegroundColor Yellow
    exit 1
}
