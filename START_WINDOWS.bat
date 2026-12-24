@echo off
cd /d "%~dp0"
py --version >nul 2>&1
if errorlevel 1 (
  echo Python 3.11+ is required. Install it and run this file again.
  pause
  exit /b 1
)
echo Open http://127.0.0.1:8000 in your browser after the server starts.
py server.py
pause
