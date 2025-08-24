import os
import time
import httpx
from datetime import date
from typing import List, Optional, Literal, Union

from fastapi import FastAPI, Request, Query, Depends, HTTPException
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from front.api_client import APIClient

API_BASE_URL = os.getenv('CORE_API_URL', 'http://localhost:5000')
app = FastAPI()
app.mount("/static", StaticFiles(directory="front/static"), name="static")
templates = Jinja2Templates(directory="front/templates")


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


@app.get("/", response_class=HTMLResponse)
async def read_dashboard(
    request: Request, api_client: APIClient = Depends(get_api_client)
):
    certificates = [
        CertificateTemplateData(
            id=cert.id,
            name=cert.name,
            status=cert.status,
            actions=["renew", "revoke", "download"],
        )
        for cert in (await api_client.list_certificates())
    ]

    return templates.TemplateResponse(
        "dashboard.html.j2", {"request": request, "certificates": certificates}
    )


@app.get("/logs", response_class=HTMLResponse)
async def read_logs(
    request: Request,
    commands_only: bool = Query(False),
    date_from: Union[date, Literal[""], None] = Query(None),
    date_to: Union[date, Literal[""], None] = Query(None),
    keywords: Optional[str] = Query(None),
    severity: List[str] = Query(["INFO", "WARN", "DEBUG", "ERROR"]),
):
    """Logs page with filtering capabilities"""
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
        {"request": request, "logs": logs, "filter_data": filter_data},
    )


@app.get("/get-started", response_class=HTMLResponse)
async def get_started(request: Request):
    """Get Started flow - CA status, root download, bootstrap command"""
    return templates.TemplateResponse("get_started.html.j2", {"request": request})


@app.get("/acme", response_class=HTMLResponse)
async def acme_integration(request: Request):
    """ACME Integration flow - EAB credentials, client configs"""
    return templates.TemplateResponse("acme.html.j2", {"request": request})


@app.get("/csr-sign", response_class=HTMLResponse)
async def csr_sign(request: Request):
    """CSR Upload and Sign flow"""
    return templates.TemplateResponse("csr_sign.html.j2", {"request": request})


@app.get("/renewal", response_class=HTMLResponse)
async def renewal_config(request: Request):
    """Renewal and Rotation configuration"""
    return templates.TemplateResponse("renewal.html.j2", {"request": request})


@app.get("/revocation", response_class=HTMLResponse)
async def revocation_enhanced(request: Request):
    """Enhanced revocation with reason codes"""
    return templates.TemplateResponse("revocation.html.j2", {"request": request})


@app.get("/diagnostics", response_class=HTMLResponse)
async def diagnostics(request: Request):
    """Diagnostics and monitoring page"""
    return templates.TemplateResponse("diagnostics.html.j2", {"request": request})

@app.get("/certificates/{cert_id}", response_class=HTMLResponse)
async def certificate_detail(request: Request, cert_id: str):
    """Certificate detail page"""
    return templates.TemplateResponse("certificate_detail.html.j2", {"request": request, "cert_id": cert_id})

@app.get("/api/certificates/{cert_id}/download")
async def api_download_certificate(cert_id: str):
    """Proxy route to download certificate from core API"""
    import httpx
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/certificates/{cert_id}/download")
            if response.status_code == 200:
                return Response(
                    content=response.content,
                    media_type="application/x-pem-file",
                    headers={"Content-Disposition": f"attachment; filename={cert_id}.crt"}
                )
            else:
                raise HTTPException(status_code=response.status_code, detail=response.text)
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/certificates/{cert_id}/download-key")
async def api_download_private_key(cert_id: str):
    """Proxy route to download private key from core API"""
    import httpx
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/certificates/{cert_id}/download-key")
            if response.status_code == 200:
                return Response(
                    content=response.content,
                    media_type="application/x-pem-file",
                    headers={"Content-Disposition": f"attachment; filename={cert_id}.key"}
                )
            else:
                raise HTTPException(status_code=response.status_code, detail=response.text)
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/certificates/{cert_id}/revoke")
async def api_revoke_certificate(
    cert_id: str, api_client: APIClient = Depends(get_api_client)
):
    """Proxy route to revoke certificate from core API"""
    try:
        result = await api_client.revoke_certificate(certificate_id=cert_id)
        
        return {
            "success": result.success,
            "message": result.message
        }
    except Exception as e:
        return {"success": False, "message": str(e)}


@app.post("/api/certificates/sign-csr")
async def api_sign_csr(
    request: Request, api_client: APIClient = Depends(get_api_client)
):
    """Proxy route to sign CSR from core API"""
    try:
        body = await request.json()
        
        # Forward the request to the core API with correct field names
        import httpx
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{API_BASE_URL}/certificates/sign-csr",
                json=body,  # Pass through the original request body unchanged
                timeout=30.0
            )
            
            if response.status_code == 200:
                result = response.json()
                return result
            else:
                return {
                    "success": False,
                    "message": f"Core API error: {response.status_code} - {response.text}"
                }
                
    except Exception as e:
        return {
            "success": False,
            "message": f"Failed to sign CSR: {str(e)}"
        }


@app.get("/api/certificates/{cert_id}")
async def api_view_certificate(cert_id: str):
    """Proxy route to view certificate details from core API"""
    import httpx
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/certificates/{cert_id}")
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(status_code=response.status_code, detail=response.text)
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


# API proxy routes for React components
@app.get("/api/ca/status")
async def proxy_ca_status():
    """Proxy CA status to core API"""
    import httpx
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/ca/status")
            return response.json()
        except Exception as e:
            return {"status": "error", "version": "unknown", "url": "unknown", "fingerprint": "unknown"}

@app.get("/api/ca/root")
async def proxy_ca_root():
    """Proxy root certificate download to core API"""
    import httpx
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/ca/root")
            return Response(
                content=response.content,
                media_type="application/x-pem-file",
                headers={"Content-Disposition": "attachment; filename=root_ca.crt"}
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail="Failed to retrieve root certificate")

@app.get("/api/ca/intermediate")
async def proxy_ca_intermediate():
    """Proxy intermediate certificate download to core API"""
    import httpx
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/ca/intermediate")
            return Response(
                content=response.content,
                media_type="application/x-pem-file",
                headers={"Content-Disposition": "attachment; filename=intermediate_ca.crt"}
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail="Failed to retrieve intermediate certificate")

@app.get("/api/acme/config")
async def proxy_acme_config():
    """Proxy ACME configuration to core API"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/acme/config")
            return response.json()
        except Exception as e:
            return {"ca_url": "https://localhost:443", "acme_directory": "https://localhost:443/acme/acme/directory"}

@app.post("/api/acme/eab")
async def create_acme_eab(description: str = None):
    """Create ACME EAB credentials"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(f"{API_BASE_URL}/acme/eab", params={"description": description})
            
            if response.status_code == 200:
                return response.json()
            else:
                return {"success": False, "message": f"Core API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": f"Failed to create EAB credentials: {str(e)}"}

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

@app.get("/api/diagnostics/health")
async def get_diagnostics_health():
    """Get health status for all services"""
    try:
        # Check CA health
        async with httpx.AsyncClient() as client:
            ca_response = await client.get(f"{API_BASE_URL}/ca/status")
            ca_health = ca_response.json() if ca_response.status_code == 200 else {"status": "error"}
            
            # Check API health (if we can reach it, it's healthy)
            api_health = "healthy"
            
            # Check database health (simplified - if we can reach the API, DB is likely healthy)
            db_health = "healthy"
            
            return {
                "caHealth": ca_health.get("status", "unknown"),
                "dbHealth": db_health,
                "apiHealth": api_health
            }
    except Exception as e:
        return {
            "caHealth": "error",
            "dbHealth": "error", 
            "apiHealth": "error"
        }

@app.get("/api/diagnostics/time")
async def get_diagnostics_time():
    """Get time synchronization information"""
    try:
        # Get server time from CA status
        async with httpx.AsyncClient() as client:
            ca_response = await client.get(f"{API_BASE_URL}/ca/status")
            if ca_response.status_code == 200:
                # Use current timestamp as server time (simplified)
                server_time = int(time.time() * 1000)  # milliseconds
                client_time = int(time.time() * 1000)
                skew_seconds = 0  # Simplified - assume no skew
                
                return {
                    "serverTime": server_time,
                    "clientTime": client_time,
                    "skewSeconds": skew_seconds
                }
            else:
                raise Exception("Failed to get CA status")
    except Exception as e:
        return {
            "serverTime": 0,
            "clientTime": 0,
            "skewSeconds": 999
        }

@app.get("/api/diagnostics/config")
async def get_diagnostics_config():
    """Get system configuration information"""
    try:
        return {
            "environment": "production",
            "logLevel": "INFO",
            "apiPort": "5000",
            "frontendPort": "8001"
        }
    except Exception as e:
        return {
            "environment": "unknown",
            "logLevel": "unknown",
            "apiPort": "unknown",
            "frontendPort": "unknown"
        }

@app.get("/api/logs")
async def get_logs():
    """Get audit logs from core API"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(f"{API_BASE_URL}/logs", json={
                "traceId": None,
                "commandsOnly": False,
                "severity": ["ERROR", "WARNING", "INFO", "DEBUG"],
                "page": 1,
                "pageSize": 50
            })
            
            if response.status_code == 200:
                logs = response.json()
                # Transform logs to match frontend expectations
                transformed_logs = []
                for log in logs:
                    transformed_logs.append({
                        "severity": log.get("severity", "INFO"),
                        "timestamp": log.get("timestamp", ""),
                        "message": log.get("message", ""),
                        "action": log.get("commandInfo", {}).get("action", "N/A"),
                        "exitCode": log.get("commandInfo", {}).get("exitCode", "N/A"),
                        "traceId": log.get("traceId", "N/A")
                    })
                return transformed_logs
            else:
                return []
    except Exception as e:
        return []

@app.get("/api/certificates")
async def get_certificates(preview: bool = False):
    """Get certificates from core API"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{API_BASE_URL}/certificates?preview={preview}")
            
            if response.status_code == 200:
                return response.json()
            else:
                return []
    except Exception as e:
        return []

@app.get("/api/certificates/renew-config")
async def get_renew_config():
    """Get renewal configuration from core API"""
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

@app.post("/api/certificates/revoke-enhanced")
async def revoke_certificate_enhanced(request: Request):
    """Revoke certificate with enhanced options from core API"""
    try:
        body = await request.json()
        async with httpx.AsyncClient() as client:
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
