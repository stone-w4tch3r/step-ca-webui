from typing import List, Union

import uvicorn
from fastapi import FastAPI, Query, HTTPException, Request
from fastapi.responses import PlainTextResponse, Response

from core.certificate_manager_interface import ICertificateManager
from core.trace_id_handler import TraceIdHandler
from shared.api_models import (
    CertificateDTO,
    CertificateDetailDTO,
    CertificateGenerateRequest,
    CertificateGenerateResult,
    CertificateRenewResult,
    CertificateRevokeResult,
    CommandPreviewDTO,
    LogEntryDTO,
    LogsRequest,
    CommandInfoDTO,
    CAStatusDTO,
    EABCredentialsDTO,
    ACMEClientConfigDTO,
    CSRUploadRequest,
    CSRSignResult,
    RenewConfigDTO,
    RevocationRequest,
    RevocationResult,
)
from shared.logger import Logger, LogsFilter, Paging
from shared.models import LogSeverity

_default_response = {
    500: {
        "description": "Internal Server Error",
        "content": {"text/plain": {"example": "An unexpected error occurred"}},
    }
}


# noinspection PyPep8Naming
class APIServer:
    def __init__(
        self,
        cert_manager: ICertificateManager,
        logger: Logger,
        version: str,
        port: int,
        prod_url: str = None,
    ):
        self._cert_manager = cert_manager
        self._logger = logger
        self._port = port
        self.App = FastAPI(
            title="Step-CA Management API",
            version=version,
            description="API for managing step-ca Certificate Authority",
            openapi_url="/openapi.json",
            docs_url="/swagger",
            redoc_url="/redoc",
            servers=(
                [
                    {
                        "url": f"http://localhost:{port}",
                        "description": "Local development environment",
                    },
                ]
                + [{"url": prod_url, "description": "Production environment"}]
                if prod_url
                else []
            ),
        )

        self._setup_routes()
        self._setup_handlers()

    def run(self):
        uvicorn.run(self.App, host="0.0.0.0", port=self._port)

    def _setup_routes(self):
        @self.App.get(
            "/certificates",
            response_model=Union[List[CertificateDTO], CommandPreviewDTO],
            responses=_default_response,
        )
        async def list_certificates(
            preview: bool = Query(...),
        ) -> Union[List[CertificateDTO], CommandPreviewDTO]:
            if preview:
                command = self._cert_manager.preview_list_certificates()
                return CommandPreviewDTO(command=command)
            certs = self._cert_manager.list_certificates()

            return [
                CertificateDTO(
                    id=cert.id,
                    name=cert.name,
                    status=cert.status,
                    expirationDate=cert.expiration_date,
                )
                for cert in certs
            ]

        @self.App.post(
            "/certificates/generate",
            response_model=Union[CertificateGenerateResult, CommandPreviewDTO],
            responses=_default_response,
        )
        async def generate_certificate(
            cert_request: CertificateGenerateRequest, preview: bool = Query(...)
        ):
            if preview:
                command = self._cert_manager.preview_generate_certificate(
                    cert_request.keyName, cert_request.keyType, cert_request.duration
                )
                return CommandPreviewDTO(command=command)
            cert = self._cert_manager.generate_certificate(
                cert_request.keyName, cert_request.keyType, cert_request.duration
            )

            return CertificateGenerateResult(
                success=cert.success,
                message=cert.message,
                logEntryId=cert.log_entry_id,
                certificateId=cert.certificate_id,
                certificateName=cert.certificate_name,
                expirationDate=cert.expiration_date,
            )

        @self.App.post(
            "/certificates/renew",
            response_model=Union[CertificateRenewResult, CommandPreviewDTO],
            responses=_default_response,
        )
        async def renew_certificate(
            certId: str = Query(...),
            duration: int = Query(..., description="Duration in seconds"),
            preview: bool = Query(...),
        ):
            if preview:
                command = self._cert_manager.preview_renew_certificate(certId, duration)
                return CommandPreviewDTO(command=command)
            cert = self._cert_manager.renew_certificate(certId, duration)

            return CertificateRenewResult(
                success=cert.success,
                message=cert.message,
                logEntryId=cert.log_entry_id,
                certificateId=cert.certificate_id,
                newExpirationDate=cert.new_expiration_date,
            )

        @self.App.post(
            "/certificates/revoke",
            response_model=Union[CertificateRevokeResult, CommandPreviewDTO],
            responses=_default_response,
        )
        async def revoke_certificate(
            certId: str = Query(...), preview: bool = Query(...)
        ):
            if preview:
                command = self._cert_manager.preview_revoke_certificate(certId)
                return CommandPreviewDTO(command=command)
            cert = self._cert_manager.revoke_certificate(certId)

            return CertificateRevokeResult(
                success=cert.success,
                message=cert.message,
                logEntryId=cert.log_entry_id,
                certificateId=cert.certificate_id,
                revocationDate=cert.revocation_date,
            )

        @self.App.get(
            "/logs/single", response_model=LogEntryDTO, responses=_default_response
        )
        async def get_log_entry(logId: int = Query(..., gt=0)):
            log_entry = self._logger.get_log_entry(logId)
            if not log_entry:
                raise HTTPException(status_code=404, detail="Log entry not found")

            return LogEntryDTO(
                entryId=log_entry.entry_id,
                timestamp=log_entry.timestamp,
                severity=log_entry.severity,
                message=log_entry.message,
                traceId=log_entry.trace_id,
                commandInfo=(
                    CommandInfoDTO(
                        command=log_entry.command_info.command,
                        output=log_entry.command_info.output,
                        exitCode=log_entry.command_info.exit_code,
                        action=log_entry.command_info.action,
                    )
                    if log_entry.command_info
                    else None
                ),
            )

        @self.App.post(
            "/logs", response_model=List[LogEntryDTO], responses=_default_response
        )
        async def get_logs(logs_request: LogsRequest) -> List[LogEntryDTO]:
            logs = self._logger.get_logs(
                LogsFilter(
                    trace_id=logs_request.traceId,
                    commands_only=logs_request.commandsOnly,
                    severity=logs_request.severity,
                ),
                Paging(page=logs_request.page, page_size=logs_request.pageSize),
            )

            return [
                LogEntryDTO(
                    entryId=log.entry_id,
                    timestamp=log.timestamp,
                    severity=log.severity,
                    message=log.message,
                    traceId=log.trace_id,
                    commandInfo=(
                        CommandInfoDTO(
                            command=log.command_info.command,
                            output=log.command_info.output,
                            exitCode=log.command_info.exit_code,
                            action=log.command_info.action,
                        )
                        if log.command_info
                        else None
                    ),
                )
                for log in logs
            ]

        # New endpoints for enhanced UX flows

        @self.App.get(
            "/ca/status",
            response_model=CAStatusDTO,
            responses=_default_response,
        )
        async def get_ca_status():
            """Get Certificate Authority status information"""
            try:
                # Get CA health status
                health_result = await self._cert_manager.get_ca_health()
                
                # Get CA info
                ca_info = await self._cert_manager.get_ca_info()
                
                # Get root certificate fingerprint
                try:
                    self._logger.log(LogSeverity.INFO, "Attempting to get root certificate for fingerprint calculation")
                    root_cert = await self._cert_manager.get_root_certificate_async()
                    self._logger.log(LogSeverity.INFO, f"Successfully retrieved root certificate, length: {len(root_cert)}")
                    
                    # Calculate SHA-256 fingerprint from the certificate
                    import hashlib
                    import base64
                    
                    # Extract certificate content between BEGIN/END markers
                    cert_lines = root_cert.strip().split('\n')
                    cert_content = ''.join([line for line in cert_lines if not line.startswith('-----')])
                    cert_bytes = base64.b64decode(cert_content)
                    fingerprint = hashlib.sha256(cert_bytes).hexdigest()
                    self._logger.log(LogSeverity.INFO, f"Successfully calculated fingerprint: {fingerprint}")
                except Exception as e:
                    self._logger.log(LogSeverity.ERROR, f"Failed to calculate fingerprint: {str(e)}")
                    fingerprint = "unavailable"
                
                return CAStatusDTO(
                    status="healthy" if health_result.get("status") == "healthy" else "unhealthy",
                    version=ca_info.get("version", "unknown"),
                    url=ca_info.get("url", "https://step-ca:9000"),
                    fingerprint=fingerprint
                )
            except Exception as e:
                self._logger.log(LogSeverity.ERROR, f"Failed to get CA status: {str(e)}")
                return CAStatusDTO(
                    status="error",
                    version="unknown",
                    url="unknown",
                    fingerprint="unknown"
                )

        @self.App.get("/ca/root")
        async def get_root_certificate():
            """Download the CA root certificate"""
            try:
                root_cert = await self._cert_manager.get_root_certificate_async()
                return Response(
                    content=root_cert,
                    media_type="application/x-pem-file",
                    headers={"Content-Disposition": "attachment; filename=root_ca.crt"}
                )
            except Exception as e:
                self._logger.log(LogSeverity.ERROR, f"Failed to get root certificate: {str(e)}")
                raise HTTPException(status_code=500, detail="Failed to retrieve root certificate")

        @self.App.get("/ca/intermediate")
        async def get_intermediate_certificate():
            """Download the CA intermediate certificate"""
            try:
                intermediate_cert = await self._cert_manager.get_intermediate_certificate_async()
                return Response(
                    content=intermediate_cert,
                    media_type="application/x-pem-file",
                    headers={"Content-Disposition": "attachment; filename=intermediate_ca.crt"}
                )
            except Exception as e:
                self._logger.log(LogSeverity.ERROR, f"Failed to get intermediate certificate: {str(e)}")
                raise HTTPException(status_code=500, detail="Failed to retrieve intermediate certificate")

        @self.App.get("/acme/config", response_model=ACMEClientConfigDTO)
        async def get_acme_config():
            """Get ACME client configuration examples"""
            try:
                # Get CA info for URL
                ca_info = await self._cert_manager.get_ca_info()
                ca_url = ca_info.get("url", "https://step-ca:9000")
                
                return ACMEClientConfigDTO(
                    ca_url=ca_url,
                    acme_directory=f"{ca_url}/acme/acme/directory",
                    certbot_command=f"certbot certonly --standalone --server {ca_url}/acme/acme/directory -d example.com",
                    caddy_config=f"""example.com {{
    tls {{
        ca {ca_url}/acme/acme/directory
    }}
}}""",
                    traefik_config=f"""certificatesResolvers:
  stepca:
    acme:
      caServer: {ca_url}/acme/acme/directory
      email: admin@example.com
      httpChallenge:
        entryPoint: web""",
                    k8s_config=f"""apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: step-ca-issuer
spec:
  acme:
    server: {ca_url}/acme/acme/directory
    email: admin@example.com
    privateKeySecretRef:
      name: step-ca-issuer-key
    solvers:
    - http01:
        ingress:
          class: nginx"""
                )
            except Exception as e:
                self._logger.log(LogSeverity.ERROR, f"Failed to get ACME config: {str(e)}")
                raise HTTPException(status_code=500, detail="Failed to retrieve ACME configuration")

        @self.App.post(
            "/acme/eab",
            response_model=EABCredentialsDTO,
            responses=_default_response,
        )
        async def create_eab_credentials(description: str = Query(None)):
            """Create External Account Binding credentials for ACME"""
            eab = self._cert_manager.create_eab_credentials(description)
            return EABCredentialsDTO(
                kid=eab.kid,
                hmacKey=eab.hmac_key,
                createdAt=eab.created_at,
                description=eab.description
            )

        @self.App.get("/acme/eab")
        async def list_eab_credentials():
            """List all EAB credentials"""
            try:
                if hasattr(self._cert_manager._logger, 'db_logger'):
                    eabs = self._cert_manager._logger.db_logger.get_eab_credentials()
                    return {"eab_credentials": eabs}
                else:
                    return {"eab_credentials": [], "message": "Database not available"}
            except Exception as e:
                self._logger.log(LogSeverity.ERROR, f"Failed to list EAB credentials: {str(e)}")
                raise HTTPException(status_code=500, detail="Failed to retrieve EAB credentials")

        @self.App.delete("/acme/eab/{kid}")
        async def deactivate_eab_credentials(kid: str):
            """Deactivate EAB credentials"""
            try:
                if hasattr(self._cert_manager._logger, 'db_logger'):
                    success = self._cert_manager._logger.db_logger.deactivate_eab_credentials(kid)
                    if success:
                        return {"message": f"EAB credentials {kid} deactivated successfully"}
                    else:
                        raise HTTPException(status_code=404, detail="EAB credentials not found")
                else:
                    raise HTTPException(status_code=500, detail="Database not available")
            except Exception as e:
                self._logger.log(LogSeverity.ERROR, f"Failed to deactivate EAB credentials: {str(e)}")
                raise HTTPException(status_code=500, detail="Failed to deactivate EAB credentials")

        @self.App.post(
            "/certificates/sign-csr",
            response_model=CSRSignResult,
            responses=_default_response,
        )
        async def sign_csr(csr_request: CSRUploadRequest):
            """Upload CSR and get signed certificate"""
            result = self._cert_manager.sign_csr(
                csr_request.csr,
                csr_request.subject,
                csr_request.sans
            )
            return CSRSignResult(
                success=result.success,
                message=result.message,
                certificate=result.certificate,
                certificateChain=result.certificate_chain,
                ott=result.ott,
                logEntryId=result.log_entry_id
            )

        @self.App.get(
            "/certificates/renew-config",
            response_model=RenewConfigDTO,
            responses=_default_response,
        )
        async def get_renew_config():
            """Get renewal configuration and systemd units"""
            # Use default paths for configuration generation
            config = self._cert_manager.get_renew_config("/etc/step/certs/server.crt")
            return RenewConfigDTO(
                renewCommand=config.renew_command,
                systemdService=config.systemd_service,
                systemdTimer=config.systemd_timer,
                cronExample=config.cron_example
            )

        @self.App.get("/certificates/renewals")
        async def get_certificate_renewals(certificate_id: str = None):
            """Get certificate renewal history"""
            try:
                if hasattr(self._cert_manager._logger, 'db_logger'):
                    renewals = self._cert_manager._logger.db_logger.get_certificate_renewals(certificate_id)
                    return {"renewals": renewals}
                else:
                    return {"renewals": [], "message": "Database not available"}
            except Exception as e:
                self._logger.log(LogSeverity.ERROR, f"Failed to get renewal history: {str(e)}")
                raise HTTPException(status_code=500, detail="Failed to retrieve renewal history")

        @self.App.get("/certificates/expiring")
        async def get_expiring_certificates(days: int = 7):
            """Get certificates expiring within specified days"""
            try:
                if hasattr(self._cert_manager._logger, 'db_logger'):
                    expiring = self._cert_manager._logger.db_logger.get_expiring_certificates(days)
                    return {"expiring_certificates": expiring}
                else:
                    return {"expiring_certificates": [], "message": "Database not available"}
            except Exception as e:
                self._logger.log(LogSeverity.ERROR, f"Failed to get expiring certificates: {str(e)}")
                raise HTTPException(status_code=500, detail="Failed to retrieve expiring certificates")

        @self.App.post(
            "/certificates/revoke-enhanced",
            response_model=RevocationResult,
            responses=_default_response,
        )
        async def revoke_certificate_enhanced(revocation_request: RevocationRequest):
            """Revoke certificate with reason codes and passive/active options"""
            result = self._cert_manager.revoke_certificate_enhanced(
                revocation_request.certificateId,
                revocation_request.reason,
                revocation_request.passive
            )
            return RevocationResult(
                success=result.success,
                message=result.message,
                certificateId=result.certificate_id,
                revocationDate=result.revocation_date,
                crlUrl=result.crl_url,
                logEntryId=result.log_entry_id
            )

        @self.App.get(
            "/certificates/{cert_id}",
            response_model=CertificateDetailDTO,
            responses=_default_response,
        )
        async def get_certificate_detail(cert_id: str):
            """Get detailed information about a specific certificate"""
            try:
                certificate = self._cert_manager.get_certificate_detail(cert_id)
                if certificate:
                    return certificate
                else:
                    raise HTTPException(status_code=404, detail="Certificate not found")
            except Exception as e:
                self._logger.log(LogSeverity.ERROR, f"Failed to get certificate detail: {str(e)}")
                raise HTTPException(status_code=500, detail="Failed to retrieve certificate details")

        @self.App.get("/certificates/{cert_id}/download")
        async def download_certificate(cert_id: str):
            """Download the certificate file"""
            try:
                certificate_data = self._cert_manager.download_certificate(cert_id)
                if certificate_data:
                    return Response(
                        content=certificate_data['certificate_content'],
                        media_type="application/x-pem-file",
                        headers={"Content-Disposition": f"attachment; filename={cert_id}.crt"}
                    )
                else:
                    raise HTTPException(status_code=404, detail="Certificate not found")
            except Exception as e:
                self._logger.log(LogSeverity.ERROR, f"Failed to download certificate: {str(e)}")
                raise HTTPException(status_code=500, detail="Failed to download certificate")

        @self.App.get("/certificates/{cert_id}/download-key")
        async def download_private_key(cert_id: str):
            """Download the private key file"""
            try:
                key_data = self._cert_manager.download_private_key(cert_id)
                if key_data:
                    return Response(
                        content=key_data['private_key'],
                        media_type="application/x-pem-file",
                        headers={"Content-Disposition": f"attachment; filename={cert_id}.key"}
                    )
                else:
                    raise HTTPException(status_code=404, detail="Private key not found")
            except Exception as e:
                self._logger.log(LogSeverity.ERROR, f"Failed to download private key: {str(e)}")
                raise HTTPException(status_code=500, detail="Failed to download private key")

    def _setup_handlers(self):
        @self.App.exception_handler(HTTPException)
        async def custom_http_exception_handler(request: Request, exc: HTTPException):
            return PlainTextResponse(str(exc.detail), status_code=exc.status_code)

        @self.App.exception_handler(Exception)
        async def handle_all_exceptions(request: Request, exc: Exception):
            trace_id = getattr(request.state, "trace_id", "UNKNOWN")
            self._logger.log(
                LogSeverity.ERROR, f"Unhandled exception, trace_id [{trace_id}]: {exc}"
            )
            return PlainTextResponse(
                f"Internal server error, trace_id [{trace_id}]", status_code=500
            )

        @self.App.middleware("http")
        async def setup_logging_scope(request: Request, call_next):
            async with TraceIdHandler.logging_scope():
                response = await call_next(request)
            return response
