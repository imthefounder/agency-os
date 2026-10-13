@echo off
REM MegHA OS - double-click this.
REM It checks Python, verifies the install, then opens the dashboard in your browser.
REM Your keys live in .env next to this file. Nothing else is needed.

title MegHA OS
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo   Python 3.8 or newer is required, and it looks like it is not installed.
  echo   Get it from https://www.python.org/downloads/  ^(tick "Add Python to PATH"^)
  echo.
  pause
  exit /b 1
)

echo.
echo   MegHA OS - starting your workplace...
echo.

python megha.py doctor
if errorlevel 1 (
  echo.
  echo   The install check reported a problem above. Nothing was started.
  echo.
  pause
  exit /b 1
)

echo.
echo   Opening http://127.0.0.1:8765  -  leave this window open.
echo   Close it (or press Ctrl-C) to stop.
echo.

start "" http://127.0.0.1:8765
python megha.py serve
pause
