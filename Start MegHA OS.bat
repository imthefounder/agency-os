@echo off
REM MegHA OS - double-click this.
REM First run: a short welcome interview, then your keys. After that: straight to work.
REM Your keys live in .env next to this file. Nothing else is needed.

title MegHA OS
cd /d "%~dp0"

REM A Python that actually runs is the requirement. The Microsoft Store alias
REM answers to "python" and cannot run anything, so ask it for its version.
python -c "import sys; sys.exit(0 if sys.version_info[:2] >= (3, 8) else 1)" >nul 2>nul
if errorlevel 1 (
  echo.
  echo   MegHA OS needs Python 3.8 or newer, and this PC does not have one yet.
  echo.
  echo     python.org/downloads  -  download it, run the installer, and tick
  echo     "Add Python to PATH" on the first screen. Then double-click this again.
  echo.
  echo   If Windows opened the Microsoft Store instead, that is a stub and not
  echo   Python: Settings ^> Apps ^> Advanced app settings ^> App execution
  echo   aliases, turn off python.exe and python3.exe, then install python.org
  echo   as above.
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
