"""
OAuth2 Service for Authentik Integration
Handles OAuth2 authentication flows, token exchange, and user validation
"""

import secrets
import httpx
from typing import Optional, Dict, Any
from urllib.parse import parse_qs, urlparse
from .oauth2_config import oauth2_config

class OAuth2Service:
    """Service for handling OAuth2 operations with Authentik"""
    
    def __init__(self):
        self.config = oauth2_config
        
    def generate_state(self) -> str:
        """Generate a random state parameter for OAuth2"""
        return secrets.token_urlsafe(32)
    
    def get_authorization_url(self, state: str) -> str:
        """Get the OAuth2 authorization URL"""
        return self.config.get_authorization_url(state)
    
    async def exchange_code_for_token(self, authorization_code: str) -> Optional[Dict[str, Any]]:
        """Exchange authorization code for access token"""
        print(f"🔄 Starting token exchange...")
        print(f"   Client ID: {self.config.client_id}")
        print(f"   Client Secret: {self.config.client_secret[:20]}..." if self.config.client_secret else 'Not set')
        print(f"   Redirect URI: {self.config.redirect_uri}")
        print(f"   Token endpoint: {self.config.token_endpoint}")
        print(f"   Authorization Code: {authorization_code[:10]}...")
        
        if not self.config.is_configured:
            print(f"❌ OAuth2 not properly configured")
            return None
            
        token_data = {
            "grant_type": "authorization_code",
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
            "code": authorization_code,
            "redirect_uri": self.config.redirect_uri,
        }
        
        print(f"📤 Sending token request...")
        print(f"   Grant type: {token_data['grant_type']}")
        print(f"   Code length: {len(authorization_code)}")
        print(f"   Full token data: {token_data}")
        
        async with httpx.AsyncClient() as client:
            try:
                print(f"🌐 Making HTTP POST request to: {self.config.token_endpoint}")
                print(f"   Headers: {{'Content-Type': 'application/x-www-form-urlencoded'}}")
                
                response = await client.post(
                    self.config.token_endpoint,
                    data=token_data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=30.0
                )
                
                print(f"📥 Token response received:")
                print(f"   Status: {response.status_code}")
                print(f"   Headers: {dict(response.headers)}")
                print(f"   Body: {response.text}")
                
                if response.status_code == 200:
                    token_response = response.json()
                    print(f"✅ Token exchange successful")
                    print(f"   Response keys: {list(token_response.keys())}")
                    return token_response
                else:
                    print(f"❌ Token exchange failed: {response.status_code}")
                    print(f"   Error response: {response.text}")
                    return None
                    
            except Exception as e:
                print(f"❌ Error during token exchange: {e}")
                print(f"   Exception type: {type(e).__name__}")
                import traceback
                print(f"   Traceback: {traceback.format_exc()}")
                return None
    
    async def get_user_info(self, access_token: str) -> Optional[Dict[str, Any]]:
        """Get user information from Authentik"""
        if not self.config.is_configured:
            return None
            
        headers = {"Authorization": f"Bearer {access_token}"}
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    self.config.userinfo_endpoint,
                    headers=headers
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    print(f"Failed to get user info: {response.status_code}")
                    return None
                    
            except Exception as e:
                print(f"Error getting user info: {e}")
                return None
    
    def validate_token(self, token_data: Dict[str, Any]) -> bool:
        """Basic token validation"""
        required_fields = ["access_token", "token_type"]
        return all(field in token_data for field in required_fields)
    
    def extract_user_from_token(self, token_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract user information from token data"""
        if not self.validate_token(token_data):
            return None
            
        # For now, return basic token info
        # In a real implementation, you'd decode JWT tokens
        return {
            "access_token": token_data.get("access_token"),
            "token_type": token_data.get("token_type"),
            "expires_in": token_data.get("expires_in"),
            "scope": token_data.get("scope"),
        }

# Global OAuth2 service instance
oauth2_service = OAuth2Service()
