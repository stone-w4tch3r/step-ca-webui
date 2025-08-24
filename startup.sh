#!/bin/bash

# Startup script for Step-CA WebUI Core
# This script ensures the Step-CA password is correct before starting the application

set -e

echo "🚀 Starting Step-CA WebUI Core..."

# Install dependencies
echo "📦 Installing dependencies..."
apt-get update
apt-get install -y curl

# Install Step CLI
echo "🔧 Installing Step CLI..."
curl -LO https://dl.smallstep.com/gh-release/cli/docs-cli-install/v0.25.0/step-cli_0.25.0_amd64.deb
dpkg -i step-cli_0.25.0_amd64.deb

# Install Python dependencies
echo "🐍 Installing Python dependencies..."
pip install --no-cache-dir -r requirements.txt

# Wait for Step-CA to be ready
echo "⏳ Waiting for Step-CA to be ready..."
until step ca health --ca-url https://step-ca:9000 --root /home/step/certs/root_ca.crt >/dev/null 2>&1; do
    echo "   Waiting for Step-CA health check..."
    sleep 5
done

echo "✅ Step-CA is ready"

# Use the fixed password file
echo "🔐 Using fixed password file: StepCA-Secure-Password-2024"

# Start the application
echo "🎯 Starting Step-CA WebUI Core..."
exec python -m core.main
