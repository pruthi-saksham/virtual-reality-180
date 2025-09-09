@echo off
REM VR 180 Conversion Platform - Windows Setup Script
REM This script helps Windows users set up and run the platform

echo ============================================================
echo VR 180 Conversion Platform - Windows Setup
echo ============================================================
echo.

REM Check if Python is installed
echo 1. Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher from https://python.org
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo Python %PYTHON_VERSION% found
echo.

REM Check if pip is available
echo 2. Checking pip...
pip --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: pip is not available
    echo Please reinstall Python with pip included
    pause
    exit /b 1
)
echo pip is available
echo.

REM Create virtual environment (optional but recommended)
echo 3. Setting up virtual environment...
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo Warning: Failed to create virtual environment
        echo Continuing with system Python...
    ) else (
        echo Virtual environment created successfully
    )
) else (
    echo Virtual environment already exists
)
echo.

REM Activate virtual environment if it exists
if exist "venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
)

REM Install Python dependencies
echo 4. Installing Python dependencies...
echo This may take a few minutes...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo ERROR: Failed to install Python dependencies
    echo Please check your internet connection and try again
    pause
    exit /b 1
)
echo Python dependencies installed successfully
echo.

REM Check for FFmpeg
echo 5. Checking FFmpeg...
ffmpeg -version >nul 2>&1
if %errorlevel% neq 0 (
    echo WARNING: FFmpeg is not installed or not in PATH
    echo.
    echo FFmpeg is required for video processing.
    echo Please download FFmpeg from: https://ffmpeg.org/download.html
    echo.
    echo Instructions:
    echo 1. Download FFmpeg for Windows
    echo 2. Extract the files to a folder (e.g., C:\ffmpeg)
    echo 3. Add the bin folder to your system PATH
    echo 4. Restart this script
    echo.
    echo The platform may not work properly without FFmpeg.
    set /p continue="Continue anyway? (y/n): "
    if /i not "%continue%"=="y" (
        echo Setup cancelled. Please install FFmpeg and try again.
        pause
        exit /b 1
    )
) else (
    echo FFmpeg is available
)
echo.

REM Create necessary directories
echo 6. Creating directories...
if not exist "uploads" mkdir uploads
if not exist "processed" mkdir processed
if not exist "static" mkdir static
echo Directories created
echo.

REM Setup complete
echo ============================================================
echo Setup completed successfully!
echo ============================================================
echo.
echo The VR 180 Conversion Platform is ready to use.
echo.
echo To start the platform:
echo   1. Run: python run.py
echo   2. Open your browser to: http://localhost:5000
echo.
echo Features:
echo   - Upload 2D videos (MP4, AVI, MOV, MKV, WEBM)
echo   - Automatic VR 180 conversion with AI
echo   - Real-time progress tracking
echo   - Download converted VR videos
echo.
set /p start="Start the platform now? (y/n): "
if /i "%start%"=="y" (
    echo.
    echo Starting VR 180 Conversion Platform...
    echo Press Ctrl+C to stop the server
    echo.
    python run.py
) else (
    echo.
    echo You can start the platform later by running: python run.py
    echo.
)

echo.
echo Thank you for using VR 180 Conversion Platform!
pause