from datetime import datetime
from typing import List, Protocol, Optional
from dataclasses import dataclass

from pydantic import BaseModel

from shared.models import KeyType


@dataclass
class CAStatus:
    """CA status information for Get Started flow"""
    is_running: bool
    version: str
    url: str
    fingerprint: str
    root_certificate: str
    bootstrap_command: str

@dataclass
class EABCredentials:
    """External Account Binding credentials for ACME"""
    kid: str
    hmac_key: str
    created_at: datetime
    description: Optional[str] = None

@dataclass
class ACMEClientConfigs:
    """ACME client configurations for different tools"""
    certbot: str
    caddy: str
    traefik: str
    kubernetes: str

@dataclass
class CSRSignResult:
    """Result of CSR signing operation"""
    success: bool
    message: str
    certificate: Optional[str] = None
    certificate_chain: Optional[str] = None
    ott: Optional[str] = None
    log_entry_id: Optional[int] = None

@dataclass
class RenewConfig:
    """Certificate renewal configuration"""
    renew_command: str
    systemd_service: str
    systemd_timer: str
    cron_example: str

@dataclass
class EnhancedRevocationResult:
    """Enhanced revocation result with reason codes"""
    success: bool
    message: str
    certificate_id: str
    revocation_date: datetime
    crl_url: Optional[str] = None
    log_entry_id: Optional[int] = None


class CertificateResult(BaseModel):
    success: bool
    message: str
    log_entry_id: int
    certificate_id: str
    certificate_name: str = None
    expiration_date: datetime = None
    new_expiration_date: datetime = None
    revocation_date: datetime = None


class Certificate(BaseModel):
    id: str
    name: str
    status: str
    expiration_date: datetime


class ICertificateManager(Protocol):
    def preview_list_certificates(self) -> str:
        ...

    def list_certificates(self) -> List[Certificate]:
        ...

    def preview_generate_certificate(self, key_name: str, key_type: KeyType, duration: int) -> str:
        ...

    def generate_certificate(self, key_name: str, key_type: KeyType, duration_in_seconds: int) -> CertificateResult:
        ...

    def preview_renew_certificate(self, cert_id: str, duration: int) -> str:
        ...

    def renew_certificate(self, cert_id: str, duration: int) -> CertificateResult:
        ...

    def preview_revoke_certificate(self, cert_id: str) -> str:
        ...

    def revoke_certificate(self, cert_id: str) -> CertificateResult:
        ...
