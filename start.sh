#!/bin/bash

# WMS Context API Quick Start Script
# This script helps you get the WMS Context API running quickly

set -e  # Exit on any error

echo "🚀 WMS Context API Quick Start"
echo "=============================="
echo

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

# Check if Docker is installed and running
check_docker() {
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    if ! docker info &> /dev/null; then
        print_error "Docker is not running. Please start Docker first."
        exit 1
    fi
    
    print_status "Docker is available and running"
}

# Check if Docker Compose is available
check_docker_compose() {
    if command -v docker-compose &> /dev/null; then
        DOCKER_COMPOSE_CMD="docker-compose"
    elif docker compose version &> /dev/null; then
        DOCKER_COMPOSE_CMD="docker compose"
    else
        print_error "Docker Compose is not available. Please install Docker Compose."
        exit 1
    fi
    
    print_status "Docker Compose is available"
}

# Check if Python is available
check_python() {
    if command -v python3 &> /dev/null; then
        PYTHON_CMD="python3"
    elif command -v python &> /dev/null; then
        PYTHON_CMD="python"
    else
        print_error "Python is not installed. Please install Python 3.11+."
        exit 1
    fi
    
    # Check Python version
    PYTHON_VERSION=$($PYTHON_CMD --version 2>&1 | grep -oE '[0-9]+\.[0-9]+')
    MAJOR_VERSION=$(echo $PYTHON_VERSION | cut -d. -f1)
    MINOR_VERSION=$(echo $PYTHON_VERSION | cut -d. -f2)
    
    if [ "$MAJOR_VERSION" -lt 3 ] || ([ "$MAJOR_VERSION" -eq 3 ] && [ "$MINOR_VERSION" -lt 8 ]); then
        print_error "Python 3.8+ is required. Found: $($PYTHON_CMD --version)"
        exit 1
    fi
    
    print_status "Python $($PYTHON_CMD --version 2>&1) is available"
}

# Start Qdrant service
start_qdrant() {
    print_info "Starting Qdrant vector database..."
    
    $DOCKER_COMPOSE_CMD up -d qdrant
    
    # Wait for Qdrant to be ready
    print_info "Waiting for Qdrant to be ready..."
    for i in {1..30}; do
        if curl -s http://localhost:6333/health > /dev/null 2>&1; then
            print_status "Qdrant is ready"
            return 0
        fi
        echo -n "."
        sleep 2
    done
    
    print_error "Qdrant failed to start within 60 seconds"
    $DOCKER_COMPOSE_CMD logs qdrant
    exit 1
}

# Setup Python virtual environment
setup_python_env() {
    print_info "Setting up Python environment..."
    
    if [ ! -d "venv" ]; then
        print_info "Creating virtual environment..."
        $PYTHON_CMD -m venv venv
    fi
    
    # Activate virtual environment
    if [ -f "venv/bin/activate" ]; then
        source venv/bin/activate
    elif [ -f "venv/Scripts/activate" ]; then
        source venv/Scripts/activate
    else
        print_error "Cannot find virtual environment activation script"
        exit 1
    fi
    
    # Install dependencies
    print_info "Installing Python dependencies..."
    pip install --upgrade pip
    pip install -r requirements.txt
    
    print_status "Python environment is ready"
}

# Start the API
start_api() {
    print_info "Starting WMS Context API..."
    
    # Run in background and capture PID
    uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
    API_PID=$!
    
    # Wait for API to be ready
    print_info "Waiting for API to be ready..."
    for i in {1..30}; do
        if curl -s http://localhost:8000/health > /dev/null 2>&1; then
            print_status "API is ready"
            return 0
        fi
        echo -n "."
        sleep 2
    done
    
    print_error "API failed to start within 60 seconds"
    kill $API_PID 2>/dev/null || true
    exit 1
}

# Populate sample documents
populate_documents() {
    print_info "Populating sample documents..."
    
    if $PYTHON_CMD sample_documents.py; then
        print_status "Sample documents added successfully"
    else
        print_warning "Failed to add sample documents, but API is still functional"
    fi
}

# Show status and next steps
show_status() {
    echo
    echo "🎉 WMS Context API is now running!"
    echo "================================="
    echo
    echo "📍 Service URLs:"
    echo "   • API Health:      http://localhost:8000/health"
    echo "   • Interactive Docs: http://localhost:8000/docs"
    echo "   • ReDoc:           http://localhost:8000/redoc"
    echo "   • Qdrant UI:       http://localhost:6333/dashboard (if available)"
    echo
    echo "🧪 Quick Test:"
    echo "   curl 'http://localhost:8000/documents/search?query=owner+selection&limit=3'"
    echo
    echo "📚 Example Context Query:"
    echo "   curl -X POST 'http://localhost:8000/context/query' \\"
    echo "        -H 'Content-Type: application/json' \\"
    echo "        -d '{\"workflow_type\": \"inbound_order\", \"question\": \"How do I select an owner?\"}'"
    echo
    echo "🛑 To stop the services:"
    echo "   • Press Ctrl+C to stop the API"
    echo "   • Run: $DOCKER_COMPOSE_CMD down"
    echo
}

# Main execution
main() {
    # Parse command line arguments
    SKIP_PYTHON=false
    while [[ $# -gt 0 ]]; do
        case $1 in
            --docker-only)
                SKIP_PYTHON=true
                shift
                ;;
            --help|-h)
                echo "Usage: $0 [--docker-only] [--help]"
                echo ""
                echo "Options:"
                echo "  --docker-only    Use Docker Compose for everything (skip local Python setup)"
                echo "  --help, -h       Show this help message"
                exit 0
                ;;
            *)
                print_error "Unknown option: $1"
                echo "Use --help for usage information"
                exit 1
                ;;
        esac
    done
    
    # Perform checks
    check_docker
    check_docker_compose
    
    if [ "$SKIP_PYTHON" = false ]; then
        check_python
    fi
    
    # Start services
    start_qdrant
    
    if [ "$SKIP_PYTHON" = true ]; then
        print_info "Starting full stack with Docker Compose..."
        $DOCKER_COMPOSE_CMD up -d
        
        # Wait for API to be ready
        print_info "Waiting for API to be ready..."
        for i in {1..60}; do
            if curl -s http://localhost:8000/health > /dev/null 2>&1; then
                print_status "API is ready"
                break
            fi
            echo -n "."
            sleep 2
        done
    else
        setup_python_env
        start_api
    fi
    
    # Populate with sample data
    if [ "$SKIP_PYTHON" = false ]; then
        populate_documents
    else
        print_info "To populate sample documents, run:"
        print_info "  python sample_documents.py"
    fi
    
    show_status
    
    if [ "$SKIP_PYTHON" = false ]; then
        # Keep the script running (API is running in background)
        print_info "Press Ctrl+C to stop the API..."
        wait $API_PID
    fi
}

# Handle Ctrl+C gracefully
cleanup() {
    echo
    print_info "Shutting down services..."
    
    if [ ! -z "$API_PID" ]; then
        kill $API_PID 2>/dev/null || true
    fi
    
    $DOCKER_COMPOSE_CMD down
    
    print_status "Services stopped"
    exit 0
}

trap cleanup SIGINT SIGTERM

# Run main function
main "$@"