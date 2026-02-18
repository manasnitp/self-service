#!/bin/bash

# Software Portal - Quick Start Script
# This script helps you deploy the Software Portal quickly

set -e

echo "================================"
echo "Software Portal - Quick Start"
echo "================================"
echo ""

# Check for Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    echo "Visit: https://docs.docker.com/get-docker/"
    exit 1
fi

# Check for Docker Compose
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

echo "✅ Docker is installed"
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚙️  Creating .env file from template..."
    cp .env.example .env
    
    # Generate random secrets
    SECRET_KEY=$(openssl rand -hex 32 2>/dev/null || python3 -c "import secrets; print(secrets.token_hex(32))")
    JWT_SECRET_KEY=$(openssl rand -hex 32 2>/dev/null || python3 -c "import secrets; print(secrets.token_hex(32))")
    DB_PASSWORD=$(openssl rand -hex 16 2>/dev/null || python3 -c "import secrets; print(secrets.token_hex(16))")
    
    # Update .env file
    sed -i.bak "s/your-secure-database-password-here/$DB_PASSWORD/" .env
    sed -i.bak "s/your-secret-key-min-32-chars-change-in-production/$SECRET_KEY/" .env
    sed -i.bak "s/your-jwt-secret-key-min-32-chars-change-in-production/$JWT_SECRET_KEY/" .env
    rm .env.bak 2>/dev/null || true
    
    echo "✅ .env file created with random secrets"
    echo ""
    echo "⚠️  IMPORTANT: Please update the following in .env:"
    echo "   - ADMIN_EMAIL"
    echo "   - ADMIN_PASSWORD"
    echo "   - VITE_API_URL (if deploying to a custom domain)"
    echo ""
    read -p "Press Enter to continue after updating .env file..."
else
    echo "✅ .env file already exists"
fi

echo ""
echo "🚀 Starting Docker containers..."
echo ""

# Stop any existing containers
docker-compose down 2>/dev/null || true

# Build and start containers
docker-compose up -d --build

echo ""
echo "⏳ Waiting for services to be ready..."
sleep 10

# Check if services are running
if docker-compose ps | grep -q "Up"; then
    echo ""
    echo "✅ Software Portal is now running!"
    echo ""
    echo "================================"
    echo "Access Information:"
    echo "================================"
    echo "Frontend: http://localhost"
    echo "Backend API: http://localhost:5000/api"
    echo "Health Check: http://localhost:5000/api/health"
    echo ""
    echo "================================"
    echo "Default Admin Credentials:"
    echo "================================"
    echo "Check your .env file for:"
    echo "- ADMIN_EMAIL"
    echo "- ADMIN_PASSWORD"
    echo ""
    echo "⚠️  CHANGE THE ADMIN PASSWORD AFTER FIRST LOGIN!"
    echo ""
    echo "================================"
    echo "Useful Commands:"
    echo "================================"
    echo "View logs:        docker-compose logs -f"
    echo "Stop services:    docker-compose down"
    echo "Restart:          docker-compose restart"
    echo "View status:      docker-compose ps"
    echo ""
    echo "For more information, see README.md"
    echo ""
else
    echo "❌ Failed to start services. Check logs with: docker-compose logs"
    exit 1
fi
