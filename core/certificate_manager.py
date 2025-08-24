from datetime import datetime, timedelta
from typing import List, Optional
import json
import secrets
import base64
import hashlib
import httpx
import os
from shared.operation_lock import operation_lock_manager, OperationType

from core.certificate_manager_interface import (
    ICertificateManager, CertificateResult, Certificate,
    CAStatus, EABCredentials, ACMEClientConfigs, CSRSignResult,
    RenewConfig, EnhancedRevocationResult
)
from shared.cli_wrapper import CLIWrapper
from shared.logger import Logger, LogSeverity
from shared.models import CommandInfo, KeyType, LogsFilter, Paging


class CertificateManager(ICertificateManager):
    def __init__(self, logger: Logger):
        self._logger = logger
        self._cli_wrapper = CLIWrapper()
        # Use the correct Step-CA URL - Docker service name and port
        self.step_ca_url = os.getenv('STEP_CA_URL', 'https://step-ca:9000')
        self._commands = _Commands(self.step_ca_url)
        
        # Check if underlying logger supports database operations
        self._db_enabled = hasattr(logger, 'db_logger') and hasattr(logger.db_logger, 'insert_certificate')

    def preview_list_certificates(self, trace_id: str = None) -> str:
        return self._commands.list_certificates()

    def list_certificates(self, trace_id: str = None) -> List[Certificate]:
        """List certificates from the database"""
        with operation_lock_manager.acquire_lock(OperationType.CERTIFICATE_GENERATION, trace_id=trace_id):
            try:
                if self._db_enabled:
                    # Get certificates from database
                    db_certificates = self._logger.db_logger.list_certificates()
                    certificates = []
                    
                    for db_cert in db_certificates:
                        cert = Certificate(
                            id=db_cert['id'],
                            name=db_cert['name'],
                            status=db_cert['status'],
                            expiration_date=db_cert['expiration_date']
                        )
                        certificates.append(cert)
                    
                    self._logger.log(
                        LogSeverity.INFO,
                        f"Successfully listed {len(certificates)} certificates from database",
                        CommandInfo(command="list_certificates", output=f"Found {len(certificates)} certificates", exit_code=0, action="LIST_CERTS")
                    )
                    
                    return certificates
                else:
                    # Fallback to empty list if database not available
                    self._logger.log(
                        LogSeverity.WARNING,
                        "Database not available, returning empty certificate list",
                        CommandInfo(command="list_certificates", output="Database not available", exit_code=0, action="LIST_CERTS")
                    )
                    return []
                
            except Exception as e:
                self._logger.log(
                    LogSeverity.ERROR,
                    f"Failed to list certificates from database: {e}",
                    CommandInfo(command="list_certificates", output=str(e), exit_code=1, action="LIST_CERTS")
                )
                return []

    def preview_generate_certificate(self, key_name: str, key_type: KeyType, duration: int, trace_id: str = None) -> str:
        command = self._commands.generate_certificate(key_name, key_type, duration)
        return command

    def generate_certificate(self, key_name: str, key_type: KeyType, duration_in_seconds: int, trace_id: str = None) -> CertificateResult:
        with operation_lock_manager.acquire_lock(OperationType.CERTIFICATE_GENERATION, trace_id=trace_id):
            command = self.preview_generate_certificate(key_name, key_type, duration_in_seconds)
            output, exit_code = self._cli_wrapper.execute_command(command)

            success = exit_code == 0
            message = "Certificate generated successfully" if success else "Failed to generate certificate"

            entry_id = self._logger.log(
                LogSeverity.INFO if success else LogSeverity.ERROR,
                message,
                CommandInfo(command=command, output=output, exit_code=exit_code, action="GENERATE_CERT")
            )

            return CertificateResult(
                success=success,
                message=message,
                log_entry_id=entry_id,
                certificate_id=key_name,
                certificate_name=key_name,
                expiration_date=(datetime.now() + timedelta(seconds=duration_in_seconds))
                # TODO: parse expiration date from output
            )

    def preview_renew_certificate(self, cert_id: str, duration: int, trace_id: str = None) -> str:
        cert_id = self._cli_wrapper.sanitize_input(cert_id)  # TODO: validate cert_id (what format is it?)
        command = self._commands.renew_certificate(cert_id, duration)
        return command

    def renew_certificate(self, cert_id: str, duration: int, trace_id: str = None) -> CertificateResult:
        with operation_lock_manager.acquire_lock(OperationType.CERTIFICATE_RENEWAL, trace_id=trace_id):
            try:
                # Get current certificate info from database
                current_cert = None
                if self._db_enabled:
                    current_cert = self._logger.db_logger.get_certificate(cert_id)
                
                command = self.preview_renew_certificate(cert_id, duration)
                output, exit_code = self._cli_wrapper.execute_command(command)

                success = exit_code == 0
                message = "Certificate renewed successfully" if success else "Failed to renew certificate"

                entry_id = self._logger.log(
                    LogSeverity.INFO if success else LogSeverity.ERROR,
                    message,
                    CommandInfo(command=command, output=output, exit_code=exit_code, action="RENEW_CERT")
                )

                # Store renewal record in database if available
                if self._db_enabled and current_cert:
                    try:
                        # Calculate new expiry based on duration
                        new_expiry = datetime.now() + timedelta(seconds=duration) if duration else datetime.now() + timedelta(days=1)
                        
                        renewal_data = {
                            "certificate_id": cert_id,
                            "previous_expiry": current_cert.get('expiration_date', datetime.now()),
                            "new_expiry": new_expiry,
                            "renewal_duration": duration,
                            "renewal_method": "manual",
                            "renewal_status": "success" if success else "failed",
                            "renewal_command": command,
                            "renewal_output": output,
                            "error_message": "" if success else output,
                            "renewed_by": "webui_user",
                            "trace_id": trace_id
                        }
                        
                        db_success = self._logger.db_logger.insert_certificate_renewal(renewal_data)
                        if db_success:
                            self._logger.log(
                                LogSeverity.INFO,
                                f"Renewal record stored in database: {cert_id}",
                                CommandInfo(command="Store renewal in DB", output="Database insert successful", exit_code=0, action="STORE_RENEWAL_DB")
                            )
                        else:
                            self._logger.log(
                                LogSeverity.WARNING,
                                f"Failed to store renewal record in database: {cert_id}",
                                CommandInfo(command="Store renewal in DB", output="Database insert failed", exit_code=1, action="STORE_RENEWAL_DB")
                            )
                    except Exception as e:
                        self._logger.log(
                            LogSeverity.ERROR,
                            f"Error storing renewal record: {str(e)}",
                            CommandInfo(command="Store renewal in DB", output=str(e), exit_code=1, action="STORE_RENEWAL_DB")
                        )

                return CertificateResult(
                    success=success,
                    message=message,
                    log_entry_id=entry_id,
                    certificate_id=cert_id,
                    new_expiration_date=(datetime.now() + timedelta(seconds=duration))
                )
                
            except Exception as e:
                self._logger.log(
                    LogSeverity.ERROR,
                    f"Exception during certificate renewal: {str(e)}",
                    CommandInfo(command="Renew certificate", output=str(e), exit_code=1, action="RENEW_CERT")
                )
                raise

    def preview_revoke_certificate(self, cert_id: str, trace_id: str = None) -> str:
        cert_id = self._cli_wrapper.sanitize_input(cert_id)  # TODO: validate cert_id (what format is it?)
        command = self._commands.revoke_certificate(cert_id)
        return command

    def revoke_certificate(self, cert_id: str, trace_id: str = None) -> CertificateResult:
        with operation_lock_manager.acquire_lock(OperationType.CERTIFICATE_REVOCATION, resource_id=cert_id, trace_id=trace_id):
            command = self.preview_revoke_certificate(cert_id)
            output, exit_code = self._cli_wrapper.execute_command(command)

            success = exit_code == 0
            message = "Certificate revoked successfully" if success else "Failed to revoke certificate"

            entry_id = self._logger.log(
                LogSeverity.INFO if success else LogSeverity.ERROR,
                message,
                CommandInfo(command=command, output=output, exit_code=exit_code, action="REVOKE_CERT")
            )

            return CertificateResult(
                success=success,
                message=message,
                log_entry_id=entry_id,
                certificate_id=cert_id,
                revocation_date=datetime.now()
            )

    # New methods for enhanced UX flows

    def get_ca_status(self, trace_id: str = None) -> CAStatus:
        """Get CA status information for Get Started flow"""
        with operation_lock_manager.acquire_lock(OperationType.CA_OPERATIONS, trace_id=trace_id):
            ca_url = self.step_ca_url
            
            try:
                # Check CA health using step ca health command
                health_command = self._commands.get_ca_health()
                health_output, health_exit_code = self._cli_wrapper.execute_command(health_command)
                
                is_running = health_exit_code == 0 and health_output.strip() == 'ok'
                
                # Get root certificate and fingerprint
                root_cert = self.get_root_certificate(trace_id=trace_id)
                fingerprint = self._calculate_root_fingerprint(root_cert) if root_cert else "unknown"
                
                # Generate bootstrap command
                bootstrap_command = self._generate_bootstrap_command(ca_url, fingerprint)
                
                # Try to get CA version/info via HTTP API
                version = "unknown"
                try:
                    # Remove https:// and add /health endpoint
                    health_url = ca_url.replace('https://', 'http://') + '/health'
                    response = httpx.get(health_url, timeout=5.0)
                    if response.status_code == 200:
                        # Step CA health endpoint returns simple "ok" text
                        version = "running"
                except:
                    pass
                
                return CAStatus(
                    is_running=is_running,
                    version=version,
                    url=ca_url,
                    fingerprint=fingerprint,
                    root_certificate=root_cert,
                    bootstrap_command=bootstrap_command
                )
                
            except Exception as e:
                self._logger.log(
                    LogSeverity.ERROR,
                    f"Failed to get CA status: {e}",
                    CommandInfo(command="step ca health", output=str(e), exit_code=1, action="GET_CA_STATUS")
                )
                return CAStatus(
                    is_running=False,
                    version="unknown",
                    url=ca_url,
                    fingerprint="unknown",
                    root_certificate="",
                    bootstrap_command=f"step ca bootstrap --ca-url {ca_url} --fingerprint unknown"
                )

    async def get_root_certificate(self, trace_id: str = None) -> str:
        """Get root certificate async for API endpoints"""
        try:
            # Try HTTP API first
            for protocol in ['https', 'http']:
                try:
                    roots_url = f"{protocol}://localhost:443/roots.pem"
                    async with httpx.AsyncClient(verify=False, timeout=10.0) as client:
                        response = await client.get(roots_url)
                        if response.status_code == 200:
                            return response.text
                except Exception as e:
                    self._logger.log_warning(f"Failed to get root certificate via {protocol.upper()}: {str(e)}", trace_id=trace_id)
                    continue
            
            # Fallback to CLI
            result = self._cli_wrapper.run_command("step ca root", trace_id=trace_id)
            if result.exit_code == 0 and result.output:
                return result.output.strip()
            
            raise Exception("Unable to retrieve root certificate via HTTP or CLI")
            
        except Exception as e:
            self._logger.log_error(f"Failed to get root certificate: {str(e)}", trace_id=trace_id)
            raise

    def get_root_certificate(self, trace_id: str = None) -> str:
        """Get root certificate from CA for Get Started flow"""
        with operation_lock_manager.acquire_lock(OperationType.CA_OPERATIONS, trace_id=trace_id):
            try:
                # Try to read from Step-CA Docker volume first
                try:
                    with open('/home/step/certs/root_ca.crt', 'r') as f:
                        return f.read()
                except FileNotFoundError:
                    pass
                
                # Fallback to CLI command
                root_command = self._commands.get_root_certificate()
                root_output, root_exit_code = self._cli_wrapper.execute_command(root_command)
                
                if root_exit_code == 0:
                    return root_output
                else:
                    # Try HTTP API as last resort
                    try:
                        import httpx
                        roots_url = self.step_ca_url.replace('https://', 'http://') + '/roots.pem'
                        with httpx.Client(verify=False, timeout=10.0) as client:
                            response = client.get(roots_url)
                            if response.status_code == 200:
                                return response.text
                    except Exception:
                        pass
                    
                    raise Exception(f"Failed to get root certificate: {root_output}")
                    
            except Exception as e:
                self._logger.log(
                    LogSeverity.ERROR,
                    f"Failed to get root certificate: {e}",
                    CommandInfo(command="get_root_certificate", output=str(e), exit_code=1, action="GET_ROOT_CERT")
                )
                return None

    def _calculate_root_fingerprint(self, root_cert_pem: str) -> str:
        """Calculate SHA-256 fingerprint of root certificate"""
        try:
            # Extract certificate content between BEGIN/END markers
            lines = root_cert_pem.split('\n')
            cert_lines = []
            in_cert = False
            
            for line in lines:
                if '-----BEGIN CERTIFICATE-----' in line:
                    in_cert = True
                    continue
                elif '-----END CERTIFICATE-----' in line:
                    break
                elif in_cert:
                    cert_lines.append(line.strip())
            
            if not cert_lines:
                return "unknown"
            
            # Decode base64 certificate data
            cert_data = base64.b64decode(''.join(cert_lines))
            
            # Calculate SHA-256 hash
            fingerprint = hashlib.sha256(cert_data).hexdigest()
            
            # Format as colon-separated pairs
            return ':'.join(fingerprint[i:i+2] for i in range(0, len(fingerprint), 2)).upper()
            
        except Exception as e:
            self._logger.log(
                LogSeverity.WARNING,
                f"Failed to calculate root certificate fingerprint: {e}",
                CommandInfo(command="calculate_fingerprint", output=str(e), exit_code=1, action="CALC_FINGERPRINT")
            )
            return "unknown"

    def _generate_bootstrap_command(self, ca_url: str, fingerprint: str) -> str:
        """Generate bootstrap command for CA"""
        return f"step ca bootstrap --ca-url {ca_url} --fingerprint {fingerprint}"

    def create_eab_credentials(self, description: Optional[str] = None, trace_id: str = None) -> EABCredentials:
        """Create External Account Binding credentials for ACME"""
        with operation_lock_manager.acquire_lock(OperationType.EAB_CREATION, trace_id=trace_id):
            try:
                # Generate EAB credentials locally (Step-CA doesn't have CLI for this)
                kid = base64.urlsafe_b64encode(secrets.token_bytes(16)).decode().rstrip('=')
                hmac_key = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode().rstrip('=')
                
                # Log the creation
                self._logger.log(
                    LogSeverity.INFO,
                    f"EAB credentials created locally: {kid}",
                    CommandInfo(command="Local EAB generation", output=f"Generated KID: {kid}, HMAC: {hmac_key[:8]}...", exit_code=0, action="CREATE_EAB")
                )
                
                # Store EAB credentials in database if available
                if self._db_enabled:
                    eab_data = {
                        "kid": kid,
                        "hmac_key": hmac_key,
                        "description": description,
                        "is_active": True,
                        "usage_count": 0
                    }
                    db_success = self._logger.db_logger.insert_eab_credentials(eab_data)
                    if db_success:
                        self._logger.log(
                            LogSeverity.INFO,
                            f"EAB credentials stored in database: {kid}",
                            CommandInfo(command="Store EAB in DB", output="Database insert successful", exit_code=0, action="STORE_EAB_DB")
                        )
                    else:
                        self._logger.log(
                            LogSeverity.WARNING,
                            f"Failed to store EAB credentials in database: {kid}",
                            CommandInfo(command="Store EAB in DB", output="Database insert failed", exit_code=1, action="STORE_EAB_DB")
                        )
                else:
                    self._logger.log(
                        LogSeverity.WARNING,
                        f"Database not available, EAB credentials not persisted: {kid}",
                        CommandInfo(command="Store EAB in DB", output="Database not available", exit_code=0, action="STORE_EAB_DB")
                    )
                
                return EABCredentials(
                    kid=kid,
                    hmac_key=hmac_key,
                    created_at=datetime.now(),
                    description=description
                )
                
            except Exception as e:
                self._logger.log(
                    LogSeverity.ERROR,
                    f"Failed to create EAB credentials: {str(e)}",
                    CommandInfo(command="Create EAB", output=str(e), exit_code=1, action="CREATE_EAB")
                )
                raise

    def get_acme_client_configs(self, trace_id: str = None) -> ACMEClientConfigs:
        """Get ACME client configurations for different tools"""
        ca_url = self.step_ca_url + "/acme/acme/directory"
        
        return ACMEClientConfigs(
            certbot=f"certbot certonly --server {ca_url} --email admin@example.com --agree-tos --manual --preferred-challenges dns -d example.com",
            caddy=f"""{{
    "apps": {{
        "tls": {{
            "automation": {{
                "policies": [{{
                    "subjects": ["example.com"],
                    "issuers": [{{
                        "module": "acme",
                        "ca": "{ca_url}",
                        "email": "admin@example.com"
                    }}]
                }}]
            }}
        }}
    }}
}}""",
            traefik=f"""certificatesResolvers:
  stepca:
    acme:
      email: admin@example.com
      storage: acme.json
      caServer: {ca_url}
      httpChallenge:
        entryPoint: web""",
            k8s_cert_manager=f"""apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: step-ca-issuer
spec:
  acme:
    server: {ca_url}
    email: admin@example.com
    privateKeySecretRef:
      name: step-ca-issuer-account-key
    solvers:
    - http01:
        ingress:
          class: nginx"""
        )

    def sign_csr(self, csr: str, subject: Optional[str] = None, sans: Optional[List[str]] = None, trace_id: str = None) -> CSRSignResult:
        """Sign a Certificate Signing Request"""
        with operation_lock_manager.acquire_lock(OperationType.CSR_SIGNING, trace_id=trace_id):
            try:
                # Parse CSR to extract CommonName
                csr_common_name = self._extract_csr_common_name(csr)
                if not csr_common_name:
                    entry_id = self._logger.log(
                        LogSeverity.ERROR,
                        "Failed to extract CommonName from CSR",
                        CommandInfo(command="Parse CSR", output="No CommonName found", exit_code=1, action="PARSE_CSR")
                    )
                    return CSRSignResult(
                        success=False,
                        message="Failed to extract CommonName from CSR",
                        log_entry_id=entry_id
                    )
                
                # Generate OTT (One Time Token) using the CSR's CommonName
                ott_subject = subject or csr_common_name
                ott_command = self._commands.generate_ott(ott_subject)
                ott_output, ott_exit_code = self._cli_wrapper.execute_command(ott_command)
                
                if ott_exit_code != 0:
                    entry_id = self._logger.log(
                        LogSeverity.ERROR,
                        f"Failed to generate OTT: {ott_output}",
                        CommandInfo(command=ott_command, output=ott_output, exit_code=ott_exit_code, action="GENERATE_OTT")
                    )
                    return CSRSignResult(
                        success=False,
                        message="Failed to generate One Time Token",
                        log_entry_id=entry_id
                    )
                
                ott = ott_output.strip()
                
                # Sign CSR using HTTP API to avoid terminal allocation issues
                try:
                    import httpx
                    
                    # Prepare the request payload
                    sign_payload = {
                        "csr": csr,
                        "ott": ott
                    }
                    
                    # Make HTTP request to step-ca sign endpoint
                    sign_url = f"{self.step_ca_url}/1.0/sign"
                    with httpx.Client(verify=False, timeout=30.0) as client:
                        response = client.post(sign_url, json=sign_payload)
                        
                        if response.status_code == 201:  # step-ca returns 201 for successful signing
                            sign_result = response.json()
                            
                            # Extract certificate and chain from response
                            certificate = sign_result.get('crt', '')
                            certificate_chain = sign_result.get('ca', '')
                            
                            if certificate:
                                message = "CSR signed successfully"
                                success = True
                                
                                entry_id = self._logger.log(
                                    LogSeverity.INFO,
                                    message,
                                    CommandInfo(command="HTTP API sign", output=f"Status: {response.status_code}", exit_code=0, action="SIGN_CSR")
                                )
                                
                                # Add the signed certificate to our database
                                self._add_signed_certificate(certificate, csr_common_name, certificate_chain, csr)
                                
                                return CSRSignResult(
                                    success=True,
                                    message=message,
                                    certificate=certificate,
                                    certificate_chain=certificate_chain or certificate,
                                    ott=ott,
                                    log_entry_id=entry_id
                                )
                            else:
                                message = "HTTP API returned success but no certificate"
                                success = False
                        else:
                            message = f"HTTP API signing failed: {response.status_code} - {response.text}"
                            success = False
                    
                    entry_id = self._logger.log(
                        LogSeverity.ERROR,
                        message,
                        CommandInfo(command="HTTP API sign", output=f"Status: {response.status_code}, Response: {response.text}", exit_code=response.status_code, action="SIGN_CSR")
                    )
                    
                    return CSRSignResult(
                        success=False,
                        message=message,
                        log_entry_id=entry_id
                    )
                    
                finally:
                    # Clean up temporary file
                    try:
                        os.unlink(csr_file_path)
                    except:
                        pass
                            
            except Exception as e:
                entry_id = self._logger.log(
                    LogSeverity.ERROR,
                    f"Unexpected error in CSR signing: {str(e)}",
                    CommandInfo(command="CSR signing", output=str(e), exit_code=1, action="SIGN_CSR")
                )
                
                return CSRSignResult(
                    success=False,
                    message=f"Unexpected error: {str(e)}",
                    log_entry_id=entry_id
                )

    def _extract_certificate_from_log(self, log_entry) -> Optional[dict]:
        """Extract certificate information from a log entry"""
        try:
            # For CSR signing, we need to parse the certificate content
            if 'SIGN_CSR' in log_entry.command_info.action:
                # The log output should contain the certificate
                output = log_entry.command_info.output
                
                # Look for certificate content in the output
                if '-----BEGIN CERTIFICATE-----' in output:
                    # Extract the certificate content
                    cert_start = output.find('-----BEGIN CERTIFICATE-----')
                    cert_end = output.find('-----END CERTIFICATE-----') + 25
                    cert_content = output[cert_start:cert_end]
                    
                    # Parse the certificate to extract details
                    return self._parse_certificate_content(cert_content)
            
            # For certificate generation, extract from command output
            elif 'GENERATE_CERT' in log_entry.command_info.action:
                # Extract from command output
                output = log_entry.command_info.output
                # This would need to be implemented based on the actual output format
                pass
            
            return None
            
        except Exception as e:
            self._logger.log(
                LogSeverity.WARNING,
                f"Failed to extract certificate from log: {str(e)}",
                CommandInfo(command="Extract certificate from log", output=str(e), exit_code=1, action="EXTRACT_CERT_FROM_LOG")
            )
            return None

    def _add_signed_certificate(self, certificate_content: str, subject: str, certificate_chain: str = None, csr_content: str = None):
        """Add a signed certificate to the database"""
        try:
            from datetime import datetime, timedelta
            import hashlib
            
            # Generate a unique ID based on the certificate content hash
            cert_hash = hashlib.md5(certificate_content.encode()).hexdigest()[:8]
            cert_id = f"{subject.replace('.', '-')}-{cert_hash}"
            
            # Parse certificate to get actual expiration date
            expiry_date = self._parse_certificate_expiry(certificate_content)
            if not expiry_date:
                # Fallback to current time + 1 day
                expiry_date = datetime.now() + timedelta(days=1)
            
            if self._db_enabled:
                # Store in database
                certificate_data = {
                    "id": cert_id,
                    "name": subject,
                    "status": "active",
                    "expiration_date": expiry_date,
                    "certificate_content": certificate_content,
                    "certificate_chain": certificate_chain,
                    "csr_content": csr_content,
                    "subject_alternative_names": None,
                    "key_usage": None,
                    "extended_key_usage": None,
                    "revocation_reason": None,
                    "revocation_date": None
                }
                
                success = self._logger.db_logger.insert_certificate(certificate_data)
                if success:
                    self._logger.log(
                        LogSeverity.INFO,
                        f"Added signed certificate to database: {cert_id} ({subject})",
                        CommandInfo(command="Add certificate to database", output=f"Certificate {cert_id} added", exit_code=0, action="ADD_CERT_TO_DB")
                    )
                else:
                    self._logger.log(
                        LogSeverity.ERROR,
                        f"Failed to add certificate to database: {cert_id}",
                        CommandInfo(command="Add certificate to database", output="Database insert failed", exit_code=1, action="ADD_CERT_TO_DB")
                    )
            else:
                # Fallback logging if database not available
                self._logger.log(
                    LogSeverity.WARNING,
                    f"Database not available, certificate {cert_id} not persisted",
                    CommandInfo(command="Add certificate to database", output="Database not available", exit_code=0, action="ADD_CERT_TO_DB")
                )
                
        except Exception as e:
            self._logger.log(
                LogSeverity.ERROR,
                f"Failed to add certificate to database: {str(e)}",
                CommandInfo(command="Add certificate to database", output=str(e), exit_code=1, action="ADD_CERT_TO_DB")
            )

    def _parse_certificate_expiry(self, certificate_content: str) -> Optional[datetime]:
        """Parse certificate content to extract expiration date"""
        try:
            import tempfile
            import os
            
            # Write certificate to temporary file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.crt', delete=False) as cert_file:
                cert_file.write(certificate_content)
                cert_file_path = cert_file.name
            
            try:
                # Use step CLI to inspect the certificate
                command = f"step certificate inspect {cert_file_path}"
                output, exit_code = self._cli_wrapper.execute_command(command)
                
                if exit_code == 0:
                    # Parse the output to find expiration date
                    for line in output.split('\n'):
                        line = line.strip()
                        if 'Not After:' in line:
                            # Parse the date
                            date_str = line.split(':', 1)[1].strip()
                            try:
                                # Try different date formats
                                from datetime import datetime
                                try:
                                    return datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S %z')
                                except:
                                    try:
                                        return datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
                                    except:
                                        # If all parsing fails, return None
                                        return None
                            except:
                                return None
                
                return None
                
            finally:
                # Clean up temporary file
                try:
                    os.unlink(cert_file_path)
                except:
                    pass
                    
        except Exception as e:
            self._logger.log(
                LogSeverity.WARNING,
                f"Failed to parse certificate expiry: {str(e)}",
                CommandInfo(command="Parse certificate expiry", output=str(e), exit_code=1, action="PARSE_CERT_EXPIRY")
            )
            return None

    def _parse_certificate_content(self, cert_content: str) -> Optional[dict]:
        """Parse certificate content to extract serial, subject, and expiry"""
        try:
            import tempfile
            import os
            
            # Write certificate to temporary file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.crt', delete=False) as cert_file:
                cert_file.write(cert_content)
                cert_file_path = cert_file.name
            
            try:
                # Use step CLI to inspect the certificate
                command = f"step certificate inspect {cert_file_path}"
                output, exit_code = self._cli_wrapper.execute_command(command)
                
                if exit_code == 0:
                    # Parse the output to find certificate details
                    serial = None
                    subject = None
                    not_after = None
                    
                    for line in output.split('\n'):
                        line = line.strip()
                        if 'Serial Number:' in line:
                            serial = line.split(':', 1)[1].strip()
                        elif 'Subject:' in line and 'CN=' in line:
                            # Extract CommonName from Subject line
                            cn_start = line.find('CN=')
                            if cn_start != -1:
                                subject = line[cn_start + 3:].split(',')[0].strip()
                        elif 'Not After:' in line:
                            # Parse the date
                            date_str = line.split(':', 1)[1].strip()
                            try:
                                # Parse the date format from step CLI output
                                from datetime import datetime
                                # Try different date formats
                                try:
                                    not_after = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S %z')
                                except:
                                    try:
                                        not_after = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
                                    except:
                                        # If all parsing fails, use current time + 1 day as fallback
                                        not_after = datetime.now() + timedelta(days=1)
                                        self._logger.log(
                                            LogSeverity.WARNING,
                                            f"Failed to parse date '{date_str}', using fallback: {not_after}",
                                            CommandInfo(command="Parse date", output=f"Date parsing failed for {date_str}", exit_code=1, action="PARSE_DATE")
                                        )
                            except Exception as date_error:
                                self._logger.log(
                                    LogSeverity.WARNING,
                                    f"Date parsing error: {date_error}, using fallback",
                                    CommandInfo(command="Parse date", output=str(date_error), exit_code=1, action="PARSE_DATE")
                                )
                                not_after = datetime.now() + timedelta(days=1)
                    
                    if serial and subject:
                        return {
                            'serial': serial,
                            'subject': subject,
                            'expiry': not_after
                        }
                
                return None
                
            finally:
                # Clean up temporary file
                try:
                    os.unlink(cert_file_path)
                except:
                    pass
                    
        except Exception as e:
            self._logger.log(
                LogSeverity.WARNING,
                f"Failed to parse certificate content: {str(e)}",
                CommandInfo(command="Parse certificate content", output=str(e), exit_code=1, action="PARSE_CERT_CONTENT")
            )
            return None

    def _extract_csr_common_name(self, csr_content: str) -> Optional[str]:
        """Extract CommonName from CSR content"""
        try:
            import tempfile
            import os
            
            # Write CSR to temporary file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.csr', delete=False) as csr_file:
                csr_file.write(csr_content)
                csr_file_path = csr_file.name
            
            try:
                # Use step CLI to inspect the CSR
                command = f"step certificate inspect {csr_file_path}"
                output, exit_code = self._cli_wrapper.execute_command(command)
                
                if exit_code == 0:
                    # Parse the output to find CommonName
                    for line in output.split('\n'):
                        line = line.strip()
                        if 'Subject:' in line and 'CN=' in line:
                            # Extract CommonName from Subject line like "Subject: CN=test.example.com"
                            try:
                                # Find CN= part and extract the value
                                cn_start = line.find('CN=')
                                if cn_start != -1:
                                    cn_value = line[cn_start + 3:]  # Skip "CN="
                                    # If there are more parts, take only the first one
                                    if ',' in cn_value:
                                        cn_value = cn_value.split(',')[0]
                                    return cn_value.strip()
                            except Exception as parse_error:
                                self._logger.log(
                                    LogSeverity.WARNING,
                                    f"Failed to parse Subject line: {parse_error}",
                                    CommandInfo(command="Parse Subject", output=line, exit_code=1, action="PARSE_SUBJECT")
                                )
                
                return None
                
            finally:
                # Clean up temporary file
                try:
                    os.unlink(csr_file_path)
                except:
                    pass
                    
        except Exception as e:
            self._logger.log(
                LogSeverity.WARNING,
                f"Failed to extract CSR CommonName: {str(e)}",
                CommandInfo(command="Extract CSR CommonName", output=str(e), exit_code=1, action="EXTRACT_CSR_CN")
            )
            return None

    def get_renew_config(self, cert_path: str, trace_id: str = None) -> RenewConfig:
        """Get renewal configuration and systemd units"""
        return RenewConfig(
            renew_command="step ca renew /path/to/cert.crt /path/to/cert.key --force",
            systemd_service="""[Unit]
Description=Renew Step-CA Certificate
After=network.target

[Service]
Type=oneshot
User=step
ExecStart=/usr/bin/step ca renew /etc/step/certs/server.crt /etc/step/certs/server.key --force
ExecStartPost=/bin/systemctl reload nginx

[Install]
WantedBy=multi-user.target""",
            systemd_timer="""[Unit]
Description=Renew Step-CA Certificate Timer
Requires=step-renew.service

[Timer]
OnCalendar=daily
RandomizedDelaySec=3600
Persistent=true

[Install]
WantedBy=timers.target""",
            cron_example="0 2 * * * /usr/bin/step ca renew /etc/step/certs/server.crt /etc/step/certs/server.key --force && systemctl reload nginx"
        )

    def revoke_certificate_enhanced(self, cert_id: str, reason: str, passive: bool = True, trace_id: str = None) -> EnhancedRevocationResult:
        """Revoke certificate with reason codes and passive/active options"""
        with operation_lock_manager.acquire_lock(OperationType.CERTIFICATE_REVOCATION, resource_id=cert_id, trace_id=trace_id):
            try:
                if self._db_enabled:
                    # Update certificate status in database
                    revocation_date = datetime.now()
                    success = self._logger.db_logger.update_certificate_status(
                        cert_id, 
                        'revoked', 
                        reason, 
                        revocation_date
                    )
                    
                    if success:
                        message = f"Certificate {cert_id} marked as revoked (reason: {reason}, passive: {passive})"
                        
                        entry_id = self._logger.log(
                            LogSeverity.INFO,
                            message,
                            CommandInfo(command="Database revocation", output=f"Certificate {cert_id} status changed to revoked", exit_code=0, action="REVOKE_CERT_ENHANCED")
                        )
                        
                        crl_url = self.step_ca_url + "/crl" if not passive else None
                        
                        return EnhancedRevocationResult(
                            success=True,
                            message=message,
                            certificate_id=cert_id,
                            revocation_date=revocation_date,
                            crl_url=crl_url,
                            log_entry_id=entry_id
                        )
                    else:
                        message = f"Failed to update certificate {cert_id} status in database"
                        
                        entry_id = self._logger.log(
                            LogSeverity.ERROR,
                            message,
                            CommandInfo(command="Database revocation", output=f"Database update failed", exit_code=1, action="REVOKE_CERT_ENHANCED")
                        )
                        
                        return EnhancedRevocationResult(
                            success=False,
                            message=message,
                            certificate_id=cert_id,
                            revocation_date=revocation_date,
                            crl_url=None,
                            log_entry_id=entry_id
                        )
                else:
                    # Fallback if database not available
                    message = f"Database not available, cannot revoke certificate {cert_id}"
                    
                    entry_id = self._logger.log(
                        LogSeverity.WARNING,
                        message,
                        CommandInfo(command="Database revocation", output="Database not available", exit_code=0, action="REVOKE_CERT_ENHANCED")
                    )
                    
                    return EnhancedRevocationResult(
                        success=False,
                        message=message,
                        certificate_id=cert_id,
                        revocation_date=datetime.now(),
                        crl_url=None,
                        log_entry_id=entry_id
                    )
                    
            except Exception as e:
                success = False
                message = f"Failed to revoke certificate: {str(e)}"
                
                entry_id = self._logger.log(
                    LogSeverity.ERROR,
                    message,
                    CommandInfo(command="Database revocation", output=str(e), exit_code=1, action="REVOKE_CERT_ENHANCED")
                )
                
                return EnhancedRevocationResult(
                    success=success,
                    message=message,
                    certificate_id=cert_id,
                    revocation_date=datetime.now(),
                    crl_url=None,
                    log_entry_id=entry_id
                )

    async def get_ca_health(self, trace_id: str = None) -> dict:
        """Async version of CA health check"""
        try:
            health_command = self._commands.get_ca_health()
            health_output, health_exit_code = self._cli_wrapper.execute_command(health_command)
            
            is_healthy = health_exit_code == 0 and health_output.strip() == 'ok'
            
            return {
                "status": "healthy" if is_healthy else "unhealthy",
                "output": health_output,
                "exit_code": health_exit_code
            }
        except Exception as e:
            self._logger.log(
                LogSeverity.ERROR,
                f"Failed to check CA health: {e}",
                CommandInfo(command="step ca health", output=str(e), exit_code=1, action="GET_CA_HEALTH")
            )
            return {
                "status": "error",
                "output": str(e),
                "exit_code": 1
            }

    async def get_ca_info(self, trace_id: str = None) -> dict:
        """Get CA information"""
        try:
            # Try to get CA info via HTTP API first
            try:
                health_url = self.step_ca_url.replace('https://', 'http://') + '/health'
                async with httpx.AsyncClient(verify=False, timeout=10.0) as client:
                    response = await client.get(health_url)
                    if response.status_code == 200:
                        return {
                            "version": "running",
                            "url": self.step_ca_url,
                            "status": "online"
                        }
            except Exception:
                pass
            
            # Fallback to CLI
            version_command = "step version"
            version_output, version_exit_code = self._cli_wrapper.execute_command(version_command)
            
            return {
                "version": version_output.strip() if version_exit_code == 0 else "unknown",
                "url": self.step_ca_url,
                "status": "unknown"
            }
        except Exception as e:
            self._logger.log(
                LogSeverity.ERROR,
                f"Failed to get CA info: {e}",
                CommandInfo(command="step version", output=str(e), exit_code=1, action="GET_CA_INFO")
            )
            return {
                "version": "unknown",
                "url": self.step_ca_url,
                "status": "error"
            }

    async def get_root_certificate_async(self, trace_id: str = None) -> str:
        """Async version of get_root_certificate"""
        try:
            # Try HTTPS API first
            try:
                roots_url = self.step_ca_url + '/roots.pem'
                async with httpx.AsyncClient(verify=False, timeout=10.0) as client:
                    response = await client.get(roots_url)
                    if response.status_code == 200:
                        return response.text
            except Exception:
                pass
            
            # Fallback to CLI
            root_command = self._commands.get_root_certificate()
            root_output, root_exit_code = self._cli_wrapper.execute_command(root_command)
            
            if root_exit_code == 0:
                return root_output
            else:
                raise Exception(f"Failed to get root certificate: {root_output}")
                
        except Exception as e:
            self._logger.log(
                LogSeverity.ERROR,
                f"Failed to get root certificate: {e}",
                CommandInfo(command="step ca root", output=str(e), exit_code=1, action="GET_ROOT_CERT")
            )
            raise e

    async def get_intermediate_certificate_async(self, trace_id: str = None) -> str:
        """Get intermediate certificate from CA"""
        try:
            # Try to read from Step-CA Docker volume first
            try:
                with open('/home/step/certs/intermediate_ca.crt', 'r') as f:
                    return f.read()
            except FileNotFoundError:
                pass
            
            # Fallback to HTTP API
            try:
                intermediate_url = self.step_ca_url + '/1.0/sign'
                async with httpx.AsyncClient(verify=False, timeout=10.0) as client:
                    response = await client.get(intermediate_url)
                    if response.status_code == 200:
                        # This endpoint might not return the intermediate cert directly
                        # So we'll use the file approach as primary
                        pass
            except Exception:
                pass
            
            # If all else fails, raise an error
            raise Exception("Unable to retrieve intermediate certificate")
            
        except Exception as e:
            self._logger.log(
                LogSeverity.ERROR,
                f"Failed to get intermediate certificate: {str(e)}",
                CommandInfo(command="get_intermediate_certificate", output=str(e), exit_code=1, action="GET_INTERMEDIATE_CERT")
            )
            raise e

    def get_certificate_detail(self, cert_id: str, trace_id: str = None):
        """Get detailed information about a specific certificate"""
        try:
            if self._db_enabled:
                # Get certificate from database
                db_cert = self._logger.db_logger.get_certificate(cert_id)
                if db_cert:
                    return {
                        "id": db_cert['id'],
                        "name": db_cert['name'],
                        "status": db_cert['status'],
                        "expirationDate": db_cert['expiration_date'],
                        "issuer": "Step-CA Intermediate CA",
                        "serialNumber": db_cert['id'],
                        "subjectAlternativeNames": db_cert['subject_alternative_names'],
                        "keyUsage": db_cert['key_usage'],
                        "extendedKeyUsage": db_cert['extended_key_usage'],
                        "revocationReason": db_cert['revocation_reason'],
                        "revocationDate": db_cert['revocation_date']
                    }
                else:
                    return None
            else:
                # Fallback if database not available
                self._logger.log(
                    LogSeverity.WARNING,
                    "Database not available, cannot retrieve certificate details",
                    CommandInfo(command="get_certificate_detail", output="Database not available", exit_code=0, action="GET_CERT_DETAIL")
                )
                return None
            
        except Exception as e:
            self._logger.log(
                LogSeverity.ERROR,
                f"Failed to get certificate detail: {str(e)}",
                CommandInfo(command="get_certificate_detail", output=str(e), exit_code=1, action="GET_CERT_DETAIL")
            )
            return None

    def download_certificate(self, cert_id: str, trace_id: str = None):
        """Download certificate content"""
        try:
            if self._db_enabled:
                db_cert = self._logger.db_logger.get_certificate(cert_id)
                if db_cert and db_cert['certificate_content']:
                    return {
                        'certificate_content': db_cert['certificate_content'],
                        'certificate_chain': db_cert['certificate_chain']
                    }
                else:
                    return None
            else:
                self._logger.log(
                    LogSeverity.WARNING,
                    "Database not available, cannot download certificate",
                    CommandInfo(command="download_certificate", output="Database not available", exit_code=0, action="DOWNLOAD_CERT")
                )
                return None
            
        except Exception as e:
            self._logger.log(
                LogSeverity.ERROR,
                f"Failed to download certificate: {str(e)}",
                CommandInfo(command="download_certificate", output=str(e), exit_code=1, action="DOWNLOAD_CERT")
            )
            return None

    def download_private_key(self, cert_id: str, trace_id: str = None):
        """Download private key content"""
        try:
            if self._db_enabled:
                db_cert = self._logger.db_logger.get_certificate(cert_id)
                if db_cert and db_cert['private_key']:
                    return {
                        'private_key': db_cert['private_key']
                    }
                else:
                    # For CSR-signed certificates, we don't have private keys
                    # Return a helpful message
                    return {
                        'private_key': f"# Private key not available for certificate {cert_id}\n# This certificate was signed from a CSR (Certificate Signing Request)\n# The private key was generated by the client, not stored by the CA\n# Please use the original private key that was used to generate the CSR"
                    }
            else:
                self._logger.log(
                    LogSeverity.WARNING,
                    "Database not available, cannot download private key",
                    CommandInfo(command="download_private_key", output="Database not available", exit_code=0, action="DOWNLOAD_KEY")
                )
                return None
            
        except Exception as e:
            self._logger.log(
                LogSeverity.ERROR,
                f"Failed to download private key: {str(e)}",
                CommandInfo(command="download_private_key", output=str(e), exit_code=1, action="DOWNLOAD_KEY")
            )
            return None


class _Commands:
    def __init__(self, step_ca_url: str):
        self.step_ca_url = step_ca_url

    def list_certificates(self):
        # Note: Step-CA CLI doesn't have a built-in certificate list command
        # This would need to be implemented via HTTP API or database access
        return "echo '[]'"

    def generate_certificate(self, key_name: str, key_type: KeyType, duration: int):
        key_flag = "--kty EC" if key_type == KeyType.ECDSA else "--kty RSA"
        return f"step ca certificate {key_name} {key_name}.crt {key_name}.key {key_flag} --not-after {duration}h --ca-url {self.step_ca_url} --root /home/step/certs/root_ca.crt"

    def renew_certificate(self, cert_id: str, duration: int):
        return f"step ca renew {cert_id}.crt {cert_id}.key --ca-url {self.step_ca_url} --root /home/step/certs/root_ca.crt"

    def revoke_certificate(self, cert_id: str):
        return f"step ca revoke --cert {cert_id}.crt --key {cert_id}.key --ca-url {self.step_ca_url} --root /home/step/certs/root_ca.crt"

    def get_ca_health(self):
        return f"step ca health --ca-url {self.step_ca_url} --root /home/step/certs/root_ca.crt"

    def get_root_certificate(self):
        return f"step ca root --ca-url {self.step_ca_url} --fingerprint 9823af20a2b352042adb4bde31089179ab864f470f2ea946088a0a24848feb53"

    def create_eab_credentials(self, kid: str, hmac_key: str, description: Optional[str] = None):
        command = f"step ca eab create --kid {kid} --hmac-key {hmac_key} --ca-url {self.step_ca_url}"
        if description:
            command += f" --description {description}"
        return command

    def generate_ott(self, subject: str):
        return f"step ca token {subject} --provisioner admin --ca-url {self.step_ca_url} --root /home/step/certs/root_ca.crt --password-file /home/step/secrets/password"

    def sign_csr(self, csr_file_path: str, ott: str):
        return f"step ca sign {csr_file_path} /tmp/output.crt --token {ott} --ca-url {self.step_ca_url} --root /home/step/certs/root_ca.crt --password-file /home/step/secrets/password"

    def revoke_certificate_enhanced(self, cert_id: str, reason: str, passive: bool):
        # For now, we'll use a placeholder since we need the actual certificate serial number
        # The proper approach would be to extract the serial from the certificate content
        # or store the serial number when certificates are created
        command = f"step ca revoke --serial {cert_id} --reason {reason} --ca-url {self.step_ca_url} --root /home/step/certs/root_ca.crt"
        if passive:
            command += " --passive"
        return command
