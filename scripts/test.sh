#!/bin/bash
# Test Runner Script for KazeBeats
# Runs all tests with coverage

set -e

echo "🧪 Running KazeBeats Tests"
echo "========================="

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Run pytest with coverage
echo "Running tests..."
pytest tests/ -v --cov=src --cov-report=html --cov-report=term

echo ""
echo "✅ Tests completed!"
echo "📊 Coverage report generated in htmlcov/index.html"
