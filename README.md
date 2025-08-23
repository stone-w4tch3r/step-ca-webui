# Step-CA WebUI

A comprehensive web-based interface for managing Smallstep `step-ca` Certificate Authority with enterprise-grade certificate lifecycle management capabilities.

## 🚀 Features

### Certificate Management UX Flows

- **🏁 Get Started**: CA status dashboard, root certificate download, bootstrap command generation
- **🔐 ACME Integration**: EAB credential creation with ready-to-use client configurations (Certbot, Caddy, Traefik, Kubernetes cert-manager)
- **📝 CSR Signing**: Upload CSR, real-time validation, OTT generation, certificate signing and download
- **🔄 Certificate Renewal**: Manual renewal commands, automated renewal setup (systemd, cron, Docker), monitoring tools
- **❌ Certificate Revocation**: Passive/active revocation, RFC 5280 compliant reason codes, CRL management

### Core Capabilities

- **Certificate Operations**: List, generate, renew, and revoke certificates with comprehensive options
- **Real-time Logging**: Every action displays related logs and shell commands in the UI
- **Audit Trail**: Complete command history with filtering and search capabilities
- **Security-First Design**: Input sanitization, command injection prevention, comprehensive logging

## 🏗️ Architecture

### Components

- **Core API** (`core/`): FastAPI-based backend with Step-CA CLI integration
- **Frontend UI** (`front/`): Modern web interface with interactive templates
- **Shared Libraries** (`shared/`): Common models, CLI wrapper, logging infrastructure
- **Database**: PostgreSQL for audit logs and application state

### Tech Stack

- **Backend**: Python, FastAPI, SQLAlchemy, Pydantic
- **Frontend**: Jinja2 templates, modern JavaScript, responsive CSS
- **Database**: PostgreSQL
- **Infrastructure**: Docker, Docker Compose
- **Certificate Authority**: Smallstep Step-CA

## 📋 Prerequisites

- Docker and Docker Compose
- Smallstep Step-CA installed and configured on the host system
- PostgreSQL (provided via Docker Compose)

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
CORE_API_URL=http://core-api:5000

# Step-CA Configuration
STEP_CA_URL=https://your-ca.example.com
STEP_CA_ROOT=/path/to/root_ca.crt
```

### 3. Deploy with Docker Compose

```bash
# Build and start all services
docker-compose up --build -d

# Check service status
docker-compose ps

# View logs
docker-compose logs -f
```

### 4. Access the Application

- **Frontend UI**: http://localhost:8000
- **Core API Documentation**: http://localhost:5000/docs
- **Database**: localhost:5432

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_HOST` | Database hostname | `db` |
| `DB_PORT` | Database port | `5432` |
| `DB_NAME` | Database name | `stepca_db` |
| `DB_USER` | Database username | `stepca_user` |
| `DB_PASSWORD` | Database password | Required |
| `CORE_API_URL` | Core API URL for frontend | `http://core-api:5000` |
| `STEP_CA_URL` | Step-CA server URL | Required |
| `STEP_CA_ROOT` | Path to root certificate | Required |

### Step-CA Integration

Ensure Step-CA is properly configured on your host system:

```bash
# Initialize Step-CA (if not already done)
step ca init

# Start Step-CA server
step-ca $(step path)/config/ca.json
```

## 📖 Usage Guide

### Get Started Flow

1. Navigate to **Get Started** from the main menu
2. View CA status and health information
3. Download root certificate for client configuration
4. Copy bootstrap commands for quick client setup

### ACME Integration

1. Go to **ACME** section
2. Create EAB (External Account Binding) credentials
3. Copy client-specific configurations for:
   - Certbot
   - Caddy
   - Traefik
   - Kubernetes cert-manager

### CSR Signing

1. Navigate to **Sign CSR**
2. Upload your Certificate Signing Request (PEM format)
3. Configure certificate options (duration, extensions)
4. Download signed certificate and chain

### Certificate Renewal

1. Access **Renewal** section
2. Generate manual renewal commands
3. Set up automated renewal with provided scripts
4. Monitor certificate expiration and renewal status

### Certificate Revocation

1. Go to **Revocation** section
2. Choose revocation method (passive/active)
3. Select appropriate reason code
4. Verify revocation status and update CRL

## 🛠️ Development

### Local Development Setup

```bash
# Install dependencies
pip install -r requirements.txt
pip install -r core/requirements.txt
pip install -r front/requirements.txt

# Set up development database
docker-compose up -d db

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

- Core API OpenAPI spec: `docs/core-api.yaml`
- Interactive API docs: http://localhost:5000/docs
- Architecture diagrams: `docs/` directory

## 🔒 Security Considerations

### Best Practices Implemented

- **Input Sanitization**: All user inputs are validated and sanitized
- **Command Injection Prevention**: Secure subprocess execution with parameter validation
- **Audit Logging**: Complete audit trail of all certificate operations
- **Least Privilege**: Containers run with minimal required permissions
- **Secure Defaults**: Conservative certificate durations and security settings

### Recommended Security Measures

- Use HTTPS in production with valid TLS certificates
- Implement authentication/authorization (OAuth2, OIDC)
- Regular security updates and dependency scanning
- Network segmentation and firewall rules
- Regular backup of CA keys and configuration

## 🚀 Production Deployment

### Docker Compose Production

```bash
# Use production compose file
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Enable auto-restart
docker-compose up -d --restart unless-stopped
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
        proxy_pass http://localhost:8000;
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
curl http://localhost:8000/health

# Monitor logs
docker-compose logs -f --tail=100

# Database health
docker-compose exec db pg_isready -U stepca_user -d stepca_db
```

## 🐛 Troubleshooting

### Common Issues

**Database Connection Issues**
```bash
# Check database status
docker-compose exec db pg_isready

# Reset database
docker-compose down -v
docker-compose up -d db
```

**Step-CA CLI Issues**
```bash
# Verify Step-CA installation
step version

# Check CA status
step ca health
```

**Container Issues**
```bash
# Rebuild containers
docker-compose down
docker-compose up --build -d

# Check container logs
docker-compose logs core-api
docker-compose logs frontend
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
