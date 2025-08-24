import os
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
    api_client: APIClient = Depends(get_api_client),
):
    filter_data = LogFilterTemplateData(
        commands_only=commands_only,
        date_from=date_from if date_from != "" else None,
        date_to=date_to if date_to != "" else None,
        keywords=keywords,
        severity=severity,
    )
    logs = [
        LogTemplateData(
            entry_id=str(log.entryId),
            timestamp=log.timestamp.isoformat(),
            severity=log.severity.name,
            trace_id=str(log.traceId),
        )
        for log in (
            await api_client.get_logs(
                commands_only=filter_data.commands_only, severity=filter_data.severity
            )
        )
    ]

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
        csr_content = body.get("csrContent", "")
        
        # Forward the request to the core API
        import httpx
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{API_BASE_URL}/certificates/sign-csr",
                json={"csrContent": csr_content},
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
async def api_view_certificate(
    cert_id: str, api_client: APIClient = Depends(get_api_client)
):
    """Proxy route to view certificate details from core API"""
    try:
        # This would need to be implemented in the API client
        # For now, return a placeholder
        return {"id": cert_id, "details": "Certificate details not yet implemented"}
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

@app.get("/api/acme/config")
async def proxy_acme_config():
    """Proxy ACME configuration to core API"""
    import httpx
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE_URL}/acme/config")
            return response.json()
        except Exception as e:
            return {"ca_url": "https://localhost:443", "acme_directory": "https://localhost:443/acme/acme/directory"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv('FRONTEND_PORT', '8000')))
