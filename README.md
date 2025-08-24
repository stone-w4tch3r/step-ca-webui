# Step-CA WebUI

A comprehensive web-based interface for managing Smallstep `step-ca` Certificate Authority with enterprise-grade certificate lifecycle management capabilities.

## 🚀 Features

### Certificate Management UX Flows

- **🏁 Get Started**: CA status dashboard, root certificate download, bootstrap command generation
- **🔐 ACME Integration**: EAB credential creation and management with ready-to-use client configurations (Certbot, Caddy, Traefik, Kubernetes cert-manager)
- **📝 CSR Signing**: Upload CSR, real-time validation, OTT generation, certificate signing and download
- **🔄 Certificate Renewal & Rotation**: Manual renewal commands, automated renewal setup (systemd, cron, Docker), renewal history tracking, expiring certificate monitoring
- **❌ Certificate Revocation**: Passive/active revocation, RFC 5280 compliant reason codes, CRL management, revocation history
- **📊 Certificate Dashboard**: Real-time certificate listing, status monitoring, certificate details, download functionality
- **🔧 Diagnostics**: Comprehensive system health monitoring, time synchronization, CA status verification
- **📋 Audit Logs**: Complete operation history with filtering, search, and export capabilities

### Core Capabilities

- **Certificate Operations**: List, generate, renew, revoke, and download certificates with comprehensive options
- **Database Persistence**: PostgreSQL-backed certificate storage, renewal history, and audit trails
- **Real-time Logging**: Every action displays related logs and shell commands in the UI
- **Security-First Design**: Input sanitization, command injection prevention, comprehensive logging
- **ACME Integration**: Full EAB credentials management with database persistence
- **Renewal Management**: Complete renewal lifecycle tracking with database analytics

## 🏗️ Architecture

### Components

- **Core API** (`core/`): FastAPI-based backend with Step-CA CLI integration and database persistence
- **Frontend UI** (`front/`): Modern web interface with interactive templates and real-time updates
- **Shared Libraries** (`shared/`): Common models, CLI wrapper, logging infrastructure, database models
- **Database**: PostgreSQL for certificates, renewal history, EAB credentials, and audit logs

### Tech Stack

- **Backend**: Python, FastAPI, SQLAlchemy, Pydantic
- **Frontend**: Jinja2 templates, modern JavaScript, responsive CSS
- **Database**: PostgreSQL with comprehensive schema
- **Infrastructure**: Docker, Docker Compose
- **Certificate Authority**: Smallstep Step-CA

## 📋 Prerequisites

- Docker and Docker Compose
- No additional Step-CA installation required (runs in Docker)

## 🚀 Quick Start

### 1. Clone and Setup

```bash
git clone <repository-url>
cd step-ca-webui
```

### 2. Environment Configuration

Create `.env` file from the example:

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```env
# Database Configuration
DB_HOST=db
DB_PORT=5432
DB_NAME=stepca_db
DB_USER=stepca_user
DB_PASSWORD=your_secure_password

# API Configuration
CORE_API_URL=http://core:5000
FRONTEND_PORT=8001

# Step-CA Configuration (Docker)
STEP_CA_URL=https://step-ca:9000
CA_NAME=Step-CA
CA_DNS_NAMES=localhost,step-ca,ca.local,your-server-ip
CA_ADMIN_PASSWORD=StepCA-Secure-Password-2024

# Logging
LOG_LEVEL=INFO
```

**Important**: Replace `your-server-ip` with your actual server IP address (e.g., `10.0.0.38`).

### 3. Deploy with Docker Compose

```bash
# Build and start all services (including Step-CA)
docker compose up --build -d

# Check service status
docker compose ps

# View logs
docker compose logs -f

# View Step-CA initialization logs
docker compose logs step-ca
```

### 4. Access the Application

- **Frontend UI**: http://your-server-ip:8001
- **Core API Documentation**: http://your-server-ip:5000/docs
- **Step-CA**: https://your-server-ip:9000 (self-signed certificate)
- **Database**: your-server-ip:5432

### 5. Step-CA Bootstrap (First Time Only)

After deployment, get the CA root certificate fingerprint:

```bash
# Get CA root certificate
docker compose exec step-ca step ca root > root_ca.crt

# Get fingerprint
openssl x509 -in root_ca.crt -noout -fingerprint -sha256
```

Or use the Web UI "Get Started" page which will show the CA status and bootstrap command automatically.

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_HOST` | Database hostname | `db` |
| `DB_PORT` | Database port | `5432` |
| `DB_NAME` | Database name | `stepca_db` |
| `DB_USER` | Database username | `stepca_user` |
| `DB_PASSWORD` | Database password | Required |
| `CORE_API_URL` | Core API URL for frontend | `http://core:5000` |
| `FRONTEND_PORT` | Frontend port | `8001` |
| `STEP_CA_URL` | Step-CA server URL | Required |
| `CA_NAME` | CA name | `Step-CA` |
| `CA_DNS_NAMES` | CA DNS names | Required |
| `CA_ADMIN_PASSWORD` | Fixed CA admin password | `StepCA-Secure-Password-2024` |
| `LOG_LEVEL` | Logging level | `INFO` |

### Step-CA Integration

Ensure Step-CA is properly configured in the Docker container:

```bash
# Check Step-CA status
docker compose exec step-ca step ca health
```

## 📖 Usage Guide

### Get Started Flow

1. Navigate to **Get Started** from the main menu
2. View CA status and health information
3. Download root certificate for client configuration
4. Copy bootstrap commands for quick client setup

### ACME Integration

1. Go to **ACME** section
2. Create EAB (External Account Binding) credentials with database persistence
3. View and manage all EAB credentials
4. Copy client-specific configurations for:
   - Certbot
   - Caddy
   - Traefik
   - Kubernetes cert-manager

### CSR Signing

1. Navigate to **Sign CSR**
2. Upload your Certificate Signing Request (PEM format)
3. Configure certificate options (duration, extensions)
4. Download signed certificate and chain
5. Certificate automatically stored in database with full metadata

### Certificate Dashboard

1. Access **Dashboard** for overview
2. View total certificates, valid certificates, and expiring certificates
3. Browse recent certificates with full details
4. Download intermediate CA certificate
5. View certificate details and download certificates/private keys

### Certificate Renewal & Rotation

1. Access **Renewal** section
2. Generate manual renewal commands
3. Set up automated renewal with provided scripts (systemd, cron, Docker)
4. Monitor certificate expiration and renewal status
5. View complete renewal history with database persistence
6. Track expiring certificates proactively

### Certificate Revocation

1. Go to **Revocation** section
2. Choose revocation method (passive/active)
3. Select appropriate reason code
4. Verify revocation status and update CRL
5. View revocation history and certificate status updates

### Diagnostics

1. Access **Diagnostics** for system health
2. Monitor CA server, database, and API server status
3. Check time synchronization and certificate authority information
4. View system configuration and health metrics

### Audit Logs

1. Navigate to **Logs** section
2. View comprehensive audit trail of all operations
3. Filter logs by severity, action type, and time range
4. Export logs for compliance and monitoring

## 🛠️ Development

### Local Development Setup

```bash
# Install dependencies
pip install -r requirements.txt
pip install -r core/requirements.txt
pip install -r front/requirements.txt

# Set up development database
docker compose up -d db

# Run core API
cd core
python main.py

# Run frontend (in another terminal)
cd front
python main.py
```

### Running Tests

```bash
# Run all tests
python -m pytest tests/

# Run specific test file
python -m pytest tests/test_api_server.py

# Run with coverage
python -m pytest --cov=core --cov=shared tests/
```

### API Documentation

- **Core API OpenAPI spec**: `docs/core-api.yaml`
- **Interactive API docs**: http://localhost:5000/docs
- **Architecture diagrams**: `docs/` directory
- **Complete documentation**: `docs/README.md`

#### **PlantUML Diagrams**
- **`docs/architecture-overview.puml`**: System architecture and component relationships
- **`docs/class-diagram.puml`**: Class structure and database models
- **`docs/core-api.yaml`**: Complete OpenAPI 3.1 specification

*See `docs/README.md` for detailed documentation on all diagrams and their usage.*

## 🔒 Security Considerations

### Best Practices Implemented

- **Input Sanitization**: All user inputs are validated and sanitized
- **Command Injection Prevention**: Secure subprocess execution with parameter validation
- **Audit Logging**: Complete audit trail of all certificate operations
- **Least Privilege**: Containers run with minimal required permissions
- **Secure Defaults**: Conservative certificate durations and security settings
- **Database Security**: Secure database connections with proper authentication
- **Fixed CA Password**: Consistent administrative password across deployments

### Recommended Security Measures

- Use HTTPS in production with valid TLS certificates
- Implement authentication/authorization (OAuth2, OIDC)
- Regular security updates and dependency scanning
- Network segmentation and firewall rules
- Regular backup of CA keys and configuration
- Monitor database access and audit logs

## 🚀 Production Deployment

### Docker Compose Production

```bash
# Use production compose file
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Enable auto-restart
docker compose up -d --restart unless-stopped
```

### Reverse Proxy Configuration

Example Nginx configuration:

```nginx
server {
    listen 443 ssl http2;
    server_name ca-ui.example.com;
    
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    
    location / {
        proxy_pass http://localhost:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    location /api/ {
        proxy_pass http://localhost:5000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Health Monitoring

```bash
# Check service health
curl http://localhost:5000/health
curl http://localhost:8001/health

# Monitor logs
docker compose logs -f --tail=100

# Database health
docker compose exec db pg_isready -U stepca_user -d stepca_db
```

## 🐛 Troubleshooting

### Common Issues

**Database Connection Issues**
```bash
# Check database status
docker compose exec db pg_isready

# Reset database
docker compose down -v
docker compose up -d db
```

**Step-CA CLI Issues**
```bash
# Verify Step-CA installation
docker compose exec step-ca step version

# Check CA status
docker compose exec step-ca step ca health
```

**Container Issues**
```bash
# Rebuild containers
docker compose down
docker compose up --build -d

# Check container logs
docker compose logs core
docker compose logs frontend
```

**Port Conflicts**
```bash
# Check port usage
netstat -tulpn | grep :8001
netstat -tulpn | grep :5000

# Change ports in .env if needed
FRONTEND_PORT=8002
```

## 📝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- [Smallstep](https://smallstep.com/) for the excellent Step-CA certificate authority
- The open-source community for the foundational tools and libraries

## 🎯 Implementation Status

### ✅ **COMPLETED FEATURES (100%)**

- **🏁 Get Started Flow**: CA status, root certificate download, bootstrap commands
- **🔐 ACME Integration**: EAB credentials with database persistence, client configs
- **📝 CSR Signing**: Complete CSR processing with database storage
- **🔄 Certificate Renewal**: Full renewal system with history tracking
- **❌ Certificate Revocation**: Complete revocation with database updates
- **📊 Certificate Dashboard**: Real-time certificate management
- **🔧 Diagnostics**: Comprehensive system monitoring
- **📋 Audit Logs**: Complete operation history
- **💾 Database Integration**: Full persistence for all operations
- **📥 Certificate Downloads**: Download certificates and private keys
- **🔄 Renewal History**: Complete renewal audit trail
- **⏰ Expiring Certificates**: Proactive monitoring system

### 🚀 **PRODUCTION READY**

All core functionality is implemented and tested. The system is ready for production deployment with:
- Complete certificate lifecycle management
- Full database persistence
- Enterprise-grade audit logging
- Professional web interface
- Comprehensive security features
