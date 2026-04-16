#!/bin/bash

#  Polymorphic Vault - Deployment Script
# Automates setup and deployment

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Functions
print_header() {
    echo -e "${BLUE}╔═══════════════════════════════════════════════════════╗${NC}"
    echo -e "${BLUE}║  🔐 POLYMORPHIC VAULT - DEPLOYMENT                   ║${NC}"
    echo -e "${BLUE}║  $1${NC}"
    echo -e "${BLUE}╚═══════════════════════════════════════════════════════╝${NC}"
}

print_step() {
    echo -e "${YELLOW}→ $1${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

check_command() {
    if ! command -v $1 &> /dev/null; then
        print_error "$1 not found. Please install it first."
        exit 1
    fi
}

# Main deployment
main() {
    print_header "Production Deployment Script"
    
    # Check prerequisites
    print_step "Checking prerequisites..."
    check_command "python3"
    check_command "pip"
    
    # Check Python version
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    print_success "Python $PYTHON_VERSION found"
    
    # Create virtual environment
    print_step "Creating Python virtual environment..."
    if [ ! -d "venv" ]; then
        python3 -m venv venv
        print_success "Virtual environment created"
    else
        print_success "Virtual environment already exists"
    fi
    
    # Activate virtual environment
    print_step "Activating virtual environment..."
    source venv/bin/activate
    print_success "Virtual environment activated"
    
    # Install dependencies
    print_step "Installing Python dependencies..."
    pip install -r requirements_production.txt > /dev/null 2>&1
    print_success "Dependencies installed"
    
    # Check for .env file
    if [ ! -f ".env" ]; then
        print_step "Creating .env file from template..."
        cp .env.example .env
        print_error "Please edit .env file with your configuration!"
        echo "Edit: nano .env"
        exit 1
    else
        print_success ".env file found"
    fi
    
    # Create storage directories
    print_step "Creating vault storage directories..."
    mkdir -p vaults/primary
    mkdir -p vaults/secondary
    mkdir -p vaults/tertiary
    mkdir -p vaults/quaternary
    print_success "Storage directories created"
    
    # Initialize database
    read -p "Initialize database? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_step "Initializing database..."
        python db_init.py init
        print_success "Database initialized"
    fi
    
    # Run application
    read -p "Start application in development mode? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_step "Starting Flask application..."
        python app_production.py
    fi
}

# Docker deployment
docker_deploy() {
    print_header "Docker Deployment"
    
    check_command "docker"
    check_command "docker-compose"
    
    print_step "Building Docker image..."
    docker build -t vault:latest .
    print_success "Docker image built"
    
    print_step "Starting services..."
    docker-compose up -d
    print_success "Services started"
    
    print_step "Initializing database..."
    docker-compose exec -T app python db_init.py init
    print_success "Database initialized"
    
    echo ""
    print_success "Deployment complete!"
    echo "Services:"
    docker-compose ps
}

# Production deployment
production_deploy() {
    print_header "Production Deployment (Linux Server)"
    
    # Check if running on Linux
    if [[ "$OSTYPE" != "linux-gnu"* ]]; then
        print_error "This script must run on Linux servers"
        exit 1
    fi
    
    print_error "Use DEPLOYMENT_GUIDE.md for manual production deployment"
    exit 1
}

# Show usage
show_usage() {
    echo "Usage: bash deploy.sh [command]"
    echo ""
    echo "Commands:"
    echo "  dev         - Development setup (default)"
    echo "  docker      - Docker deployment"
    echo "  prod        - Production deployment (Linux)"
    echo "  help        - Show this message"
}

# Main
case "${1:-dev}" in
    dev)
        main
        ;;
    docker)
        docker_deploy
        ;;
    prod)
        production_deploy
        ;;
    help)
        show_usage
        ;;
    *)
        print_error "Unknown command: $1"
        show_usage
        exit 1
        ;;
esac
