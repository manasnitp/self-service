# Enterprise Software Portal - Production Deployment Guide

## 🚀 Overview

This is a production-ready, enterprise-grade self-service software repository portal that allows your organization to securely distribute verified software packages to employees and interns.

### Key Features

✅ **Secure Authentication & Authorization**
- JWT-based authentication
- Role-based access control (Admin/User)
- Password strength validation

✅ **Software Management**
- Upload and manage software packages
- SHA-256 checksum verification
- Category and OS-based organization
- Version control

✅ **Download Tracking**
- Complete audit logs
- Download statistics and analytics
- User activity tracking

✅ **Admin Dashboard**
- User management
- Software upload/edit/delete
- Analytics and reporting
- Audit log viewing

✅ **Security Features**
- File integrity verification (SHA-256)
- Secure file storage
- Rate limiting ready
- SQL injection protection
- XSS protection
- CORS configuration

## 📋 Prerequisites

- **Docker** (version 20.10 or higher)
- **Docker Compose** (version 2.0 or higher)
- **4GB RAM** minimum (8GB recommended)
- **20GB+ disk space** for software storage

## 🔧 Installation & Setup

### 1. Clone or Extract Project

```bash
cd software-portal
```

### 2. Configure Environment Variables

```bash
# Copy example environment file
cp .env.example .env

# Edit .env file with your settings
nano .env
```

**CRITICAL: Update these values in .env:**

```env
DB_PASSWORD=your-secure-database-password
SECRET_KEY=generate-a-random-32-char-string-here
JWT_SECRET_KEY=generate-another-random-32-char-string
ADMIN_EMAIL=admin@yourcompany.com
ADMIN_PASSWORD=YourSecurePassword@123
VITE_API_URL=http://your-domain.com/api
```

**Generate secure random keys:**
```bash
# Linux/Mac
openssl rand -hex 32

# Or use Python
python3 -c "import secrets; print(secrets.token_hex(32))"
```

### 3. Deploy with Docker Compose

```bash
# Start all services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

### 4. Access the Application

- **Frontend:** http://localhost (or your domain)
- **Backend API:** http://localhost:5000/api
- **Health Check:** http://localhost:5000/api/health

### 5. Login with Admin Account

Use the credentials from your `.env` file:
- **Email:** (ADMIN_EMAIL from .env)
- **Password:** (ADMIN_PASSWORD from .env)

**⚠️ IMPORTANT: Change the admin password immediately after first login!**

## 📦 Uploading Software

### Via Web Interface (Recommended)

1. Login as admin
2. Navigate to "Admin" → "Upload Software"
3. Fill in the metadata form:
   - Software Name
   - Version
   - Category
   - Operating System
   - Description
   - Vendor
   - License Type
4. Select the installer file
5. Mark as "Verified" if scanned and safe
6. Click "Upload"

### Via API (Advanced)

```bash
curl -X POST http://your-domain.com/api/software/upload \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -F "file=@Git-2.53.0-64-bit.exe" \
  -F "name=Git" \
  -F "version=2.53.0" \
  -F "category=Development Tools" \
  -F "os=Windows" \
  -F "description=Distributed version control system" \
  -F "vendor=Git SCM" \
  -F "license_type=GPL v2" \
  -F "is_verified=true"
```

## 🗂️ Directory Structure

```
software-portal/
├── backend/
│   ├── app.py              # Main Flask application
│   ├── models.py           # Database models
│   ├── config.py           # Configuration
│   ├── auth.py             # Authentication utilities
│   ├── requirements.txt    # Python dependencies
│   └── Dockerfile          # Backend container
├── frontend/
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── pages/          # Page components
│   │   ├── services/       # API services
│   │   └── contexts/       # React contexts
│   ├── package.json        # Node dependencies
│   ├── Dockerfile          # Frontend container
│   └── nginx.conf          # Nginx configuration
├── docker-compose.yml      # Docker orchestration
└── .env                    # Environment variables
```

## 🔐 Security Best Practices

### 1. Change Default Credentials
Always change the default admin password after deployment.

### 2. Use HTTPS in Production
```bash
# Update docker-compose.yml to use production profile
docker-compose --profile production up -d
```

Configure SSL certificates in `nginx/ssl/` directory.

### 3. Restrict File Types
Modify `ALLOWED_EXTENSIONS` in `.env` to limit uploadable file types:
```env
ALLOWED_EXTENSIONS=exe,msi,zip
```

### 4. Enable Rate Limiting
```env
RATE_LIMIT_ENABLED=True
RATE_LIMIT_PER_MINUTE=60
```

### 5. Regular Backups

```bash
# Backup database
docker-compose exec db pg_dump -U postgres software_portal > backup.sql

# Backup software files
docker-compose exec backend tar -czf /app/backup.tar.gz /app/storage
docker cp software-portal-backend:/app/backup.tar.gz ./backups/
```

### 6. Update Dependencies Regularly

```bash
# Backend
docker-compose exec backend pip list --outdated

# Frontend
docker-compose exec frontend npm outdated
```

## 📊 Monitoring & Maintenance

### View Application Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f frontend
```

### Database Backup Script

Create a backup script `backup.sh`:

```bash
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
docker-compose exec -T db pg_dump -U postgres software_portal > "backups/db_$DATE.sql"
docker-compose exec -T backend tar -czf - /app/storage > "backups/files_$DATE.tar.gz"
echo "Backup completed: $DATE"
```

### Monitor Disk Usage

```bash
# Check storage volume
docker volume inspect software-portal_software_storage

# Check container sizes
docker-compose exec backend du -sh /app/storage
```

## 🔄 Updates & Migrations

### Update Application

```bash
# Pull latest changes
git pull origin main

# Rebuild and restart
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

### Database Migrations

```bash
# Create migration
docker-compose exec backend flask db migrate -m "Description"

# Apply migration
docker-compose exec backend flask db upgrade
```

## 🐛 Troubleshooting

### Cannot Connect to Database

```bash
# Check database health
docker-compose exec db pg_isready -U postgres

# Restart database
docker-compose restart db
```

### Backend Not Starting

```bash
# Check logs
docker-compose logs backend

# Reset database
docker-compose down -v
docker-compose up -d
```

### Frontend 404 Errors

```bash
# Rebuild frontend
docker-compose build frontend --no-cache
docker-compose up -d frontend
```

### File Upload Fails

Check the following:
1. File size < 5GB (configurable in `.env`)
2. File extension is allowed
3. Disk space available: `df -h`

## 📈 Scaling for Production

### Increase Worker Processes

Edit `backend/Dockerfile`:
```dockerfile
gunicorn --bind 0.0.0.0:5000 --workers 8 --timeout 120 app:app
```

### Add Load Balancer

Update `docker-compose.yml` to run multiple backend instances:
```yaml
backend:
  deploy:
    replicas: 3
```

### Use External Database

Update `.env`:
```env
DATABASE_URL=postgresql://user:pass@external-db-host:5432/software_portal
```

## 🔌 API Documentation

### Authentication Endpoints

- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login
- `POST /api/auth/refresh` - Refresh token
- `GET /api/auth/me` - Get current user

### Software Endpoints

- `GET /api/software` - List software (with filters)
- `GET /api/software/:id` - Get software details
- `POST /api/software/:id/download` - Download software
- `POST /api/software/upload` - Upload software (Admin)
- `PUT /api/software/:id` - Update software (Admin)
- `DELETE /api/software/:id` - Delete software (Admin)

### Admin Endpoints

- `GET /api/admin/stats` - Get statistics
- `GET /api/admin/users` - List users
- `GET /api/admin/audit-logs` - View audit logs

Full API documentation available at: `/docs` (coming soon)

## 🛡️ Compliance & Auditing

All user actions are logged in the `audit_logs` table:
- User authentication
- Software downloads
- Software uploads/modifications
- Administrative actions

Access audit logs via Admin Dashboard or API:
```bash
curl -H "Authorization: Bearer TOKEN" \
  http://your-domain.com/api/admin/audit-logs
```

## 📞 Support

For issues or questions:
1. Check logs: `docker-compose logs`
2. Review this documentation
3. Contact your system administrator

## 📝 License

Proprietary - Internal Use Only
© 2024 Your Company Name

---

## Quick Start Checklist

- [ ] Install Docker and Docker Compose
- [ ] Copy `.env.example` to `.env`
- [ ] Update all environment variables
- [ ] Generate secure SECRET_KEY and JWT_SECRET_KEY
- [ ] Set admin email and password
- [ ] Run `docker-compose up -d`
- [ ] Access application at http://localhost
- [ ] Login with admin credentials
- [ ] Change admin password
- [ ] Upload first software package
- [ ] Create user accounts
- [ ] Configure backups
- [ ] Set up monitoring
- [ ] Enable HTTPS for production

**Your enterprise software portal is now ready! 🎉**
