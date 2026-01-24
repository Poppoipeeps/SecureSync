@echo off
REM SecureSync Dashboard - Quick Start Script

echo.
echo ===================================
echo   SecureSync Dashboard Setup
echo ===================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.8+ and add it to PATH
    pause
    exit /b 1
)

echo [1/3] Installing dependencies...
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies
    pause
    exit /b 1
)
echo [OK] Dependencies installed

echo.
echo [2/3] Verifying database...
python -c "import sqlite3; conn = sqlite3.connect('server/database.db'); cursor = conn.cursor(); cursor.execute('SELECT COUNT(*) FROM audit_log'); count = cursor.fetchone()[0]; print(f'[OK] Database has {count} records'); conn.close()"
if errorlevel 1 (
    echo [WARNING] Database check failed
)

echo.
echo [3/3] Starting SecureSync Audit Dashboard...
echo.
echo ===================================
echo   Dashboard URL: http://localhost:5002
echo   Main Server:   http://localhost:5000
echo ===================================
echo.
echo Press Ctrl+C to stop the server
echo.

python server/audit_dashboard.py

pause
