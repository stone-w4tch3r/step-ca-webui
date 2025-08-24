#!/usr/bin/env python3
"""
Test OAuth2 Integration for Step-CA WebUI
"""

import requests
import time

def test_oauth2_flow():
    """Test the OAuth2 authentication flow"""
    
    base_url = "http://localhost:8001"
    
    print("🧪 Testing OAuth2 Integration...")
    print(f"📍 Frontend URL: {base_url}")
    print()
    
    # Test 1: Root page should redirect to login
    print("1️⃣ Testing root page redirect...")
    try:
        response = requests.get(f"{base_url}/", allow_redirects=False)
        if response.status_code == 302:
            print("   ✅ Root page redirects to login")
            print(f"   📍 Redirect location: {response.headers.get('Location', 'Unknown')}")
        else:
            print(f"   ❌ Unexpected status: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print()
    
    # Test 2: Login page should redirect to Authentik
    print("2️⃣ Testing login redirect to Authentik...")
    try:
        response = requests.get(f"{base_url}/auth/login", allow_redirects=False)
        if response.status_code == 302:
            print("   ✅ Login redirects to Authentik")
            print(f"   📍 Redirect location: {response.headers.get('Location', 'Unknown')}")
        else:
            print(f"   ❌ Unexpected status: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print()
    
    # Test 3: Dashboard should require authentication
    print("3️⃣ Testing dashboard authentication requirement...")
    try:
        response = requests.get(f"{base_url}/dashboard", allow_redirects=False)
        if response.status_code == 302:
            print("   ✅ Dashboard requires authentication")
            print(f"   📍 Redirect location: {response.headers.get('Location', 'Unknown')}")
        else:
            print(f"   ❌ Unexpected status: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print()
    
    # Test 4: Check if OAuth2 configuration is loaded
    print("4️⃣ Testing OAuth2 configuration...")
    try:
        response = requests.get(f"{base_url}/auth/login")
        if response.status_code == 200:
            print("   ✅ OAuth2 configuration loaded")
        else:
            print(f"   ❌ Unexpected status: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print()
    
    # Test 5: Check Authentik connectivity
    print("5️⃣ Testing Authentik connectivity...")
    try:
        response = requests.get("http://localhost:9001/if/flow/default-authentication-flow/")
        if response.status_code == 200:
            print("   ✅ Authentik is accessible")
        else:
            print(f"   ❌ Authentik status: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print()
    print("🎯 OAuth2 Integration Test Complete!")
    print()
    print("📋 Next Steps:")
    print("1. Open http://localhost:8001 in your browser")
    print("2. You should be redirected to login")
    print("3. Click 'Sign in with Authentik'")
    print("4. Complete authentication in Authentik")
    print("5. You'll be redirected back to Step-CA WebUI")

if __name__ == "__main__":
    test_oauth2_flow()
