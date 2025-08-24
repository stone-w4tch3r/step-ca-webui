#!/usr/bin/env python3
"""
Test Token Endpoint Connectivity
"""

import httpx
import asyncio

async def test_token_endpoint():
    """Test if we can reach the token endpoint"""
    
    print("🧪 Testing Token Endpoint Connectivity...")
    print()
    
    # Test from host
    print("1️⃣ Testing from host (localhost:9001)...")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://localhost:9001/application/o/token/",
                data={"test": "test"}
            )
            print(f"   ✅ Status: {response.status_code}")
            print(f"   📝 Response: {response.text[:100]}...")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print()
    
    # Test from container perspective
    print("2️⃣ Testing from container perspective (authentik-server:9000)...")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://authentik-server:9000/application/o/token/",
                data={"test": "test"}
            )
            print(f"   ✅ Status: {response.status_code}")
            print(f"   📝 Response: {response.text[:100]}...")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print()
    
    # Test with proper OAuth2 data
    print("3️⃣ Testing with proper OAuth2 data...")
    try:
        oauth2_data = {
            "grant_type": "authorization_code",
            "client_id": "JwUWAU6g7FAClIzc1xpB833qHO9aBJk9hvRGWi0c",
            "client_secret": "14zF0SMZZXaKqn7mhpFnCU9bmKXfSUtycMe5BnjBugMxj8fAeGMAucw8UJTVqD013ZWkRRj3yFktzlECLaQT6aE",
            "code": "test_code",
            "redirect_uri": "http://localhost:8001/auth/callback",
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://localhost:9001/application/o/token/",
                data=oauth2_data,
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            print(f"   ✅ Status: {response.status_code}")
            print(f"   📝 Response: {response.text[:200]}...")
    except Exception as e:
        print(f"   ❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_token_endpoint())
