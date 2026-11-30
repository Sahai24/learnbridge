# One-time setup on Windows: virtual environment, Python packages, React build, database, demo data.
# Run from the learnbridge folder:   powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)   # always work from the project root

if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -r requirements.txt

Push-Location frontend
npm install
npm run build
Pop-Location

$env:DEBUG = "1"
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py seed_demo

Write-Host ""
Write-Host "Done. Start the app with:"
Write-Host '  $env:DEBUG = "1"; .\.venv\Scripts\python manage.py runserver'
Write-Host "Then open http://127.0.0.1:8000"
