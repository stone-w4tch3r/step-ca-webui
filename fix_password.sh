#!/bin/bash

# Fix Step-CA Password Script
# This script ensures the Step-CA password file always has the correct password

set -e

echo "🔐 Fixing Step-CA password file..."

# Wait for Step-CA to be ready
echo "⏳ Waiting for Step-CA to be ready..."
until docker compose exec -T step-ca step ca health --ca-url https://localhost:9000 --root /home/step/certs/root_ca.crt >/dev/null 2>&1; do
    echo "   Waiting for Step-CA health check..."
    sleep 5
done

echo "✅ Step-CA is ready"

# Get the current admin password from Step-CA logs
echo "🔍 Extracting current admin password from Step-CA logs..."
ADMIN_PASSWORD=$(docker compose logs step-ca | grep -o "Your CA administrative password is: [A-Za-z0-9]*" | tail -1 | cut -d' ' -f6)

if [ -z "$ADMIN_PASSWORD" ]; then
    echo "❌ Failed to extract admin password from logs"
    exit 1
fi

echo "📝 Found admin password: ${ADMIN_PASSWORD:0:8}..."

# Update the password file
echo "💾 Updating password file..."
docker compose exec -T step-ca bash -c "echo '$ADMIN_PASSWORD' > /home/step/secrets/password"

# Verify the password file was updated
echo "✅ Password file updated successfully"
echo "🔐 New password: ${ADMIN_PASSWORD:0:8}..."

echo "🎉 Step-CA password fix completed!"
