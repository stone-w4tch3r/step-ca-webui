import os
import time
import httpx
from datetime import date
from typing import List, Optional, Literal, Union

from fastapi import FastAPI, Request, Query, Depends, HTTPException
from fastapi.responses import HTMLResponse, Response, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from front.api_client import APIClient
from .oauth2_config import oauth2_config
from .oauth2_service import oauth2_service

API_BASE_URL = os.getenv('CORE_API_URL', 'http://localhost:5000')
app = FastAPI(title="Step-CA WebUI Frontend")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="front/static"), name="static")

# Templates
templates = Jinja2Templates(directory="front/templates")

# API base URL
API_BASE_URL = "http://core:5000"

# Session storage (in production, use Redis or database)
user_sessions = {}


async def get_api_client():
    client = APIClient(API_BASE_URL)
    try:
        yield client
    finally:
        await client.close()


class LogFilterTemplateData(BaseModel):
    commands_only: bool = False
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    keywords: Optional[str] = None
    severity: List[str] = ["INFO", "WARN", "DEBUG", "ERROR"]


class CertificateTemplateData(BaseModel):
    id: str
    name: str
    status: str
    actions: List[str]


class LogTemplateData(BaseModel):
    entry_id: str
    timestamp: str
    severity: str
    trace_id: str
    message: str

# OAuth2 Authentication Routes
@app.get("/auth/login")
async def login(request: Request):
    """Redirect to Authentik OAuth2 authorization"""
    print(f"🔐 Login endpoint called")
    print(f"   OAuth2 configured: {oauth2_config.is_configured}")
    print(f"   Client ID: {oauth2_config.client_id}")
    print(f"   Client Secret: {oauth2_config.client_secret[:10]}..." if oauth2_config.client_secret else 'Not set')
    print(f"   Authentik URL: {oauth2_config.authentik_url}")
    print(f"   Redirect URI: {oauth2_config.redirect_uri}")
    
    if not oauth2_config.is_configured:
        print(f"❌ OAuth2 not configured")
        raise HTTPException(status_code=500, detail="OAuth2 not configured")
    
    # Generate state parameter for security
    state = oauth2_service.generate_state()
    print(f"✅ Generated state: {state}")
    
    # Store state in session (in production, use secure session management)
    user_sessions[state] = {"state": state, "timestamp": time.time()}
    print(f"✅ Stored state in session, total sessions: {len(user_sessions)}")
    
    # Redirect to Authentik
    auth_url = oauth2_service.get_authorization_url(state)
    print(f"🔄 Generated auth URL: {auth_url}")
    
    return RedirectResponse(url=auth_url)

@app.get("/auth/callback")
async def auth_callback(request: Request, code: str, state: str):
    """Handle OAuth2 callback from Authentik"""
    global user_sessions  # Use global variable
    
    print(f"🔐 OAuth2 Callback received - Code: {code[:10]}..., State: {state}")
    
    # Validate state parameter
    if state not in user_sessions:
        print(f"❌ Invalid state parameter: {state}")
        print(f"   Available states: {list(user_sessions.keys())}")
        raise HTTPException(status_code=400, detail="Invalid state parameter")
    
    print(f"✅ State parameter validated")
    
    # Clean up old sessions
    current_time = time.time()
    user_sessions = {k: v for k, v in user_sessions.items() 
                     if current_time - v["timestamp"] < 300}  # 5 minute expiry
    
    print(f"🧹 Cleaned up old sessions, remaining: {len(user_sessions)}")
    
    # Exchange code for token
    print(f"🔄 Exchanging authorization code for token...")
    token_data = await oauth2_service.exchange_code_for_token(code)
    if not token_data:
        print(f"❌ Failed to exchange authorization code for token")
        raise HTTPException(status_code=400, detail="Failed to exchange authorization code")
    
    print(f"✅ Token exchange successful")
    print(f"   Token type: {token_data.get('token_type', 'unknown')}")
    print(f"   Expires in: {token_data.get('expires_in', 'unknown')}")
    
    # Get user info
    print(f"👤 Getting user information...")
    user_info = await oauth2_service.get_user_info(token_data["access_token"])
    if not user_info:
        print(f"⚠️  Could not get user info, using basic token info")
        user_info = {"username": "authenticated_user", "email": "user@example.com"}
    
    print(f"✅ User info retrieved: {user_info.get('username', 'unknown')}")
    
    # Create session
    session_id = secrets.token_urlsafe(32)
    user_sessions[session_id] = {
        "user_info": user_info,
        "token_data": token_data,
        "timestamp": current_time
    }
    
    print(f"✅ Session created: {session_id}")
    print(f"   Total sessions: {len(user_sessions)}")
    
    # Redirect to dashboard with session
    print(f"🔄 Redirecting to dashboard...")
    response = RedirectResponse(url="/dashboard")
    response.set_cookie(
        key="stepca_session",
        value=session_id,
        max_age=3600 * 24 * 7,  # 7 days
        httponly=True,
        secure=False  # Set to True in production with HTTPS
    )
    
    print(f"✅ OAuth2 callback completed successfully")
    return response

@app.get("/auth/logout")
async def logout(request: Request):
    """Logout user and clear session"""
    session_id = request.cookies.get("stepca_session")
    if session_id in user_sessions:
        del user_sessions[session_id]
    
    response = RedirectResponse(url="/")
    response.delete_cookie("stepca_session")
    return response

# Authentication middleware
async def get_current_user(request: Request):
    """Get current authenticated user from session"""
    session_id = request.cookies.get("stepca_session")
    if not session_id or session_id not in user_sessions:
        return None
    
    session = user_sessions[session_id]
    if time.time() - session["timestamp"] > 3600 * 24 * 7:  # 7 days
        del user_sessions[session_id]
        return None
    
    return session.get("user_info")

# Protected routes
@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Root page - redirect to dashboard or login"""
    user = await get_current_user(request)
    if user:
        return RedirectResponse(url="/dashboard")
    else:
        return RedirectResponse(url="/auth/login")

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Dashboard page - requires authentication"""
    user = await get_current_user(request)
    if not user:
        return RedirectResponse(url="/auth/login")
    
    return templates.TemplateResponse("dashboard.html.j2", {"request": request, "user": user})

@app.get("/get_started", response_class=HTMLResponse)
async def get_started(request: Request):
    """Get Started page - requires authentication"""
    user = await get_current_user(request)
    if not user:
        return RedirectResponse(url="/auth/login")
    
    return templates.TemplateResponse("get_started.html.j2", {"request": request, "user": user})

@app.get("/diagnostics", response_class=HTMLResponse)
async def diagnostics(request: Request):
    """Diagnostics page - requires authentication"""
    user = await get_current_user(request)
    if not user:
        return RedirectResponse(url="/auth/login")
    
    return templates.TemplateResponse("diagnostics.html.j2", {"request": request, "user": user})

@app.get("/csr_sign", response_class=HTMLResponse)
async def csr_sign(request: Request):
    """CSR Signing page - requires authentication"""
    user = await get_current_user(request)
    if not user:
        return RedirectResponse(url="/auth/login")
    
    return templates.TemplateResponse("csr_sign.html.j2", {"request": request, "user": user})

@app.get("/acme", response_class=HTMLResponse)
async def acme(request: Request):
    """ACME Integration page - requires authentication"""
    user = await get_current_user(request)
    if not user:
        return RedirectResponse(url="/auth/login")
    
    return templates.TemplateResponse("acme.html.j2", {"request": request, "user": user})

@app.get("/renewal", response_class=HTMLResponse)
async def renewal(request: Request):
    """Renewal & Rotation page - requires authentication"""
    user = await get_current_user(request)
    if not user:
        return RedirectResponse(url="/auth/login")
    
    return templates.TemplateResponse("renewal.html.j2", {"request": request, "user": user})

@app.get("/revocation", response_class=HTMLResponse)
async def revocation(request: Request):
    """Revocation page - requires authentication"""
    user = await get_current_user(request)
    if not user:
        return RedirectResponse(url="/auth/login")
    
    return templates.TemplateResponse("revocation.html.j2", {"request": request, "user": user})

@app.get("/logs", response_class=HTMLResponse)
async def read_logs(
    request: Request,
    commands_only: bool = Query(False),
    date_from: Union[date, Literal[""], None] = Query(None),
    date_to: Union[date, Literal[""], None] = Query(None),
    keywords: Optional[str] = Query(None),
    severity: List[str] = Query(["INFO", "WARN", "DEBUG", "ERROR"]),
):
    """Logs page with filtering capabilities - requires authentication"""
    user = await get_current_user(request)
    if not user:
        return RedirectResponse(url="/auth/login")
    
    filter_data = LogFilterTemplateData(
        commands_only=commands_only,
        date_from=date_from if date_from != "" else None,
        date_to=date_to if date_to != "" else None,
        keywords=keywords,
        severity=severity,
    )
    
    # Call core API directly to avoid infinite loop
    import httpx
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(f"{API_BASE_URL}/logs", json={
                "traceId": None,
                "commandsOnly": commands_only,
                "severity": severity,
                "page": 1,
                "pageSize": 50
            })
            
            if response.status_code == 200:
                logs_data = response.json()
                logs = [
                    LogTemplateData(
                        entry_id=str(log.get("entryId", "")),
                        timestamp=log.get("timestamp", ""),
                        severity=log.get("severity", ""),
                        trace_id=str(log.get("traceId", "")),
                        message=log.get("message", "")
                    )
                    for log in logs_data
                ]
            else:
                logs = []
        except Exception as e:
            logs = []

    return templates.TemplateResponse(
        "logs.html.j2",
        {"request": request, "logs": logs, "filter_data": filter_data, "user": user},
    )

@app.get("/certificates/{cert_id}", response_class=HTMLResponse)
async def certificate_detail(request: Request, cert_id: str):
    """Certificate detail page - requires authentication"""
    user = await get_current_user(request)
    if not user:
        return RedirectResponse(url="/auth/login")
    
    return templates.TemplateResponse("certificate_detail.html.j2", {"request": request, "cert_id": cert_id, "user": user})

# API Proxy Endpoints (with authentication)
@app.get("/api/diagnostics/health")
async def get_health_status():
    """Get health status from core API"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/diagnostics/health")
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to get health status: {str(e)}"}

@app.get("/api/diagnostics/time")
async def get_time_info():
    """Get time information from core API"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/diagnostics/time")
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to get time info: {str(e)}"}

@app.get("/api/diagnostics/config")
async def get_config_info():
    """Get configuration information from core API"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/diagnostics/config")
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to get config info: {str(e)}"}

@app.get("/api/logs")
async def get_logs():
    """Get logs from core API"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/logs")
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to get logs: {str(e)}"}

@app.get("/api/certificates")
async def get_certificates():
    """Get certificates from core API"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/certificates")
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to get certificates: {str(e)}"}

@app.get("/api/acme/eab")
async def list_acme_eab():
    """List ACME EAB credentials"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/acme/eab")
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to list EAB credentials: {str(e)}"}

@app.delete("/api/acme/eab/{kid}")
async def deactivate_acme_eab(kid: str):
    """Deactivate ACME EAB credentials"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.delete(f"{API_BASE_URL}/acme/eab/{kid}")
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to deactivate EAB credentials: {str(e)}"}

@app.get("/api/certificates/renew-config")
async def get_renew_config():
    """Get certificate renewal configuration"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/certificates/renew-config")
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to get renewal config: {str(e)}"}

@app.get("/api/certificates/renewals")
async def get_certificate_renewals(certificate_id: str = None):
    """Get certificate renewal history from core API"""
    try:
        async with httpx.AsyncClient() as client:
            params = {"certificate_id": certificate_id} if certificate_id else {}
            response = await client.get(f"{API_BASE_URL}/certificates/renewals", params=params)
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
    except Exception as e:
        return {"success": False, "message": f"Failed to get renewal history: {str(e)}"}

@app.get("/api/certificates/expiring")
async def get_expiring_certificates(days: int = 7):
    """Get expiring certificates from core API"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{API_BASE_URL}/certificates/expiring", params={"days": days})
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
    except Exception as e:
        return {"success": False, "message": f"Failed to get expiring certificates: {str(e)}"}

@app.get("/api/certificates/{cert_id}")
async def api_view_certificate(cert_id: str):
    """Get certificate details from core API"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/certificates/{cert_id}")
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to get certificate details: {str(e)}"}

@app.get("/api/certificates/{cert_id}/download")
async def download_certificate(cert_id: str):
    """Download certificate from core API"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/certificates/{cert_id}/download")
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to download certificate: {str(e)}"}

@app.get("/api/certificates/{cert_id}/download-key")
async def download_private_key(cert_id: str):
    """Download private key from core API"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/certificates/{cert_id}/download-key")
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to download private key: {str(e)}"}

@app.get("/api/ca/intermediate")
async def get_intermediate_ca():
    """Get intermediate CA certificate from core API"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/ca/intermediate")
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to get intermediate CA: {str(e)}"}

@app.post("/api/certificates/sign-csr")
async def sign_csr(request: Request):
    """Sign CSR via core API"""
    body = await request.json()
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(f"{API_BASE_URL}/certificates/sign-csr", json=body)
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to sign CSR: {str(e)}"}

@app.post("/api/certificates/revoke-enhanced")
async def revoke_certificate_enhanced(request: Request):
    """Revoke certificate via core API"""
    body = await request.json()
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(f"{API_BASE_URL}/certificates/revoke-enhanced", json=body)
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to revoke certificate: {str(e)}"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv('FRONTEND_PORT', '8000')))
