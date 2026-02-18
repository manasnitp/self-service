# Software Portal - System Architecture

## 📐 Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         Load Balancer / Nginx                    │
│                        (SSL Termination)                        │
└──────────────────┬────────────────────────┬─────────────────────┘
                   │                        │
         ┌─────────▼────────┐    ┌─────────▼────────┐
         │   Frontend (1)   │    │   Frontend (2)   │
         │   React + Nginx  │    │   React + Nginx  │
         │   Port: 80       │    │   Port: 80       │
         └─────────┬────────┘    └─────────┬────────┘
                   │                        │
                   └────────────┬───────────┘
                                │
                   ┌────────────▼───────────┐
                   │   Backend API          │
                   │   Flask + Gunicorn     │
                   │   Port: 5000           │
                   │                        │
                   │   - Authentication     │
                   │   - File Management    │
                   │   - Business Logic     │
                   └────────────┬───────────┘
                                │
                   ┌────────────▼───────────┐
                   │   PostgreSQL Database  │
                   │   Port: 5432           │
                   │                        │
                   │   - User Data          │
                   │   - Software Metadata  │
                   │   - Audit Logs         │
                   └────────────┬───────────┘
                                │
                   ┌────────────▼───────────┐
                   │   File Storage Volume  │
                   │   /app/storage         │
                   │                        │
                   │   - Software Files     │
                   │   - Installers         │
                   └────────────────────────┘
```

## 🏗️ Technology Stack

### Frontend
- **Framework**: React 18
- **Build Tool**: Vite
- **Routing**: React Router v6
- **HTTP Client**: Axios
- **Styling**: Tailwind CSS
- **Icons**: Heroicons
- **Notifications**: React Hot Toast
- **Server**: Nginx (Production)

### Backend
- **Framework**: Flask 3.0
- **WSGI Server**: Gunicorn
- **Database ORM**: SQLAlchemy
- **Authentication**: JWT (Flask-JWT-Extended)
- **Migrations**: Flask-Migrate (Alembic)
- **Password Hashing**: Bcrypt
- **CORS**: Flask-CORS

### Database
- **Primary**: PostgreSQL 15
- **Development**: SQLite (optional)

### Infrastructure
- **Containerization**: Docker & Docker Compose
- **Reverse Proxy**: Nginx
- **File Storage**: Docker Volumes

## 📊 Database Schema

### Tables

#### users
- id (PK, Integer)
- email (String, Unique, Indexed)
- username (String, Unique, Indexed)
- password_hash (String)
- full_name (String)
- role (String) - admin, user, intern
- department (String)
- is_active (Boolean)
- created_at (DateTime)
- last_login (DateTime)

#### software
- id (PK, Integer)
- name (String, Indexed)
- version (String)
- category (String, Indexed)
- os (String, Indexed) - Windows, Linux, macOS
- description (Text)
- installer_filename (String)
- file_size (BigInteger)
- checksum (String) - SHA-256
- vendor (String)
- license_type (String)
- is_verified (Boolean)
- is_active (Boolean)
- download_count (Integer)
- release_date (Date)
- upload_date (DateTime)
- uploaded_by (FK → users.id)
- last_updated (DateTime)
- notes (Text)

#### downloads
- id (PK, Integer)
- user_id (FK → users.id, Indexed)
- software_id (FK → software.id, Indexed)
- download_date (DateTime, Indexed)
- ip_address (String)
- user_agent (String)
- status (String) - completed, failed, pending

#### audit_logs
- id (PK, Integer)
- user_id (FK → users.id)
- action (String, Indexed)
- resource_type (String)
- resource_id (Integer)
- details (Text)
- ip_address (String)
- timestamp (DateTime, Indexed)

#### api_keys
- id (PK, Integer)
- user_id (FK → users.id)
- key (String, Unique, Indexed)
- name (String)
- is_active (Boolean)
- created_at (DateTime)
- last_used (DateTime)
- expires_at (DateTime)

## 🔐 Security Architecture

### Authentication Flow
1. User submits credentials
2. Backend validates against database
3. JWT access token (1 hour) + refresh token (30 days) generated
4. Tokens stored in localStorage
5. Access token sent with each API request
6. Auto-refresh on token expiration

### Authorization Levels
- **User**: Download software, view catalog, manage profile
- **Admin**: All user permissions + upload, edit, delete software + view analytics + manage users

### File Security
- SHA-256 checksum verification
- Allowed file type validation
- Secure file storage outside web root
- Admin-only upload permissions
- Verification flag for scanned files

### API Security
- JWT token validation
- Role-based access control (RBAC)
- CORS configuration
- SQL injection protection (SQLAlchemy ORM)
- XSS protection (React escaping)
- Rate limiting ready
- HTTPS ready

## 🌐 API Endpoints

### Authentication
```
POST   /api/auth/register      - Register new user
POST   /api/auth/login         - Login and get tokens
POST   /api/auth/refresh       - Refresh access token
GET    /api/auth/me            - Get current user info
```

### Software Management
```
GET    /api/software           - List all software (with filters)
GET    /api/software/:id       - Get software details
POST   /api/software/:id/download  - Download software file
POST   /api/software/upload    - Upload new software (Admin)
PUT    /api/software/:id       - Update software (Admin)
DELETE /api/software/:id       - Delete software (Admin)
```

### Categories
```
GET    /api/categories         - Get all categories
```

### User
```
GET    /api/my-downloads       - Get user's download history
```

### Admin
```
GET    /api/admin/stats        - Get dashboard statistics
GET    /api/admin/users        - List all users
GET    /api/admin/audit-logs   - View audit logs
```

### Health
```
GET    /api/health             - Health check endpoint
```

## 📁 Directory Structure

```
software-portal/
├── backend/
│   ├── app.py                 # Main Flask application
│   ├── models.py              # Database models
│   ├── config.py              # Configuration management
│   ├── auth.py                # Authentication utilities
│   ├── migrate.py             # Migration helper
│   ├── requirements.txt       # Python dependencies
│   ├── Dockerfile             # Backend container definition
│   └── .env.example           # Environment variables template
├── frontend/
│   ├── src/
│   │   ├── components/        # Reusable React components
│   │   │   ├── Layout.jsx
│   │   │   ├── ProtectedRoute.jsx
│   │   │   ├── AdminRoute.jsx
│   │   │   └── index.jsx
│   │   ├── pages/             # Page components
│   │   │   ├── Login.jsx
│   │   │   ├── Register.jsx
│   │   │   ├── Dashboard.jsx
│   │   │   ├── SoftwareList.jsx
│   │   │   ├── SoftwareDetail.jsx
│   │   │   ├── MyDownloads.jsx
│   │   │   ├── AdminDashboard.jsx
│   │   │   ├── UploadSoftware.jsx
│   │   │   └── index.jsx
│   │   ├── contexts/          # React contexts
│   │   │   └── AuthContext.jsx
│   │   ├── services/          # API services
│   │   │   └── api.js
│   │   ├── App.jsx            # Main App component
│   │   ├── main.jsx           # Entry point
│   │   └── index.css          # Global styles
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   ├── nginx.conf             # Nginx configuration
│   └── Dockerfile             # Frontend container definition
├── docker-compose.yml         # Docker orchestration
├── .env.example               # Environment template
├── .gitignore                 # Git ignore rules
├── start.sh                   # Quick start script
├── README.md                  # User documentation
└── ARCHITECTURE.md            # This file
```

## 🔄 Data Flow

### Download Flow
1. User clicks "Download" button
2. Frontend sends authenticated POST request
3. Backend validates user and software availability
4. Backend logs download in database
5. Backend streams file to user
6. Frontend triggers browser download
7. Download count incremented
8. Audit log created

### Upload Flow (Admin)
1. Admin fills upload form and selects file
2. Frontend sends multipart/form-data POST request
3. Backend validates file type and size
4. Backend saves file to storage volume
5. Backend calculates SHA-256 checksum
6. Backend creates database entry
7. Backend returns success response
8. Audit log created

## 🚀 Deployment Options

### Development
```bash
docker-compose up -d
```

### Production
```bash
# With SSL and multiple replicas
docker-compose --profile production up -d
```

### Cloud Platforms
- **AWS**: ECS/Fargate + RDS + S3
- **Azure**: Container Instances + Azure Database + Blob Storage
- **GCP**: Cloud Run + Cloud SQL + Cloud Storage
- **DigitalOcean**: App Platform + Managed Database

## 📈 Scalability Considerations

### Horizontal Scaling
- Frontend: Multiple Nginx containers behind load balancer
- Backend: Multiple Flask instances with Gunicorn
- Database: PostgreSQL replication (read replicas)

### Vertical Scaling
- Increase container resources (CPU, RAM)
- Optimize database queries
- Add database indexes

### Storage Scaling
- External object storage (S3, Azure Blob, GCS)
- CDN for static assets
- Separate file server

## 🔍 Monitoring & Logging

### Application Logs
- Backend: `/app/logs/app.log`
- Access logs: Gunicorn
- Error logs: Gunicorn + Flask

### Metrics to Monitor
- API response times
- Download speeds
- Database query performance
- Storage usage
- Active users
- Error rates

### Recommended Tools
- **Logging**: ELK Stack, Loki
- **Metrics**: Prometheus + Grafana
- **APM**: Sentry, New Relic
- **Uptime**: UptimeRobot, Pingdom

## 🔧 Maintenance

### Regular Tasks
- Database backups (daily)
- Storage backups (daily)
- Log rotation
- Dependency updates
- Security patches
- Certificate renewal (if using SSL)

### Backup Strategy
```bash
# Database backup
docker-compose exec db pg_dump -U postgres software_portal > backup.sql

# File storage backup
docker-compose exec backend tar -czf backup.tar.gz /app/storage
```

## 🛡️ Security Best Practices

1. **Change default credentials immediately**
2. **Use strong, unique passwords**
3. **Enable HTTPS in production**
4. **Regular security updates**
5. **Implement rate limiting**
6. **Regular security audits**
7. **Virus scanning integration**
8. **Regular backups**
9. **Access logging**
10. **Principle of least privilege**

## 📞 Support & Maintenance

### Health Checks
- `/api/health` - API health status
- Database connectivity check
- Storage accessibility check

### Common Issues
See README.md for troubleshooting guide

## 📝 Version History

- **v1.0.0** - Initial production release
  - Complete authentication system
  - Software upload/download
  - Admin dashboard
  - Audit logging
  - Docker deployment

---

For deployment instructions, see README.md
For API details, see inline code documentation
