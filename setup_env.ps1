# Setup Python Virtual Environment and Install Dependencies

Write-Host "Setting up Python Virtual Environment..." -ForegroundColor Cyan

# Create venv if it doesn't exist
if (-not (Test-Path "venv")) {
    python -m venv venv
    Write-Host "Virtual environment 'venv' created." -ForegroundColor Green
} else {
    Write-Host "Virtual environment 'venv' already exists." -ForegroundColor Yellow
}

# Upgrade pip and install dependencies
Write-Host "Installing dependencies..." -ForegroundColor Cyan
& .\venv\Scripts\pip install --upgrade pip
& .\venv\Scripts\pip install playwright python-docx pypdf pywin32

Write-Host "Setup completed successfully." -ForegroundColor Green
