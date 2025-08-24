import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, Field

from shared.models import LogSeverity, KeyType


class CertificateDTO(BaseModel):
    id: str
    name: str
    status: str
    expirationDate: datetime


class CertificateGenerateRequest(BaseModel):
    keyName: str = Field(
        ...,
        pattern=r"^[a-zA-Z0-9_-]+$",
        description="Alphanumeric characters, dashes, and underscores only",
    )
    keyType: KeyType
    duration: int = Field(..., gt=0, description="Duration in seconds")


class CommandPreviewDTO(BaseModel):
    command: str


class CertificateGenerateResult(BaseModel):
    success: bool
    message: str
    logEntryId: int = Field(..., gt=0)
    certificateId: str
    certificateName: str
    expirationDate: datetime


class CertificateRenewResult(BaseModel):
    success: bool
    message: str
    logEntryId: int = Field(..., gt=0)
    certificateId: str
    newExpirationDate: datetime


class CertificateRevokeResult(BaseModel):
    success: bool
    message: str
    logEntryId: int = Field(..., gt=0)
    certificateId: str
    revocationDate: datetime


class CommandInfoDTO(BaseModel):
    command: str
    output: str
    exitCode: int
    action: str


class LogEntryDTO(BaseModel):
    entryId: int = Field(..., gt=0)
    timestamp: datetime
    severity: LogSeverity
    message: str
    traceId: uuid.UUID
    commandInfo: Optional[CommandInfoDTO]


class LogsRequest(BaseModel):
    traceId: Optional[uuid.UUID]
    commandsOnly: bool
    severity: List[LogSeverity]
    page: int = Field(..., gt=0)
    pageSize: int = Field(..., gt=0)


# New models for enhanced UX flows

class CAStatusDTO(BaseModel):
    """CA status information for Get Started flow"""
    status: str
    version: str
    url: str
    fingerprint: str


class EABCredentialsDTO(BaseModel):
    """External Account Binding credentials for ACME"""
    kid: str
    hmacKey: str
    createdAt: datetime
    description: Optional[str] = None


class ACMEClientConfigDTO(BaseModel):
    """ACME client configuration for different tools"""
    ca_url: str
    acme_directory: str
    certbot_command: str
    caddy_config: str
    traefik_config: str
    k8s_config: str


class CSRUploadRequest(BaseModel):
    """CSR upload request"""
    csr: str = Field(..., description="PEM-encoded Certificate Signing Request")
    subject: Optional[str] = None
    sans: Optional[List[str]] = None


class CSRSignResult(BaseModel):
    """Result of CSR signing"""
    success: bool
    message: str
    certificate: Optional[str] = None
    certificateChain: Optional[str] = None
    ott: Optional[str] = None
    logEntryId: Optional[int] = None


class RenewConfigDTO(BaseModel):
    """Renewal configuration and systemd units"""
    renewCommand: str
    systemdService: str
    systemdTimer: str
    cronExample: str


class RevocationRequest(BaseModel):
    """Certificate revocation request"""
    certificateId: str
    reason: str = Field(..., description="Revocation reason code")
    passive: bool = Field(default=True, description="Use passive revocation")


class RevocationResult(BaseModel):
    """Certificate revocation result"""
    success: bool
    message: str
    certificateId: str
    revocationDate: datetime
    crlUrl: Optional[str] = None
    logEntryId: Optional[int] = None


class CertificateDetailDTO(BaseModel):
    """Detailed certificate information"""
    id: str
    name: str
    status: str
    expirationDate: datetime
    issuer: str = "Step-CA Intermediate CA"
    serialNumber: str
    subjectAlternativeNames: Optional[List[str]] = None
    keyUsage: Optional[List[str]] = None
    extendedKeyUsage: Optional[List[str]] = None
    revocationReason: Optional[str] = None
    revocationDate: Optional[datetime] = None
