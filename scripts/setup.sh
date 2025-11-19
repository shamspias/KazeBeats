#!/bin/bash
# KazeBeats Setup Script
# This script sets up the bot environment and dependencies

set -e

echo "🎮 KazeBeats Setup Script"
echo "========================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_info() {
    echo -e "${YELLOW}ℹ $1${NC}"
}

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 is not installed. Please install Python 3.9 or higher."
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
print_success "Python ${PYTHON_VERSION} detected"

# Check if pip is installed
if ! command -v pip3 &> /dev/null; then
    print_error "pip3 is not installed. Please install pip."
    exit 1
fi
print_success "pip3 detected"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    print_info "Creating virtual environment..."
    python3 -m venv venv
    print_success "Virtual environment created"
else
    print_info "Virtual environment already exists"
fi

# Activate virtual environment
print_info "Activating virtual environment..."
source venv/bin/activate
print_success "Virtual environment activated"

# Upgrade pip
print_info "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
print_info "Installing dependencies..."
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
    print_success "Dependencies installed"
else
    print_error "requirements.txt not found"
    exit 1
fi

# Create necessary directories
print_info "Creating necessary directories..."
mkdir -p data
mkdir -p logs
mkdir -p cache/preload
mkdir -p lavalink
print_success "Directories created"

# Check for .env file
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        print_info "Creating .env file from .env.example..."
        cp .env.example .env
        print_success ".env file created"
        print_info "Please edit .env file and add your Discord bot token and other settings"
    else
        print_error ".env.example not found. Please create a .env file manually."
    fi
else
    print_info ".env file already exists"
fi

# Check for ffmpeg
if command -v ffmpeg &> /dev/null; then
    print_success "ffmpeg is installed"
else
    print_error "ffmpeg is not installed. Audio processing features may not work."
    print_info "Install ffmpeg with: sudo apt-get install ffmpeg (Ubuntu/Debian)"
    print_info "or: brew install ffmpeg (macOS)"
fi

# Check for Java (needed for Lavalink)
if command -v java &> /dev/null; then
    JAVA_VERSION=$(java -version 2>&1 | head -1 | cut -d'"' -f2 | cut -d'.' -f1)
    print_success "Java ${JAVA_VERSION} is installed"
else
    print_error "Java is not installed. Lavalink server requires Java 13 or higher."
    print_info "Install Java with: sudo apt-get install openjdk-17-jre (Ubuntu/Debian)"
fi

echo ""
echo "🎉 Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file and add your Discord bot token"
echo "2. Configure Lavalink in lavalink/application.yml"
echo "3. Run 'source venv/bin/activate' to activate the virtual environment"
echo "4. Run 'python -m src.bot.main' to start the bot"
echo ""
echo "Or use Docker:"
echo "1. docker-compose up -d"
echo ""
