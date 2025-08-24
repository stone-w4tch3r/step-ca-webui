#!/usr/bin/env python3
"""
Authentik Configuration Script for Step-CA WebUI
This script helps configure Authentik with the necessary OAuth2 provider and application.
"""

import os
import requests
import json
from urllib.parse import urljoin

# Configuration
AUTHENTIK_URL = "http://localhost:9001"
AUTHENTIK_TOKEN = os.getenv("AUTHENTIK_TOKEN", "your-authentik-api-token-here")
CLIENT_SECRET = os.getenv("AUTHENTIK_CLIENT_SECRET", "your-client-secret-here")

def get_auth_headers():
    """Get authentication headers for Authentik API"""
    return {
        "Authorization": f"Bearer {AUTHENTIK_TOKEN}",
        "Content-Type": "application/json"
    }

def create_oauth2_provider():
    """Create OAuth2 provider for Step-CA WebUI"""
    provider_data = {
        "name": "Step-CA WebUI OAuth2",
        "client_type": "confidential",
        "client_id": "stepca-webui",
        "client_secret": CLIENT_SECRET,
        "redirect_uris": "http://localhost:8001/auth/callback",
        "scopes": ["openid", "profile", "email"],
        "authorization_code_flow": True,
        "implicit_flow": False,
        "include_in_clients": True
    }
    
    url = urljoin(AUTHENTIK_URL, "/api/v3/providers/oauth2/")
    response = requests.post(url, json=provider_data, headers=get_auth_headers())
    
    if response.status_code == 201:
        print("✅ OAuth2 Provider created successfully")
        return response.json()
    else:
        print(f"❌ Failed to create OAuth2 provider: {response.status_code}")
        print(response.text)
        return None

def create_application(provider_id):
    """Create application for Step-CA WebUI"""
    app_data = {
        "name": "Step-CA WebUI",
        "slug": "stepca-webui",
        "provider": provider_id,
        "launch_url": "http://localhost:8001",
        "meta_launch_url": "http://localhost:8001",
        "meta_description": "Web-based interface for managing Step-CA Certificate Authority",
        "meta_icon": "",
        "meta_publisher": "Step-CA WebUI",
        "policy_engine_mode": "any",
        "group": None
    }
    
    url = urljoin(AUTHENTIK_URL, "/api/v3/core/applications/")
    response = requests.post(url, json=app_data, headers=get_auth_headers())
    
    if response.status_code == 201:
        print("✅ Application created successfully")
        return response.json()
    else:
        print(f"❌ Failed to create application: {response.status_code}")
        print(response.text)
        return None

def create_groups():
    """Create default groups for Step-CA WebUI"""
    groups = [
        {
            "name": "Step-CA Admins",
            "slug": "stepca-admins",
            "description": "Full access to all Step-CA WebUI features"
        },
        {
            "name": "Step-CA Operators", 
            "slug": "stepca-operators",
            "description": "Certificate management and viewing access"
        },
        {
            "name": "Step-CA Viewers",
            "slug": "stepca-viewers", 
            "description": "Read-only access to certificates and logs"
        }
    ]
    
    created_groups = []
    for group_data in groups:
        url = urljoin(AUTHENTIK_URL, "/api/v3/core/groups/")
        response = requests.post(url, json=group_data, headers=get_auth_headers())
        
        if response.status_code == 201:
            print(f"✅ Group '{group_data['name']}' created successfully")
            created_groups.append(response.json())
        else:
            print(f"❌ Failed to create group '{group_data['name']}': {response.status_code}")
    
    return created_groups

def main():
    """Main configuration function"""
    print("🚀 Configuring Authentik for Step-CA WebUI...")
    print(f"📡 Connecting to Authentik at: {AUTHENTIK_URL}")
    print()
    
    # Check if we have the required token
    if AUTHENTIK_TOKEN == "your-authentik-api-token-here":
        print("❌ Please set AUTHENTIK_TOKEN environment variable")
        print("   export AUTHENTIK_TOKEN='your-actual-token'")
        return
    
    # Check if we have the client secret
    if CLIENT_SECRET == "your-client-secret-here":
        print("❌ Please set AUTHENTIK_CLIENT_SECRET environment variable")
        print("   export AUTHENTIK_CLIENT_SECRET='your-actual-secret'")
        return
    
    try:
        # Test connection
        response = requests.get(urljoin(AUTHENTIK_URL, "/api/v3/root/config/"), headers=get_auth_headers())
        if response.status_code != 200:
            print("❌ Cannot connect to Authentik API")
            print("   Make sure Authentik is running and the token is correct")
            return
        
        print("✅ Connected to Authentik API successfully")
        print()
        
        # Create groups
        print("👥 Creating user groups...")
        groups = create_groups()
        print()
        
        # Create OAuth2 provider
        print("🔐 Creating OAuth2 provider...")
        provider = create_oauth2_provider()
        if not provider:
            return
        print()
        
        # Create application
        print("📱 Creating application...")
        app = create_application(provider["pk"])
        if not app:
            return
        print()
        
        print("🎉 Configuration completed successfully!")
        print()
        print("📋 Next steps:")
        print("1. Go to http://localhost:9001/admin/core/application/")
        print("2. Verify the 'Step-CA WebUI' application exists")
        print("3. Go to http://localhost:9001/admin/core/group/")
        print("4. Verify the groups were created")
        print("5. Create users and assign them to appropriate groups")
        print()
        print("🌐 Your Step-CA WebUI will now use Authentik for authentication!")
        
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to Authentik")
        print("   Make sure Authentik is running at:", AUTHENTIK_URL)
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
