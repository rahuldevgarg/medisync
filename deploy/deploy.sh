#!/bin/bash
# Deployment script for MediSync

echo "🚀 MediSync Deployment Script"
echo "============================="

# Check for deployment platform
if [ "$1" == "railway" ]; then
    echo "📦 Deploying to Railway..."
    
    # Install Railway CLI if not present
    if ! command -v railway &> /dev/null; then
        echo "Installing Railway CLI..."
        curl -fsSL https://railway.app/install.sh | sh
    fi
    
    # Login to Railway
    railway login
    
    # Create new project or use existing
    railway up
    
    echo "✅ Deployed to Railway!"
    echo "🔗 Run 'railway open' to view your app"
    
elif [ "$1" == "heroku" ]; then
    echo "📦 Deploying to Heroku..."
    
    # Check if Heroku CLI is installed
    if ! command -v heroku &> /dev/null; then
        echo "❌ Heroku CLI not found. Please install from: https://devcenter.heroku.com/articles/heroku-cli"
        exit 1
    fi
    
    # Create app if doesn't exist
    heroku create medisync-demo --buildpack heroku/python || true
    
    # Set environment variables
    heroku config:set FLASK_APP=app.py
    
    # Deploy
    git push heroku main
    
    echo "✅ Deployed to Heroku!"
    echo "🔗 Opening app..."
    heroku open
    
elif [ "$1" == "replit" ]; then
    echo "📦 Setting up for Replit..."
    
    # Create .replit file
    cat > .replit << EOF
run = "python app.py"
language = "python3"

[env]
FLASK_APP = "app.py"
EOF
    
    # Create replit.nix
    cat > replit.nix << EOF
{ pkgs }: {
    deps = [
        pkgs.python39
        pkgs.python39Packages.pip
        pkgs.python39Packages.poetry
    ];
}
EOF
    
    echo "✅ Replit configuration created!"
    echo "📋 Next steps:"
    echo "1. Import this repository on https://replit.com"
    echo "2. Click 'Run' to start the app"
    
else
    echo "Usage: ./deploy.sh [railway|heroku|replit]"
    echo ""
    echo "Examples:"
    echo "  ./deploy.sh railway   # Deploy to Railway (recommended)"
    echo "  ./deploy.sh heroku    # Deploy to Heroku"
    echo "  ./deploy.sh replit    # Setup for Replit"
fi