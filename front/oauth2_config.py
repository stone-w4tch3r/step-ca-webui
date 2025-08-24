"""
OAuth2 Configuration for Authentik Integration
"""

import os
from typing import Optional

class OAuth2Config:
    """OAuth2 configuration for Authentik"""
    
    def __init__(self):
        self.client_id = os.getenv("AUTHENTIK_CLIENT_ID", "stepca-webui")
        self.client_secret = os.getenv("AUTHENTIK_CLIENT_SECRET", "")
        self.authentik_url = os.getenv("AUTHENTIK_URL", "http://localhost:9001")
        self.redirect_uri = os.getenv("OAUTH2_REDIRECT_URI", "http://localhost:8001/auth/callback")
        self.scope = os.getenv("OAUTH2_SCOPE", "openid profile email")
        
        # OAuth2 endpoints - use internal Docker network for backend calls, external for frontend redirects
        self.authorization_endpoint = f"{self.authentik_url}/application/o/authorize/"
        self.token_endpoint = "http://authentik-server:9000/application/o/token/"
        self.userinfo_endpoint = "http://authentik-server:9000/application/o/userinfo/"
        self.jwks_endpoint = "http://authentik-server:9000/application/o/stepca-webui/jwks/"
        
        # Session configuration
        self.session_secret = os.getenv("SESSION_SECRET", "your-super-secret-session-key-change-this")
        self.session_cookie_name = "stepca_session"
        self.session_max_age = 3600 * 24 * 7  # 7 days
        
    @property
    def is_configured(self) -> bool:
        """Check if OAuth2 is properly configured"""
        return all([
            self.client_id,
            self.client_secret,
            self.authentik_url,
            self.redirect_uri
        ])
    
    def get_authorization_url(self, state: str) -> str:
        """Generate OAuth2 authorization URL"""
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "scope": self.scope,
            "response_type": "code",
            "state": state,
        }
        
        query_string = "&".join([f"{k}={v}" for k, v in params.items()])
        return f"{self.authorization_endpoint}?{query_string}"

# Global OAuth2 configuration instance
oauth2_config = OAuth2Config()
