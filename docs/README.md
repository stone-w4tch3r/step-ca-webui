# Step-CA WebUI Documentation

This directory contains comprehensive documentation for the Step-CA WebUI application, including architecture diagrams, class structures, and API specifications.

## 📋 **Documentation Overview**

### **🏗️ Architecture Diagrams**

#### **1. architecture-overview.puml**
**Purpose**: High-level system architecture and component relationships

**What it shows**:
- Complete Docker container architecture
- Network relationships between services
- Port configurations and service endpoints
- Data flow between components

**Key Components**:
- **Frontend Container (Port 8001)**: Web UI with API proxy layer
- **Core API Container (Port 5000)**: Backend API with database persistence
- **Database Container (Port 5432)**: PostgreSQL with complete schema
- **Step-CA Container (Port 9000)**: Certificate Authority with ACME integration

**Use Cases**:
- System deployment planning
- Network architecture understanding
- Component interaction analysis
- Infrastructure documentation

---

#### **2. class-diagram.puml**
**Purpose**: Detailed class structure and relationships

**What it shows**:
- Complete class hierarchy and interfaces
- Database models and relationships
- API models and DTOs
- Method signatures and dependencies

**Key Components**:
- **Shared Components**: CLI wrapper, logging, database operations
- **Database Models**: Certificates, EAB credentials, renewal history
- **API Models**: Request/response DTOs for all endpoints
- **Core Classes**: Certificate manager, API server, frontend components

**Use Cases**:
- Code structure understanding
- Database schema design
- API development reference
- System maintenance and updates

---

#### **3. core-api.yaml**
**Purpose**: Complete OpenAPI 3.1 specification

**What it shows**:
- All API endpoints with full documentation
- Request/response schemas
- Parameter definitions and validation
- Error handling specifications

**Key Endpoints**:
- **Certificate Management**: CRUD operations, downloads, renewal
- **ACME Integration**: EAB credentials, client configurations
- **System Operations**: Health checks, diagnostics, logging
- **Database Operations**: Full persistence layer

**Use Cases**:
- API development and testing
- Client integration reference
- API documentation generation
- Contract-first development

---

## 🔧 **How to Use These Diagrams**

### **Viewing PlantUML Files**

#### **Option 1: Online PlantUML Editor**
1. Go to [PlantUML Online Server](http://www.plantuml.com/plantuml/uml/)
2. Copy and paste the `.puml` file content
3. View the rendered diagram

#### **Option 2: VS Code Extension**
1. Install "PlantUML" extension
2. Open any `.puml` file
3. Use `Ctrl+Shift+P` → "PlantUML: Preview Current Diagram"

#### **Option 3: Local PlantUML Installation**
```bash
# Install PlantUML
sudo apt-get install plantuml

# Generate PNG from PUML
plantuml -tpng architecture-overview.puml
plantuml -tpng class-diagram.puml
```

### **Updating Diagrams**

#### **Architecture Changes**
- Update `architecture-overview.puml` when adding new containers/services
- Modify port numbers, network relationships, or component descriptions

#### **Code Structure Changes**
- Update `class-diagram.puml` when adding new classes/methods
- Modify database models, API endpoints, or class relationships

#### **API Changes**
- Update `core-api.yaml` when adding new endpoints
- Modify request/response schemas or validation rules

---

## 📊 **System Architecture Summary**

### **Current Implementation Status: 100% Complete**

| Component | Status | Description |
|-----------|--------|-------------|
| **🏁 Get Started** | ✅ Complete | CA status, root certificate, bootstrap commands |
| **🔐 ACME Integration** | ✅ Complete | EAB credentials with database persistence |
| **📝 CSR Signing** | ✅ Complete | Full CSR processing with database storage |
| **🔄 Certificate Renewal** | ✅ Complete | Renewal system with history tracking |
| **❌ Certificate Revocation** | ✅ Complete | Revocation with database updates |
| **📊 Certificate Dashboard** | ✅ Complete | Real-time certificate management |
| **🔧 Diagnostics** | ✅ Complete | Comprehensive system monitoring |
| **📋 Audit Logs** | ✅ Complete | Full operation history with filtering |

### **Database Schema**
- **certificates**: Complete certificate storage and metadata
- **eab_credentials**: ACME EAB credentials with usage tracking
- **certificate_renewals**: Renewal history and analytics
- **log_entries**: Comprehensive audit trail

### **API Coverage**
- **15+ Endpoints**: Complete REST API for all operations
- **Full CRUD**: Create, read, update, delete for all entities
- **Download Support**: Certificate and private key downloads
- **Real-time Data**: Live updates and monitoring

---

## 🚀 **Development Workflow**

### **1. Making Changes**
1. Update the appropriate `.puml` file
2. Regenerate the diagram
3. Update this `README.md` if needed
4. Commit changes with descriptive messages

### **2. Adding New Features**
1. Update class diagram with new classes
2. Add API endpoints to OpenAPI spec
3. Update architecture overview if needed
4. Document new functionality here

### **3. Database Changes**
1. Update class diagram with new models
2. Modify architecture overview if needed
3. Update API specifications
4. Document schema changes

---

## 📝 **Maintenance Notes**

### **Last Updated**: August 24, 2025
### **Version**: 1.0.0 (Production Ready)
### **Status**: All documentation is current and accurate

### **Recent Changes**
- ✅ Added complete database schema documentation
- ✅ Updated API specification with all endpoints
- ✅ Enhanced class diagram with full implementation
- ✅ Updated architecture overview with current ports

### **Next Steps**
- Monitor for any API changes
- Update diagrams when new features are added
- Keep OpenAPI specification current
- Maintain architecture documentation accuracy

---

## 🔗 **Related Documentation**

- **Main README.md**: Installation and usage guide
- **API Documentation**: Interactive docs at `/docs` endpoint
- **Docker Compose**: Container configuration and deployment
- **Database Schema**: SQL scripts and migration files

---

## 📞 **Support and Questions**

For questions about these diagrams or documentation:
1. Check the main README.md for general information
2. Review the code comments for implementation details
3. Use the API documentation for endpoint information
4. Check the database schema for data structure details

---

*This documentation is maintained as part of the Step-CA WebUI project and reflects the current implementation status.*
