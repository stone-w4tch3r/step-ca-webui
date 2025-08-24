#!/bin/bash

echo "🚀 Setting up Authentik integration with Step-CA WebUI..."
echo ""

# Check if docker compose is running
if ! docker compose ps | grep -q "authentik-server"; then
    echo "📦 Starting Authentik services..."
    docker compose up -d redis authentik-server authentik-worker
    
    echo "⏳ Waiting for Authentik to be ready..."
    sleep 30
    
    echo "✅ Authentik services started!"
    echo ""
fi

echo "🌐 Authentik is now accessible at:"
echo "   - HTTP:  http://localhost:9001"
echo "   - HTTPS: https://localhost:9444"
echo ""

echo "🔧 Next steps to complete Authentik setup:"
echo "1. Open http://localhost:9001/if/flow/initial-setup/"
echo "2. Create your admin user (akadmin)"
echo "3. Create an OAuth2/OIDC provider for Step-CA WebUI"
echo "4. Configure the provider with these settings:"
echo "   - Client ID: stepca-webui"
echo "   - Client Secret: $(grep AUTHENTIK_CLIENT_SECRET .env | cut -d'=' -f2)"
echo "   - Redirect URIs: http://localhost:8001/auth/callback"
echo ""

echo "📋 To start the complete stack:"
echo "   docker compose up -d"
echo ""

echo "🔍 To check service status:"
echo "   docker compose ps"
echo ""

echo "📝 To view logs:"
echo "   docker compose logs authentik-server"
echo "   docker compose logs frontend"
echo ""
