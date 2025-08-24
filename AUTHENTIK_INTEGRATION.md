# Authentik Integration with Step-CA WebUI

## Overview

This document explains how Authentik has been integrated with the Step-CA WebUI to provide enterprise-grade authentication and authorization capabilities.

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Core API      │    │   Authentik     │
│   (Port 8001)   │◄──►│   (Port 5000)   │◄──►│   (Port 9001)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   PostgreSQL    │    │   Step-CA       │    │   Redis         │
│   (Port 5432)   │    │   (Port 9000)   │    │   (Cache)       │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Services Added

### 1. Redis
- **Purpose**: Caching and session management for Authentik
- **Port**: Internal only (no external exposure)
- **Volume**: `redis_data` for persistent cache storage

### 2. Authentik Server
- **Purpose**: Main authentication service
- **Ports**: 
  - HTTP: 9001 (external)
  - HTTPS: 9444 (external)
- **Features**: OAuth2/OIDC provider, user management, policy enforcement

### 3. Authentik Worker
- **Purpose**: Background task processing
- **Features**: Certificate management, email notifications, cleanup tasks

## Database Integration

### Shared Database Approach
- **Database**: `stepca_db` (existing)
- **User**: `stepca_user` (existing)
- **Schemas**:
  - `public`: Step-CA WebUI tables
  - `authentik`: Authentik authentication tables

### Benefits
- Single database instance to manage
- Consistent backup strategy
- Shared connection pool
- Easier monitoring and maintenance

## Environment Variables

```bash
# Authentik Configuration
AUTHENTIK_SECRET_KEY=eggkslBmv2jTlbJlexTTCUNox34DEDhnsW3tK/5UI1t2GhsRevRJKbkeXFobUYGPrEQRiU+LrSE65TMz
AUTHENTIK_TOKEN=zcNQFtFdOxjyUFSAZnUn8CXXaRICPXiShq5Ph7JRWxJTOr1j
AUTHENTIK_CLIENT_ID=stepca-webui
AUTHENTIK_CLIENT_SECRET=QI15VbSYqvpVLJqej4o4JAAsh5kKD2P/ZNBFWBkbjvw=
```

## Setup Instructions

### 1. Initial Setup
```bash
# Start Authentik services
docker compose up -d redis authentik-server authentik-worker

# Wait for services to be ready
sleep 30
```

### 2. Configure Authentik
1. Open http://localhost:9001/if/flow/initial-setup/
2. Create admin user (akadmin)
3. Create OAuth2/OIDC provider:
   - **Client ID**: `stepca-webui`
   - **Client Secret**: Use value from `.env`
   - **Redirect URIs**: `http://localhost:8001/auth/callback`
   - **Scopes**: `openid profile email`

### 3. Configure Step-CA WebUI
The frontend and core services are already configured to use Authentik:
- **Frontend**: OAuth2 client configuration
- **Core API**: Authentik token validation

## Authentication Flow

```
1. User visits Step-CA WebUI
2. Redirected to Authentik login
3. User authenticates with Authentik
4. Authentik redirects back with authorization code
5. Step-CA WebUI exchanges code for access token
6. User is authenticated and can access the application
```

## Role-Based Access Control

### Default Roles
- **Admin**: Full access to all features
- **Operator**: Certificate management, viewing logs
- **Viewer**: Read-only access to certificates and logs
- **Auditor**: Access to audit logs only

### Custom Roles
Create custom roles in Authentik for specific use cases:
- **Certificate Manager**: Can sign CSRs and manage certificates
- **Security Officer**: Can revoke certificates and manage policies
- **Developer**: Can request certificates via ACME

## Security Features

### 1. Multi-Factor Authentication
- TOTP (Time-based One-Time Password)
- SMS/Email verification
- Hardware security keys (FIDO2)

### 2. Policy Enforcement
- Password complexity requirements
- Session timeout policies
- IP address restrictions
- Geographic access controls

### 3. Audit Logging
- All authentication events logged
- User action tracking
- Failed login attempts
- Policy violations

## Integration Points

### Frontend Integration
- OAuth2 client for authentication
- JWT token handling
- Role-based UI rendering
- Session management

### Core API Integration
- Token validation middleware
- User context injection
- Permission checking
- Audit log correlation

### Database Integration
- Shared connection pool
- Transaction management
- Schema separation
- Backup coordination

## Monitoring and Maintenance

### Health Checks
```bash
# Check Authentik status
docker compose ps authentik-server

# View Authentik logs
docker compose logs authentik-server

# Check Redis status
docker compose ps redis
```

### Backup Strategy
```bash
# Backup both schemas
pg_dump -h localhost -U stepca_user -d stepca_db > backup_$(date +%Y%m%d).sql

# Restore if needed
psql -h localhost -U stepca_user -d stepca_db < backup_20240824.sql
```

### Updates
```bash
# Update Authentik
docker compose pull authentik-server authentik-worker
docker compose up -d authentik-server authentik-worker
```

## Troubleshooting

### Common Issues

#### 1. Authentik Not Starting
```bash
# Check logs
docker compose logs authentik-server

# Verify database connection
docker compose exec db psql -U stepca_user -d stepca_db -c "SELECT 1;"
```

#### 2. Authentication Failures
- Verify OAuth2 provider configuration
- Check client ID and secret
- Validate redirect URIs
- Review Authentik logs

#### 3. Database Connection Issues
- Ensure PostgreSQL is running
- Verify user permissions
- Check schema existence
- Review connection strings

### Debug Mode
```bash
# Enable debug logging
echo "AUTHENTIK_LOG_LEVEL=DEBUG" >> .env
docker compose restart authentik-server
```

## Production Considerations

### 1. Security
- Change default secrets
- Enable HTTPS only
- Configure firewall rules
- Regular security updates

### 2. Performance
- Redis persistence configuration
- Database connection pooling
- Load balancing setup
- Monitoring and alerting

### 3. High Availability
- Database clustering
- Redis sentinel setup
- Load balancer configuration
- Backup and disaster recovery

## Support and Resources

- **Authentik Documentation**: https://goauthentik.io/docs/
- **OAuth2/OIDC Standards**: https://oauth.net/
- **PostgreSQL Documentation**: https://www.postgresql.org/docs/
- **Docker Compose**: https://docs.docker.com/compose/

## Next Steps

1. **Test Authentication Flow**: Verify login and authorization
2. **Configure Roles**: Set up appropriate user roles
3. **Test Integration**: Ensure all features work with authentication
4. **Monitor Performance**: Watch for any performance impacts
5. **Plan Production**: Prepare for production deployment
