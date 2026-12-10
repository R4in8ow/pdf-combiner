@echo off
REM ============================================================
REM  PDF Combiner - Windows EXE builder (one double-click)
REM  Builds dist\PDFCombiner.exe from pdf_combiner.py
REM
REM  Everything this script prints is ALSO saved to build.log
REM  in this folder, so you can check the error even if this
REM  window closes. If the build fails, send build.log to Muse.
REM
REM  How to use:
REM    1. Put this file, pdf_combiner.py, requirements.txt and
REM       Pyidaungsu-Regular.ttf in the SAME folder.
REM    2. Double-click this file.
REM    3. When it says DONE, run dist\PDFCombiner.exe.
REM
REM  The exe is portable: Python, PyMuPDF, tkinter and the
REM  Pyidaungsu font are all inside it. No Python is needed
REM  to run the finished exe.
REM ============================================================

REM --- Logging wrapper: run the real build with all output to build.log ---
if "%~1"=="--logged" goto :main
call "%~f0" --logged > build.log 2>&1
set "BUILD_ERR=%ERRORLEVEL%"
echo ============================================================
echo Build finished. Exit code: %BUILD_ERR%
echo Full log is saved in build.log (in this folder).
echo ============================================================
type build.log
echo.
echo ============================================================
if %BUILD_ERR%==0 (
    echo DONE - dist\PDFCombiner.exe is ready.
) else (
    echo BUILD FAILED (exit code %BUILD_ERR%).
    echo Send build.log to Muse so the error can be fixed.
)
echo Press any key to close this window.
pause >nul
exit /b %BUILD_ERR%

:main
setlocal

REM --- Find Python (tries python, then python3, then py) ---
set "PY="
python --version >nul 2>&1
if not errorlevel 1 set "PY=python"
if "%PY%"=="" (
    python3 --version >nul 2>&1
    if not errorlevel 1 set "PY=python3"
)
if "%PY%"=="" (
    py --version >nul 2>&1
    if not errorlevel 1 set "PY=py"
)
if "%PY%"=="" (
    echo.
    echo ERROR: Python is not on PATH.
    echo Install Python 3.10+ from https://www.python.org/downloads/
    echo and tick "Add Python to PATH" during install.
    exit /b 1
)

cd /d "%~dp0"

echo [1/5] Checking files (using %PY%)...
if not exist "pdf_combiner.py" (
    echo.
    echo ERROR: pdf_combiner.py is not in this folder.
    echo Put this file, pdf_combiner.py, requirements.txt and
    echo Pyidaungsu-Regular.ttf in the SAME folder, then
    echo double-click this file again.
    exit /b 1
)
if not exist "requirements.txt" (
    echo.
    echo ERROR: requirements.txt is not in this folder.
    echo Put this file, pdf_combiner.py, requirements.txt and
    echo Pyidaungsu-Regular.ttf in the SAME folder, then
    echo double-click this file again.
    exit /b 1
)
%PY% --version

echo.
echo [2/5] Installing dependencies (PyMuPDF + PyInstaller)...
%PY% -m pip install --upgrade pip >nul 2>&1
%PY% -m pip install -r requirements.txt
if errorlevel 1 goto :pipfail
%PY% -m pip install pyinstaller
if errorlevel 1 goto :pipfail

echo.
echo [3/5] Cleaning old build...
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build
if exist PDFCombiner.spec del /q PDFCombiner.spec

echo.
echo [4/5] Building exe (this takes a minute)...
if exist "Pyidaungsu-Regular.ttf" goto :withfont
echo WARNING: Pyidaungsu-Regular.ttf is not in this folder.
echo Building WITHOUT the bundled font (Burmese will use
echo the Windows system font, Myanmar Text).
%PY% -m PyInstaller --onefile --windowed --clean --name PDFCombiner pdf_combiner.py
goto :builddone
:withfont
echo Including bundled Pyidaungsu font.
%PY% -m PyInstaller --onefile --windowed --clean --name PDFCombiner --add-data "Pyidaungsu-Regular.ttf;." pdf_combiner.py
:builddone
if errorlevel 1 (
    echo.
    echo ERROR: PyInstaller build failed. See the output above.
    exit /b 1
)

echo.
echo [5/5] Verifying...
if not exist "dist\PDFCombiner.exe" (
    echo ERROR: dist\PDFCombiner.exe was not created.
    exit /b 1
)
for %%F in ("dist\PDFCombiner.exe") do echo OK: dist\PDFCombiner.exe (%%~zF bytes)
echo.
echo DONE - double-click dist\PDFCombiner.exe to run it.
echo (No Python needed to run the exe.)
exit /b 0

:pipfail
echo.
echo ERROR: pip install failed. Check your internet connection and try again.
exit /b 1
