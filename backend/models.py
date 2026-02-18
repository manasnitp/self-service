from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import secrets

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(120))
    role = db.Column(db.String(20), default='user', nullable=False)  # admin, user, intern
    department = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    downloads = db.relationship('Download', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'username': self.username,
            'full_name': self.full_name,
            'role': self.role,
            'department': self.department,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }


class Software(db.Model):
    __tablename__ = 'software'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, index=True)
    version = db.Column(db.String(50), nullable=False)
    category = db.Column(db.String(50), nullable=False, index=True)
    os = db.Column(db.String(20), nullable=False, index=True)  # Windows, Linux, macOS
    description = db.Column(db.Text)
    installer_filename = db.Column(db.String(255), nullable=False)
    file_size = db.Column(db.BigInteger)  # Size in bytes
    checksum = db.Column(db.String(64))  # SHA-256 checksum
    vendor = db.Column(db.String(100))
    license_type = db.Column(db.String(50))  # Free, Commercial, Open Source
    is_verified = db.Column(db.Boolean, default=False, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    download_count = db.Column(db.Integer, default=0)
    release_date = db.Column(db.Date)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    notes = db.Column(db.Text)
    
    downloads = db.relationship('Download', backref='software', lazy='dynamic', cascade='all, delete-orphan')
    uploader = db.relationship('User', backref='uploaded_software', foreign_keys=[uploaded_by])
    
    __table_args__ = (
        db.UniqueConstraint('name', 'version', 'os', name='uix_software_version_os'),
    )
    
    def to_dict(self, include_stats=False):
        data = {
            'id': self.id,
            'name': self.name,
            'version': self.version,
            'category': self.category,
            'os': self.os,
            'description': self.description,
            'installer_filename': self.installer_filename,
            'file_size': self.file_size,
            'file_size_mb': round(self.file_size / (1024 * 1024), 2) if self.file_size else None,
            'checksum': self.checksum,
            'vendor': self.vendor,
            'license_type': self.license_type,
            'is_verified': self.is_verified,
            'is_active': self.is_active,
            'download_count': self.download_count,
            'release_date': self.release_date.isoformat() if self.release_date else None,
            'upload_date': self.upload_date.isoformat() if self.upload_date else None,
            'last_updated': self.last_updated.isoformat() if self.last_updated else None,
            'notes': self.notes
        }
        
        if include_stats:
            data['recent_downloads'] = self.downloads.filter(
                Download.download_date >= datetime.utcnow() - datetime.timedelta(days=30)
            ).count()
        
        return data


class Download(db.Model):
    __tablename__ = 'downloads'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    software_id = db.Column(db.Integer, db.ForeignKey('software.id'), nullable=False)
    download_date = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.String(255))
    status = db.Column(db.String(20), default='completed')  # completed, failed, pending
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'software_id': self.software_id,
            'software_name': self.software.name if self.software else None,
            'software_version': self.software.version if self.software else None,
            'download_date': self.download_date.isoformat() if self.download_date else None,
            'status': self.status
        }


class AuditLog(db.Model):
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    action = db.Column(db.String(50), nullable=False, index=True)  # login, download, upload, delete, etc.
    resource_type = db.Column(db.String(50))  # software, user, etc.
    resource_id = db.Column(db.Integer)
    details = db.Column(db.Text)
    ip_address = db.Column(db.String(45))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    user = db.relationship('User', backref='audit_logs')
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'username': self.user.username if self.user else 'System',
            'action': self.action,
            'resource_type': self.resource_type,
            'resource_id': self.resource_id,
            'details': self.details,
            'ip_address': self.ip_address,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None
        }


class APIKey(db.Model):
    __tablename__ = 'api_keys'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    key = db.Column(db.String(64), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_used = db.Column(db.DateTime)
    expires_at = db.Column(db.DateTime)
    
    user = db.relationship('User', backref='api_keys')
    
    @staticmethod
    def generate_key():
        return secrets.token_urlsafe(48)
    
    def to_dict(self, include_key=False):
        data = {
            'id': self.id,
            'name': self.name,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_used': self.last_used.isoformat() if self.last_used else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None
        }
        if include_key:
            data['key'] = self.key
        return data
