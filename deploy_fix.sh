#!/bin/bash
# Deployment fix script for Step-CA WebUI

echo "=== Step-CA WebUI Deployment Fix ==="

# Create .env file with correct configuration
cat > .env << 'EOF'
# Database Configuration
DB_HOST=db
DB_PORT=5432
DB_NAME=stepca_db
DB_USER=stepca_user
DB_PASSWORD=stepca_secure_password

# Step-CA Configuration (Docker)
STEP_CA_URL=https://step-ca:9000
CA_NAME=Step-CA
CA_DNS_NAMES=localhost,step-ca,ca.local,10.0.0.38

# API Configuration
API_PORT=5000
FRONTEND_PORT=8000
CORE_API_URL=http://core:5000

# Logging
LOG_LEVEL=INFO
EOF

echo "✓ Created .env file with Docker Step-CA configuration"

# Stop any existing containers
echo "Stopping existing containers..."
docker-compose down -v

# Remove old volumes to ensure clean state
echo "Cleaning up old volumes..."
docker volume prune -f

# Start services with build
echo "Starting services with updated configuration..."
docker-compose up --build -d

# Wait for services to start
echo "Waiting for services to initialize..."
sleep 60

# Check service status
echo "=== Service Status ==="
docker-compose ps

echo ""
echo "=== Step-CA Initialization Logs ==="
docker-compose logs --tail=30 step-ca

echo ""
echo "=== Core API Logs ==="
docker-compose logs --tail=15 core

echo ""
echo "=== Health Checks ==="
echo "Step-CA Health:"
docker-compose exec -T step-ca step ca health --ca-url https://localhost:9000 --root /home/step/certs/root_ca.crt 2>/dev/null || echo "Step-CA initializing..."

echo ""
echo "Step-CA Root Certificate:"
docker-compose exec -T step-ca ls -la /home/step/certs/ 2>/dev/null || echo "Certificates not ready yet"

echo ""
echo "Core API Status:"
curl -s http://localhost:5000/ca/status | head -c 200 || echo "Core API not ready yet"

echo ""
echo "=== Access URLs ==="
echo "Frontend: http://10.0.0.38:8000"
echo "Core API: http://10.0.0.38:5000/docs"
echo "Step-CA: https://10.0.0.38:9000"

echo ""
echo "=== Next Steps ==="
echo "1. Wait 2-3 minutes for Step-CA to fully initialize"
echo "2. Check Step-CA logs: docker-compose logs step-ca"
echo "3. Access frontend at: http://10.0.0.38:8000"
echo "4. Go to 'Get Started' page - should show CA as 'Running'"
echo "5. Certificate list and root download should now work"
echo "6. All navigation links including /diagnostics should work"
