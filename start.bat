@echo off
echo Starting TraceForge Studio...
echo.

:: Check if python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Python is not installed or not in PATH. Please install Python 3.11+.
    pause
    exit /b
)

:: Run the TraceForge Studio
traceforge studio

if %errorlevel% neq 0 (
    echo.
    echo Failed to start TraceForge Studio.
    echo Make sure you have installed the requirements:
    echo pip install -r requirements.txt
    echo pip install -e .
    echo.
    pause
)
