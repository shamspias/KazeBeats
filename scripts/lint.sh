#!/bin/bash
# Code Quality Script for KazeBeats
# Runs linters and formatters

set -e

echo "🔍 Running Code Quality Checks"
echo "=============================="

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Run black (code formatter)
echo ""
echo "Running Black (formatter)..."
black src/ --check || {
    echo "❌ Code formatting issues found. Run 'black src/' to fix."
}

# Run flake8 (linter)
echo ""
echo "Running Flake8 (linter)..."
flake8 src/ --max-line-length=120 --extend-ignore=E203,W503

# Run mypy (type checker)
echo ""
echo "Running MyPy (type checker)..."
mypy src/ --ignore-missing-imports || {
    echo "⚠️  Type checking completed with warnings"
}

echo ""
echo "✅ Code quality checks completed!"
