@echo off
REM ===============================================
REM KAI Mind - Test Runner Script
REM Phase 2: Testing & Optimization
REM ===============================================

echo.
echo ================================================
echo   KAI Mind - Running Tests
echo ================================================
echo.

REM Check if pytest is installed
python -m pytest --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] pytest is not installed!
    echo.
    echo Please install test dependencies:
    echo   pip install -r requirements-test.txt
    echo.
    pause
    exit /b 1
)

REM Run tests with coverage
echo Running tests with coverage...
echo.

python -m pytest tests/ -v --cov=. --cov-report=html --cov-report=term --cov-report=xml

set TEST_EXIT_CODE=%ERRORLEVEL%

echo.
echo ================================================
echo   Test Results
echo ================================================
echo.

if %TEST_EXIT_CODE% EQU 0 (
    echo [SUCCESS] All tests passed!
) else (
    echo [FAILURE] Some tests failed! Exit code: %TEST_EXIT_CODE%
)

echo.
echo Coverage report generated at: htmlcov/index.html
echo XML coverage report: coverage.xml
echo.

REM Open coverage report if tests passed
if %TEST_EXIT_CODE% EQU 0 (
    echo Opening coverage report in browser...
    start htmlcov/index.html
)

echo.
echo Press any key to exit...
pause >nul

exit /b %TEST_EXIT_CODE%
