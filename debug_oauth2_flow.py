#!/usr/bin/env python3
"""
Debug OAuth2 Flow Step by Step
"""

import httpx
import asyncio
import json

async def debug_oauth2_flow():
    """Debug the entire OAuth2 flow"""
    
    print("🔍 Debugging OAuth2 Flow Step by Step...")
    print("=" * 60)
    
    # Step 1: Test login endpoint
    print("\n1️⃣ Testing Login Endpoint...")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://localhost:8001/auth/login", allow_redirects=False)
            print(f"   Status: {response.status_code}")
            print(f"   Redirect Location: {response.headers.get('Location', 'None')}")
            
            if response.status_code == 307:
                redirect_url = response.headers.get('Location', '')
                print(f"   ✅ Login redirects to Authentik")
                
                # Parse the redirect URL
                if 'client_id=' in redirect_url:
                    client_id = redirect_url.split('client_id=')[1].split('&')[0]
                    print(f"   Client ID in redirect: {client_id}")
                
                if 'scope=' in redirect_url:
                    scope = redirect_url.split('scope=')[1].split('&')[0]
                    print(f"   Scope in redirect: {scope}")
                
                if 'state=' in redirect_url:
                    state = redirect_url.split('state=')[1].split('&')[0]
                    print(f"   State in redirect: {state}")
            else:
                print(f"   ❌ Unexpected status: {response.status_code}")
                
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Step 2: Test Authentik authorization endpoint
    print("\n2️⃣ Testing Authentik Authorization Endpoint...")
    try:
        test_params = {
            "client_id": "JwUWAU6g7FAClIzc1xpB833qHO9aBJk9hvRGWi0c",
            "redirect_uri": "http://localhost:8001/auth/callback",
            "scope": "openid profile email",
            "response_type": "code",
            "state": "test_state_123"
        }
        
        query_string = "&".join([f"{k}={v}" for k, v in test_params.items()])
        auth_url = f"http://localhost:9001/application/o/authorize/?{query_string}"
        
        print(f"   Testing URL: {auth_url}")
        
        async with httpx.AsyncClient() as client:
            response = await client.get(auth_url, allow_redirects=False)
            print(f"   Status: {response.status_code}")
            print(f"   Response Type: {response.headers.get('Content-Type', 'Unknown')}")
            
            if response.status_code == 302:
                print(f"   ✅ Authentik redirects to authentication flow")
                print(f"   Redirect Location: {response.headers.get('Location', 'None')}")
            elif response.status_code == 200:
                print(f"   ✅ Authentik shows authorization page")
            else:
                print(f"   ⚠️  Unexpected status: {response.status_code}")
                
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Step 3: Test token endpoint directly
    print("\n3️⃣ Testing Token Endpoint Directly...")
    try:
        token_data = {
            "grant_type": "authorization_code",
            "client_id": "JwUWAU6g7FAClIzc1xpB833qHO9aBJk9hvRGWi0c",
            "client_secret": "14zF0SMZZXaKqn7mhpFnCU9bmKXfSUtycMe5BnjBugMxj8fAeGMAucw8UJTVqD013ZWkRRj3yFktzlECLaQT6aE",
            "code": "test_code_123",
            "redirect_uri": "http://localhost:8001/auth/callback",
        }
        
        print(f"   Token endpoint: http://localhost:9001/application/o/token/")
        print(f"   Client ID: {token_data['client_id']}")
        print(f"   Client Secret: {token_data['client_secret'][:20]}...")
        print(f"   Redirect URI: {token_data['redirect_uri']}")
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://localhost:9001/application/o/token/",
                data=token_data,
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            
            print(f"   Status: {response.status_code}")
            print(f"   Response: {response.text}")
            
            if response.status_code == 400:
                error_data = response.json()
                print(f"   Error Type: {error_data.get('error', 'Unknown')}")
                print(f"   Error Description: {error_data.get('error_description', 'Unknown')}")
                
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Step 4: Test callback endpoint
    print("\n4️⃣ Testing Callback Endpoint...")
    try:
        callback_url = "http://localhost:8001/auth/callback?code=test_code&state=test_state"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(callback_url, allow_redirects=False)
            print(f"   Status: {response.status_code}")
            print(f"   Response: {response.text[:200]}...")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n" + "=" * 60)
    print("🔍 OAuth2 Flow Debug Complete!")
    print("\n📋 Next Steps:")
    print("1. Check the detailed logs above")
    print("2. Look for any error messages")
    print("3. Verify the Client ID and Client Secret match Authentik")
    print("4. Check if the redirect URIs match exactly")

if __name__ == "__main__":
    asyncio.run(debug_oauth2_flow())
