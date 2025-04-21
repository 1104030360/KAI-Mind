#!/bin/bash
# KAI Mind - Test Runner Script (Phase 2)
# Updated: 2025-11-15
#
# Usage: ./run_tests.sh [option]
#
# Options:
#   (no args)     Run all tests with coverage (default)
#   quick         Run tests without coverage (faster)
#   unit          Run only unit tests
#   integration   Run only integration tests
#   html          Generate and open HTML coverage report
#   check         Check if coverage ≥70% (CI mode)

set -e  # Exit on error

# Activate virtual environment
if [ -f ".venv/bin/activate" ]; then
    source .venv/bin/activate
elif [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
else
    echo "❌ Virtual environment not found"
    echo "Please run: python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi

echo "=================================================="
echo "  KAI Mind - Test Suite"
echo "  Phase 2: Testing & Optimization"
echo "  Target Coverage: ≥70%"
echo "=================================================="
echo ""

# Check pytest is installed
if ! command -v pytest &> /dev/null; then
    echo "Installing test dependencies..."
    pip install pytest pytest-cov pytest-mock pytest-asyncio -q
fi

# Parse option
OPTION="${1:-coverage}"

case "$OPTION" in
    quick)
        echo "Running tests (quick mode, no coverage)..."
        pytest tests/unit tests/integration -v --tb=short
        ;;

    unit)
        echo "Running unit tests with coverage..."
        pytest tests/unit --cov=. --cov-report=term --cov-report=html -v
        ;;

    integration)
        echo "Running integration tests with coverage..."
        pytest tests/integration --cov=. --cov-report=term --cov-report=html -v
        ;;

    html)
        echo "Running tests and generating HTML coverage report..."
        pytest tests/unit tests/integration --cov=. --cov-report=html --cov-report=term -v
        echo ""
        echo "Opening coverage report..."
        if [[ "$OSTYPE" == "darwin"* ]]; then
            open htmlcov/index.html
        elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
            xdg-open htmlcov/index.html
        else
            echo "HTML report: htmlcov/index.html"
        fi
        ;;

    check)
        echo "Running tests in CI mode (checking coverage ≥70%)..."
        pytest tests/unit tests/integration --cov=. --cov-report=term -q

        # Extract coverage percentage
        COVERAGE=$(pytest tests/unit tests/integration --cov=. --cov-report=term -q 2>&1 | grep "^TOTAL" | awk '{print $NF}' | sed 's/%//')

        if (( $(echo "$COVERAGE >= 70" | bc -l) )); then
            echo ""
            echo "✅ Coverage check PASSED: $COVERAGE% (target: ≥70%)"
            exit 0
        else
            echo ""
            echo "❌ Coverage check FAILED: $COVERAGE% (target: ≥70%)"
            exit 1
        fi
        ;;

    coverage|*)
        echo "Running all tests with coverage (default mode)..."
        pytest tests/unit tests/integration --cov=. --cov-report=html --cov-report=term -v --tb=short
        echo ""
        echo "=================================================="
        echo "  Coverage Report Generated"
        echo "=================================================="
        echo "HTML report: htmlcov/index.html"
        echo "To open: ./run_tests.sh html"
        ;;
esac

echo ""
echo "=================================================="
echo "  Test Run Complete"
echo "=================================================="
echo ""
echo "Usage:"
echo "  ./run_tests.sh           # All tests with coverage (default)"
echo "  ./run_tests.sh quick     # Fast run without coverage"
echo "  ./run_tests.sh unit      # Unit tests only"
echo "  ./run_tests.sh integration  # Integration tests only"
echo "  ./run_tests.sh html      # Generate and open HTML report"
echo "  ./run_tests.sh check     # CI mode (fail if <70%)"
echo ""
