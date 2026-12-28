@echo off
REM MegHA OS - double-click this.
REM First run: a short welcome interview, then your keys. After that: straight to work.
REM Your keys live in .env next to this file. Nothing else is needed.

title MegHA OS
cd /d "%~dp0"

REM Where a real Python usually lives. A Microsoft Store Python installs its
REM python.exe behind WindowsApps, and that folder is missing from some machines'
REM PATH - so "python works when I type it" and "this window cannot find Python"
REM are both true on the same PC. These go on the END of PATH, so a Python the
REM person installed themselves still wins. This line installs nothing.
set "PATH=%PATH%;%LOCALAPPDATA%\Microsoft\WindowsApps;%LOCALAPPDATA%\Programs\Python\Python313;%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Programs\Python\Python311;%ProgramFiles%\Python313;%ProgramFiles%\Python312;%ProgramFiles%\Python311"

REM A Python that actually runs is the requirement. The Microsoft Store alias
REM answers to "python" and cannot run anything, so ask each candidate for its
REM version and take the first one that answers. The winner is then used for every
REM command below: the probe must never be able to pass on an interpreter the rest
REM of this file cannot use.
set "MEGHA_PY="
for %%P in (python python3 py) do (
  if not defined MEGHA_PY (
    %%P -c "import sys; sys.exit(0 if sys.version_info[:2] >= (3, 8) else 1)" >nul 2>nul
    if not errorlevel 1 set "MEGHA_PY=%%P"
  )
)

if not defined MEGHA_PY (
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
  echo   If you have just installed Python, close this window first: a new window
  echo   is what picks up the new PATH.
  echo.
  pause
  exit /b 1
)

echo.
echo   MegHA OS - starting your workplace...
echo.

REM The folder ships with a sample profile - somebody else's job. This replaces it
REM with your answers and moves the sample to archive\ (never deleted). --if-needed
REM makes it a no-op after the first time, so it never asks twice.
"%MEGHA_PY%" megha.py init --fresh --if-needed

"%MEGHA_PY%" megha.py doctor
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

"%MEGHA_PY%" megha.py serve --open
pause
