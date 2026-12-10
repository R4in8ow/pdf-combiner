@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
REM Find Python on this machine (no hardcoded path, works on any PC).
set "PY=python"
python --version >nul 2>&1
if not errorlevel 1 goto :run
set "PY=python3"
python3 --version >nul 2>&1
if not errorlevel 1 goto :run
set "PY=py"
py --version >nul 2>&1
if not errorlevel 1 goto :run
echo ERROR: Python is not on PATH.
echo Install Python 3.10+ from https://www.python.org/downloads/
echo and tick "Add Python to PATH" during install.
pause
exit /b 1
:run
"%PY%" -B "pdf_combiner.py" %*
