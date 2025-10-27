#!/bin/bash

# Polymarket Aggregator - Quick Start Script
# This script helps you quickly start the application

set -e

echo "=========================================="
echo "  Polymarket Bet Aggregator"
echo "  Quick Start Script"
echo "=========================================="
echo ""

# Check if Docker is installed
if command -v docker &> /dev/null && command -v docker-compose &> /dev/null; then
    echo "✓ Docker and Docker Compose found"
    echo ""
    echo "Starting with Docker..."
    echo ""

    # Check if containers are already running
    if docker-compose ps | grep -q "Up"; then
        echo "⚠️  Containers are already running"
        read -p "Restart? (y/n): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            echo "Stopping existing containers..."
            docker-compose down
            echo "Starting containers..."
            docker-compose up -d
        fi
    else
        echo "Starting containers..."
        docker-compose up -d
    fi

    echo ""
    echo "=========================================="
    echo "✓ Application started successfully!"
    echo "=========================================="
    echo ""
    echo "Access the application:"
    echo "  Frontend: http://localhost:3000"
    echo "  Backend:  http://localhost:8000"
    echo "  API Docs: http://localhost:8000/docs"
    echo ""
    echo "View logs:"
    echo "  docker-compose logs -f"
    echo ""
    echo "Stop application:"
    echo "  docker-compose down"
    echo ""

else
    echo "⚠️  Docker not found. Starting manually..."
    echo ""

    # Check if Python is installed
    if ! command -v python3 &> /dev/null; then
        echo "❌ Python 3 is required but not found"
        echo "Please install Python 3.11+ and try again"
        exit 1
    fi

    # Check if Node.js is installed
    if ! command -v node &> /dev/null; then
        echo "❌ Node.js is required but not found"
        echo "Please install Node.js 18+ and try again"
        exit 1
    fi

    echo "✓ Python and Node.js found"
    echo ""

    # Backend setup
    echo "Setting up backend..."
    cd backend

    if [ ! -d "venv" ]; then
        echo "Creating virtual environment..."
        python3 -m venv venv
    fi

    echo "Activating virtual environment..."
    source venv/bin/activate

    echo "Installing dependencies..."
    pip install -q -r requirements.txt

    echo "Starting backend server..."
    python app.py &
    BACKEND_PID=$!

    cd ..

    # Frontend setup
    echo ""
    echo "Setting up frontend..."
    cd frontend

    if [ ! -d "node_modules" ]; then
        echo "Installing dependencies..."
        npm install
    fi

    echo "Starting frontend server..."
    npm run dev &
    FRONTEND_PID=$!

    cd ..

    echo ""
    echo "=========================================="
    echo "✓ Application started successfully!"
    echo "=========================================="
    echo ""
    echo "Access the application:"
    echo "  Frontend: http://localhost:3000"
    echo "  Backend:  http://localhost:8000"
    echo ""
    echo "Stop application:"
    echo "  kill $BACKEND_PID $FRONTEND_PID"
    echo ""
fi
