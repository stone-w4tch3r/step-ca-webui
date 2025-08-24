#!/usr/bin/env python3
"""
Simple OAuth2 Configuration Check for Step-CA WebUI
"""

import requests
import os
import json

def check_oauth2_config():
    """Check OAuth2 configuration using environment variables"""
    
    print("🔍 Checking OAuth2 Configuration...")
    print()
    
    # Check environment variables
    print("📋 Environment Variables:")
    print(f"   AUTHENTIK_URL: {os.getenv('AUTHENTIK_URL', 'Not set')}")
    print(f"   AUTHENTIK_CLIENT_ID: {os.getenv('AUTHENTIK_CLIENT_ID', 'Not set')}")
    print(f"   AUTHENTIK_CLIENT_SECRET: {os.getenv('AUTHENTIK_CLIENT_SECRET', 'Not set')[:10]}..." if os.getenv('AUTHENTIK_CLIENT_SECRET') else 'Not set')
    print(f"   OAUTH2_REDIRECT_URI: {os.getenv('OAUTH2_REDIRECT_URI', 'Not set')}")
    print()
    
    # Test Authentik connectivity
    print("🌐 Testing Authentik Connectivity...")
    try:
        response = requests.get("http://localhost:9001/if/flow/default-authentication-flow/")
        if response.status_code == 200:
            print("   ✅ Authentik is accessible")
        else:
            print(f"   ❌ Authentik status: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Cannot connect to Authentik: {e}")
    
    print()
    
    # Test Step-CA WebUI OAuth2 endpoints
    print("🔐 Testing Step-CA WebUI OAuth2 Endpoints...")
    
    # Test login redirect
    try:
        response = requests.get("http://localhost:8001/auth/login", allow_redirects=False)
        if response.status_code == 302:
            print("   ✅ Login redirects to Authentik")
            print(f"   📍 Redirect location: {response.headers.get('Location', 'Unknown')}")
        else:
            print(f"   ❌ Login status: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Login endpoint error: {e}")
    
    # Test callback endpoint
    try:
        response = requests.get("http://localhost:8001/auth/callback?code=test&state=test")
        if response.status_code == 400:
            print("   ✅ Callback endpoint working (returns 400 for invalid state - expected)")
        else:
            print(f"   ⚠️  Callback status: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Callback endpoint error: {e}")
    
    print()
    
    # Check if OAuth2 provider exists by looking at the redirect URL
    print("🔍 Analyzing OAuth2 Provider Configuration...")
    try:
        login_response = requests.get("http://localhost:8001/auth/login", allow_redirects=False)
        if login_response.status_code == 302:
            redirect_url = login_response.headers.get('Location', '')
            print(f"   📍 Login redirects to: {redirect_url}")
            
            if 'localhost:9001' in redirect_url:
                print("   ✅ Redirect URL points to correct Authentik instance")
            else:
                print("   ❌ Redirect URL points to wrong location")
                
            if 'stepca-webui' in redirect_url:
                print("   ✅ Client ID found in redirect URL")
            else:
                print("   ❌ Client ID not found in redirect URL")
                
            if 'openid%20profile%20email' in redirect_url:
                print("   ✅ Scopes found in redirect URL")
            else:
                print("   ❌ Scopes not found in redirect URL")
        else:
            print(f"   ❌ Login not redirecting: {login_response.status_code}")
    except Exception as e:
        print(f"   ❌ Error analyzing redirect: {e}")
    
    print()
    print("📋 Manual Verification Steps:")
    print("1. Go to http://localhost:9001/admin/providers/oauth2/")
    print("2. Click on your OAuth2 provider")
    print("3. Verify these settings:")
    print("   - Client ID: stepca-webui")
    print("   - Redirect URIs: http://localhost:8001/auth/callback")
    print("   - Scopes: openid profile email")
    print("   - Authorization Code Flow: Enabled")

if __name__ == "__main__":
    check_oauth2_config()
