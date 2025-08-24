import os
from typing import List, Optional
from datetime import datetime

from pydantic import BaseModel, Field
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    DateTime,
    Enum,
    JSON,
    Sequence,
    text,
    Text,
    ARRAY,
    Boolean,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.sql import func

from shared.db_logger_interface import IDBLogger
from shared.models import LogEntry, LogsFilter, Paging, LogSeverity, CommandInfo

_Base = declarative_base()


class LogEntryModel(_Base):
    __tablename__ = "log_entries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    severity = Column(Enum(LogSeverity))
    message = Column(String)
    trace_id = Column(String)
    command_info = Column(JSON)


class CertificateModel(_Base):
    __tablename__ = "certificates"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    status = Column(String, nullable=False, default='active')
    expiration_date = Column(DateTime(timezone=True), nullable=False)
    certificate_content = Column(Text, nullable=False)
    certificate_chain = Column(Text)
    private_key = Column(Text)
    csr_content = Column(Text)
    subject_alternative_names = Column(ARRAY(String))
    key_usage = Column(ARRAY(String))
    extended_key_usage = Column(ARRAY(String))
    revocation_reason = Column(String)
    revocation_date = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


class EABCredentialsModel(_Base):
    __tablename__ = "eab_credentials"

    id = Column(Integer, primary_key=True, autoincrement=True)
    kid = Column(String, unique=True, nullable=False)
    hmac_key = Column(Text, nullable=False)
    description = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())
    is_active = Column(Boolean, default=True)
    last_used = Column(DateTime(timezone=True))
    usage_count = Column(Integer, default=0)


class DbConnectionModel(BaseModel):
    DB_HOST: str = Field(..., min_length=1)
    DB_PORT: int = Field(..., gt=0, lt=65536)
    DB_NAME: str = Field(..., min_length=1)
    DB_USER: str = Field(..., min_length=1)
    DB_PASSWORD: str = Field(..., min_length=1)


class DBLogger(IDBLogger):
    """
    DBLogger class for managing database operations related to logging using SQLAlchemy.

    Required environment variables:
    - DB_HOST: The hostname of the database server
    - DB_PORT: The port number of the database server
    - DB_NAME: The name of the database
    - DB_USER: The username for database authentication
    - DB_PASSWORD: The password for database authentication

    Make sure to set these variables in your .env file or environment.
    """

    def __init__(self, connection_string: str = None, is_test: bool = False):
        if is_test:
            return

        if connection_string:
            # Use provided connection string
            url = connection_string
        else:
            # Fall back to individual environment variables
            connection = DbConnectionModel(
                DB_HOST=os.getenv("DB_HOST"),
                DB_PORT=os.getenv("DB_PORT"),
                DB_NAME=os.getenv("DB_NAME"),
                DB_USER=os.getenv("DB_USER"),
                DB_PASSWORD=os.getenv("DB_PASSWORD"),
            )

            url = (
                "postgresql://"
                + f"{connection.DB_USER}:{connection.DB_PASSWORD}"
                + f"@{connection.DB_HOST}:{connection.DB_PORT}/{connection.DB_NAME}"
            )
        
        self.engine = create_engine(url)
        self.Session = sessionmaker(bind=self.engine)
        _Base.metadata.create_all(self.engine)

    def insert_log(self, log_entry: LogEntry) -> None:
        with self.Session() as session:
            db_log_entry = LogEntryModel(
                timestamp=log_entry.timestamp,
                severity=log_entry.severity,
                message=log_entry.message,
                trace_id=log_entry.trace_id,
                command_info=log_entry.command_info.model_dump()
                if log_entry.command_info
                else None,
            )
            session.add(db_log_entry)
            session.commit()

    def get_logs(self, filters: LogsFilter, paging: Paging) -> List[LogEntry]:
        with self.Session() as session:
            query = session.query(LogEntryModel)

            if filters.trace_id:
                query = query.filter(LogEntryModel.trace_id == filters.trace_id)

            if filters.commands_only:
                query = query.filter(LogEntryModel.command_info.isnot(None))

            query = query.filter(
                LogEntryModel.severity.in_([s.value for s in filters.severity])
            )

            query = query.order_by(LogEntryModel.timestamp.desc())
            query = query.limit(paging.page_size).offset(
                (paging.page - 1) * paging.page_size
            )

            results = query.all()

            return [
                LogEntry(
                    entry_id=result.id,
                    timestamp=result.timestamp,
                    severity=result.severity,
                    message=result.message,
                    trace_id=result.trace_id,
                    command_info=(
                        CommandInfo.model_validate(result.command_info)
                        if result.command_info
                        else None
                    ),
                )
                for result in results
            ]

    def get_log_entry(self, log_id: int) -> Optional[LogEntry]:
        with self.Session() as session:
            result = (
                session.query(LogEntryModel).filter(LogEntryModel.id == log_id).first()
            )
            if result:
                return LogEntry(
                    entry_id=result.id,
                    timestamp=result.timestamp,
                    severity=result.severity,
                    message=result.message,
                    trace_id=result.trace_id,
                    command_info=(
                        CommandInfo.model_validate(result.command_info)
                        if result.command_info
                        else None
                    ),
                )
            return None

    def insert_certificate(self, certificate_data: dict) -> bool:
        """Insert a new certificate into the database"""
        try:
            with self.Session() as session:
                db_cert = CertificateModel(**certificate_data)
                session.add(db_cert)
                session.commit()
                return True
        except Exception as e:
            print(f"Error inserting certificate: {e}")
            return False

    def get_certificate(self, cert_id: str) -> Optional[dict]:
        """Get a certificate by ID from the database"""
        try:
            with self.Session() as session:
                db_cert = session.query(CertificateModel).filter(CertificateModel.id == cert_id).first()
                if db_cert:
                    return {
                        "id": db_cert.id,
                        "name": db_cert.name,
                        "status": db_cert.status,
                        "expiration_date": db_cert.expiration_date,
                        "certificate_content": db_cert.certificate_content,
                        "certificate_chain": db_cert.certificate_chain,
                        "private_key": db_cert.private_key,
                        "csr_content": db_cert.csr_content,
                        "subject_alternative_names": db_cert.subject_alternative_names,
                        "key_usage": db_cert.key_usage,
                        "extended_key_usage": db_cert.extended_key_usage,
                        "revocation_reason": db_cert.revocation_reason,
                        "revocation_date": db_cert.revocation_date,
                        "created_at": db_cert.created_at,
                        "updated_at": db_cert.updated_at
                    }
                return None
        except Exception as e:
            print(f"Error getting certificate: {e}")
            return None

    def list_certificates(self) -> List[dict]:
        """List all certificates from the database"""
        try:
            with self.Session() as session:
                db_certs = session.query(CertificateModel).order_by(CertificateModel.created_at.desc()).all()
                certificates = []
                for db_cert in db_certs:
                    cert = {
                        "id": db_cert.id,
                        "name": db_cert.name,
                        "status": db_cert.status,
                        "expiration_date": db_cert.expiration_date,
                        "certificate_content": db_cert.certificate_content,
                        "certificate_chain": db_cert.certificate_chain,
                        "private_key": db_cert.private_key,
                        "csr_content": db_cert.csr_content,
                        "subject_alternative_names": db_cert.subject_alternative_names,
                        "key_usage": db_cert.key_usage,
                        "extended_key_usage": db_cert.extended_key_usage,
                        "revocation_reason": db_cert.revocation_reason,
                        "revocation_date": db_cert.revocation_date,
                        "created_at": db_cert.created_at,
                        "updated_at": db_cert.updated_at
                    }
                    certificates.append(cert)
                return certificates
        except Exception as e:
            print(f"Error listing certificates: {e}")
            return []

    def update_certificate_status(self, cert_id: str, status: str, revocation_reason: str = None, revocation_date = None) -> bool:
        """Update certificate status (e.g., to revoked)"""
        try:
            with self.Session() as session:
                db_cert = session.query(CertificateModel).filter(CertificateModel.id == cert_id).first()
                if db_cert:
                    db_cert.status = status
                    if revocation_reason:
                        db_cert.revocation_reason = revocation_reason
                    if revocation_date:
                        db_cert.revocation_date = revocation_date
                    session.commit()
                    return True
                return False
        except Exception as e:
            print(f"Error updating certificate status: {e}")
            return False

    def insert_eab_credentials(self, eab_data: dict) -> bool:
        """Insert new EAB credentials into the database"""
        try:
            with self.Session() as session:
                db_eab = EABCredentialsModel(**eab_data)
                session.add(db_eab)
                session.commit()
                return True
        except Exception as e:
            print(f"Error inserting EAB credentials: {e}")
            return False

    def get_eab_credentials(self, kid: str = None) -> List[dict]:
        """Get EAB credentials from the database"""
        try:
            with self.Session() as session:
                if kid:
                    db_eab = session.query(EABCredentialsModel).filter(EABCredentialsModel.kid == kid).first()
                    if db_eab:
                        return [{
                            "id": db_eab.id,
                            "kid": db_eab.kid,
                            "hmac_key": db_eab.hmac_key,
                            "description": db_eab.description,
                            "created_at": db_eab.created_at,
                            "updated_at": db_eab.updated_at,
                            "is_active": db_eab.is_active,
                            "last_used": db_eab.last_used,
                            "usage_count": db_eab.usage_count
                        }]
                    return []
                else:
                    db_eabs = session.query(EABCredentialsModel).order_by(EABCredentialsModel.created_at.desc()).all()
                    eabs = []
                    for db_eab in db_eabs:
                        eab = {
                            "id": db_eab.id,
                            "kid": db_eab.kid,
                            "hmac_key": db_eab.hmac_key,
                            "description": db_eab.description,
                            "created_at": db_eab.created_at,
                            "updated_at": db_eab.updated_at,
                            "is_active": db_eab.is_active,
                            "last_used": db_eab.last_used,
                            "usage_count": db_eab.usage_count
                        }
                        eabs.append(eab)
                    return eabs
        except Exception as e:
            print(f"Error getting EAB credentials: {e}")
            return []

    def update_eab_usage(self, kid: str) -> bool:
        """Update EAB credentials usage statistics"""
        try:
            with self.Session() as session:
                db_eab = session.query(EABCredentialsModel).filter(EABCredentialsModel.kid == kid).first()
                if db_eab:
                    db_eab.last_used = datetime.now()
                    db_eab.usage_count += 1
                    session.commit()
                    return True
                return False
        except Exception as e:
            print(f"Error updating EAB usage: {e}")
            return False

    def deactivate_eab_credentials(self, kid: str) -> bool:
        """Deactivate EAB credentials"""
        try:
            with self.Session() as session:
                db_eab = session.query(EABCredentialsModel).filter(EABCredentialsModel.kid == kid).first()
                if db_eab:
                    db_eab.is_active = False
                    session.commit()
                    return True
                return False
        except Exception as e:
            print(f"Error deactivating EAB credentials: {e}")
            return False
