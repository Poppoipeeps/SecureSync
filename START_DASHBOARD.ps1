# SecureSync Dashboard - Quick Start (PowerShell)

Write-Host ""
Write-Host "===================================" -ForegroundColor Cyan
Write-Host "  SecureSync Audit Dashboard" -ForegroundColor Cyan
Write-Host "===================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: Install dependencies
Write-Host "[1/3] Installing dependencies..." -ForegroundColor Yellow
pip install flask --quiet 2>&1 | Out-Null
if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] Dependencies installed" -ForegroundColor Green
} else {
    Write-Host "[ERROR] Failed to install dependencies" -ForegroundColor Red
    exit 1
}

# Step 2: Verify database
Write-Host "[2/3] Verifying database..." -ForegroundColor Yellow
$count = python -c "import sqlite3; conn = sqlite3.connect('server/database.db'); cursor = conn.cursor(); cursor.execute('SELECT COUNT(*) FROM audit_log'); count = cursor.fetchone()[0]; print(count); conn.close()"
Write-Host "[OK] Database has $count records" -ForegroundColor Green

# Step 3: Start server
Write-Host ""
Write-Host "===================================" -ForegroundColor Cyan
Write-Host "  Starting Server" -ForegroundColor Cyan
Write-Host "===================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Dashboard:   http://localhost:5002" -ForegroundColor Cyan
Write-Host "Main Server: http://localhost:5000" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press Ctrl+C to stop" -ForegroundColor Yellow
Write-Host ""

python server/audit_dashboard.py
