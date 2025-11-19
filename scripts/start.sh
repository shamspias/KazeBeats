#!/bin/bash
# KazeBeats Start Script
# Starts the bot with proper environment

set -e

echo "🎮 Starting KazeBeats..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Run setup.sh first."
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "❌ .env file not found. Please create one from .env.example"
    exit 1
fi

# Create necessary directories
mkdir -p logs
mkdir -p data
mkdir -p cache/preload

# Start the bot
echo "✓ Starting bot..."
python -m src.bot.main
