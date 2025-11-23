@echo off
REM Quick start script for AANKH (Windows Command Prompt)

echo ============================================================
echo AANKH - Quick Start
echo ============================================================
echo.

REM Check if virtual environment exists
if exist "venv\Scripts\activate.bat" (
    echo [*] Activating virtual environment...
    call venv\Scripts\activate.bat
) else (
    echo [!] Virtual environment not found!
    echo [*] Creating virtual environment...
    python -m venv venv
    call venv\Scripts\activate.bat
    echo [*] Installing dependencies...
    pip install --upgrade pip
    pip install -r requirements.txt
)

echo.
echo [*] Starting AANKH...
echo.
python aankh.py

pause
