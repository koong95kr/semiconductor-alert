@echo off
REM T2 실행 자동화 스크립트
REM 사용법: .\run_t2.bat

setlocal enabledelayedexpansion

echo.
echo ===============================================================================
echo T2 execution menu
echo ===============================================================================
echo.
echo 1. Real RSS test (recommend) - 20 articles collected + filtered
echo 2. Mock data test (fast) - No network needed
echo 3. RSS source validation - Check which feeds are working
echo 4. Run all T2 tests
echo.

set /p choice="Select option (1-4): "

cd /d "%~dp0"

if not exist venv (
    echo.
    echo Setting up venv...
    python -m venv venv
    call venv\Scripts\activate.bat
    pip install -q -r requirements.txt
) else (
    call venv\Scripts\activate.bat
)

echo.

if "%choice%"=="1" (
    echo Running: Real RSS Test
    python t2_real_rss_test.py
) else if "%choice%"=="2" (
    echo Running: Mock Data Test
    python test_pipeline.py
) else if "%choice%"=="3" (
    echo Running: RSS Source Validation
    python test_rss_sources.py
) else if "%choice%"=="4" (
    echo Running: All T2 Tests
    echo.
    echo --- Test 1: Mock Data ---
    python test_pipeline.py
    echo.
    echo --- Test 2: RSS Source Validation ---
    python test_rss_sources.py
    echo.
    echo --- Test 3: Real RSS Test ---
    python t2_real_rss_test.py
) else (
    echo Invalid choice
    exit /b 1
)

echo.
echo Done! Results saved in logs/
pause
