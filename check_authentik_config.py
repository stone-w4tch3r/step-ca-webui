#!/usr/bin/env python3
"""
Check Authentik OAuth2 Provider Configuration
"""

import requests
import json

def check_authentik_config():
    """Check the current Authentik OAuth2 provider configuration"""
    
    # You'll need to get an API token from Authentik
    # Go to: http://localhost:9001/admin/core/token/
    # Create a new token and use it here
    api_token = input("Enter your Authentik API token: ").strip()
    
    if not api_token:
        print("❌ No API token provided")
        return
    
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json"
    }
    
    base_url = "http://localhost:9001"
    
    print("🔍 Checking Authentik OAuth2 Provider Configuration...")
    print()
    
    try:
        # Get OAuth2 providers
        response = requests.get(f"{base_url}/api/v3/providers/oauth2/", headers=headers)
        
        if response.status_code == 200:
            providers = response.json()
            print(f"✅ Found {len(providers)} OAuth2 providers")
            print()
            
            for provider in providers:
                print(f"🔐 Provider: {provider.get('name', 'Unknown')}")
                print(f"   ID: {provider.get('pk', 'Unknown')}")
                print(f"   Client ID: {provider.get('client_id', 'Unknown')}")
                print(f"   Client Type: {provider.get('client_type', 'Unknown')}")
                print(f"   Redirect URIs: {provider.get('redirect_uris', 'Unknown')}")
                print(f"   Scopes: {provider.get('scopes', 'Unknown')}")
                print(f"   Authorization Code Flow: {provider.get('authorization_code_flow', 'Unknown')}")
                print()
        else:
            print(f"❌ Failed to get providers: {response.status_code}")
            print(response.text)
            
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print("📋 Manual Check Instructions:")
    print("1. Go to http://localhost:9001/admin/providers/oauth2/")
    print("2. Click on your OAuth2 provider")
    print("3. Verify these settings:")
    print("   - Client ID: stepca-webui")
    print("   - Client Secret: [your secret]")
    print("   - Redirect URIs: http://localhost:8001/auth/callback")
    print("   - Scopes: openid profile email")
    print("   - Authorization Code Flow: Enabled")

if __name__ == "__main__":
    check_authentik_config()
