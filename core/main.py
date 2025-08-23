import os
from core.api_server import APIServer
from core.certificate_manager import CertificateManager
from core.trace_id_handler import TraceIdHandler
from shared.db_logger import DBLogger
from shared.logger import Logger, TraceIdProvider

# Get environment variables
db_connection_string = os.getenv('DB_CONNECTION_STRING', 'postgresql://stepca_user:stepca_password@localhost:5432/stepca_webui')
api_port = int(os.getenv('API_PORT', '5000'))
log_level = os.getenv('LOG_LEVEL', 'INFO')

# Initialize real implementations
db_logger = DBLogger(db_connection_string)
logger = Logger(
    TraceIdProvider(lambda: TraceIdHandler.get_current_trace_id()), 
    db_logger
)
certificate_manager = CertificateManager(logger)
api_server = APIServer(certificate_manager, logger, "0.0.1", api_port)
app = api_server.App

if __name__ == "__main__":
    api_server.run()
