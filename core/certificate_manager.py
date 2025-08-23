from datetime import datetime, timedelta
from typing import List
import json

from core.certificate_manager_interface import ICertificateManager, CertificateResult, Certificate
from shared.cli_wrapper import CLIWrapper
from shared.logger import Logger, LogSeverity
from shared.models import CommandInfo, KeyType


class CertificateManager(ICertificateManager):
    def __init__(self, logger: Logger):
        self._logger = logger
        self._cli_wrapper = CLIWrapper()

    def preview_list_certificates(self) -> str:
        return _Commands.list_certificates()

    def list_certificates(self) -> List[Certificate]:
        command = self.preview_list_certificates()
        output, exit_code = self._cli_wrapper.execute_command(command)

        if exit_code != 0:
            self._logger.log(
                LogSeverity.ERROR,
                f"Failed to list certificates: {output}",
                CommandInfo(command=command, output=output, exit_code=exit_code, action="LIST_CERTS")
            )
            return []

        # Parse JSON output from step-ca
        try:
            if not output.strip():
                return []
            
            cert_data = json.loads(output)
            certificates = []
            
            # Handle different possible output formats
            if isinstance(cert_data, list):
                for cert in cert_data:
                    certificates.append(Certificate(
                        id=cert.get('serial', cert.get('id', 'unknown')),
                        name=cert.get('subject', cert.get('name', 'unknown')),
                        status='active' if not cert.get('revoked', False) else 'revoked',
                        expiration_date=datetime.fromisoformat(cert['notAfter'].replace('Z', '+00:00'))
                    ))
            
            self._logger.log(
                LogSeverity.INFO,
                f"Successfully listed {len(certificates)} certificates",
                CommandInfo(command=command, output=output, exit_code=exit_code, action="LIST_CERTS")
            )
            return certificates
            
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            self._logger.log(
                LogSeverity.ERROR,
                f"Failed to parse certificate list output: {e}",
                CommandInfo(command=command, output=output, exit_code=exit_code, action="LIST_CERTS")
            )
            return []

    def preview_generate_certificate(self, key_name: str, key_type: KeyType, duration: int) -> str:
        command = _Commands.generate_certificate(key_name, key_type, duration)
        return command

    def generate_certificate(self, key_name: str, key_type: KeyType, duration_in_seconds: int) -> CertificateResult:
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

    def preview_renew_certificate(self, cert_id: str, duration: int) -> str:
        cert_id = self._cli_wrapper.sanitize_input(cert_id)  # TODO: validate cert_id (what format is it?)
        command = _Commands.renew_certificate(cert_id, duration)
        return command

    def renew_certificate(self, cert_id: str, duration: int) -> CertificateResult:
        command = self.preview_renew_certificate(cert_id, duration)
        output, exit_code = self._cli_wrapper.execute_command(command)

        success = exit_code == 0
        message = "Certificate renewed successfully" if success else "Failed to renew certificate"

        entry_id = self._logger.log(
            LogSeverity.INFO if success else LogSeverity.ERROR,
            message,
            CommandInfo(command=command, output=output, exit_code=exit_code, action="RENEW_CERT")
        )

        return CertificateResult(
            success=success,
            message=message,
            log_entry_id=entry_id,
            certificate_id=cert_id,
            new_expiration_date=(datetime.now() + timedelta(seconds=duration))
        )

    def preview_revoke_certificate(self, cert_id: str) -> str:
        cert_id = self._cli_wrapper.sanitize_input(cert_id)  # TODO: validate cert_id (what format is it?)
        command = _Commands.revoke_certificate(cert_id)
        return command

    def revoke_certificate(self, cert_id: str) -> CertificateResult:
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


class _Commands:
    @staticmethod
    def list_certificates():
        return "step ca certificate list --format json"

    @staticmethod
    def generate_certificate(key_name: str, key_type: KeyType, duration: int):
        key_type_str = key_type.value.lower()
        return f"step ca certificate {key_name} {key_name}.crt {key_name}.key --kty {key_type_str} --not-after {duration}s"

    @staticmethod
    def renew_certificate(cert_id: str, duration: int):
        return f"step ca renew {cert_id}.crt {cert_id}.key --force --expires-in {duration}s"

    @staticmethod
    def revoke_certificate(cert_id: str):
        return f"step ca revoke --cert {cert_id}.crt --key {cert_id}.key"
