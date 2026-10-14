@echo off
REM MegHA OS - double-click this.
REM First run: a short welcome interview, then your keys. After that: straight to work.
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

if not exist "profile\self.md" (
  echo   First run: a few questions about you and your work, then your model keys.
  echo.
  python megha.py init
)

python megha.py doctor
if errorlevel 1 (
  echo.
  echo   The install check reported a problem above.
  echo.
  pause
  exit /b 1
)

echo.
echo   Opening the dashboard. Leave this window open all day.
echo   It keeps itself alive and tidy, and only stops when you close it.
echo.

python megha.py serve --open
pause
