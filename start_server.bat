@echo off
chcp 65001 >nul
echo ============================================================
echo Knowledge Management API - Startup
echo Version: 2.0.0 (with PageIndex integration)
echo ============================================================
echo.

cd /d "%~dp0"

echo Checking environment...
if not exist ".env" (
    echo [WARNING] .env file not found!
    echo Please create .env file first. See STARTUP_GUIDE.md
    pause
    exit /b 1
)

echo [OK] .env file found
echo.
echo Starting server...
echo API URL: http://127.0.0.1:8002
echo Docs: http://127.0.0.1:8002/docs
echo.

uv run python api_server/main.py

pause
