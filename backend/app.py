import os
import hashlib
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from flask_migrate import Migrate
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
import logging
from logging.handlers import RotatingFileHandler

from config import config
from models import db, User, Software, Download, AuditLog, APIKey
from auth import admin_required, log_audit, allowed_file, get_client_ip, validate_password

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(config[os.getenv('FLASK_ENV', 'development')])

# Initialize extensions
db.init_app(app)
migrate = Migrate(app, db)
jwt = JWTManager(app)
CORS(
    app,
    resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
    supports_credentials=True,
    allow_headers=["Content-Type", "Authorization"],
    methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"]
)

# Setup logging
if not os.path.exists('logs'):
    os.makedirs('logs')

file_handler = RotatingFileHandler(
    app.config['LOG_FILE'],
    maxBytes=10240000,
    backupCount=10
)
file_handler.setFormatter(logging.Formatter(
    '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
))
file_handler.setLevel(getattr(logging, app.config['LOG_LEVEL']))
app.logger.addHandler(file_handler)
app.logger.setLevel(getattr(logging, app.config['LOG_LEVEL']))
app.logger.info('Software Portal startup')

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


# ============= Authentication Routes =============

@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['email', 'username', 'password', 'full_name']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Validate password strength
        is_valid, message = validate_password(data['password'])
        if not is_valid:
            return jsonify({'error': message}), 400
        
        # Check if user already exists
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'Email already registered'}), 400
        
        if User.query.filter_by(username=data['username']).first():
            return jsonify({'error': 'Username already taken'}), 400
        
        # Create new user
        user = User(
            email=data['email'],
            username=data['username'],
            full_name=data['full_name'],
            department=data.get('department'),
            role='user'  # Default role
        )
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.commit()
        
        log_audit('user_registered', 'user', user.id, f'New user: {user.username}')
        
        return jsonify({
            'message': 'User registered successfully',
            'user': user.to_dict()
        }), 201
        
    except Exception as e:
        app.logger.error(f'Registration error: {str(e)}')
        db.session.rollback()
        return jsonify({'error': 'Registration failed'}), 500


@app.route('/api/auth/login', methods=['POST'])
def login():
    """Login user and return JWT tokens"""
    try:
        data = request.get_json()
        
        if not data or not data.get('username') or not data.get('password'):
            return jsonify({'error': 'Missing username or password'}), 400
        
        user = User.query.filter_by(username=data['username']).first()
        
        if not user or not user.check_password(data['password']):
            log_audit('login_failed', details=f"Failed login attempt for {data.get('username')}")
            return jsonify({'error': 'Invalid username or password'}), 401
        
        if not user.is_active:
            return jsonify({'error': 'Account is deactivated'}), 403
        
        # Update last login
        user.last_login = datetime.utcnow()
        db.session.commit()
        
        # Create tokens
        access_token = create_access_token(identity=user.id)
        refresh_token = create_refresh_token(identity=user.id)
        
        log_audit('login_success', 'user', user.id, f'User {user.username} logged in')
        
        return jsonify({
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        app.logger.error(f'Login error: {str(e)}')
        return jsonify({'error': 'Login failed'}), 500


@app.route('/api/auth/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Refresh access token"""
    current_user_id = get_jwt_identity()
    access_token = create_access_token(identity=current_user_id)
    return jsonify({'access_token': access_token}), 200


@app.route('/api/auth/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get current user information"""
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    return jsonify(user.to_dict()), 200


# ============= Software Routes =============

@app.route('/api/software', methods=['GET'])
@jwt_required()
def get_software_list():
    """Get list of all available software"""
    try:
        # Get query parameters
        category = request.args.get('category')
        os_type = request.args.get('os')
        search = request.args.get('search')
        verified_only = request.args.get('verified', 'false').lower() == 'true'
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        
        # Build query
        query = Software.query.filter_by(is_active=True)
        
        if category:
            query = query.filter_by(category=category)
        
        if os_type:
            query = query.filter_by(os=os_type)
        
        if verified_only:
            query = query.filter_by(is_verified=True)
        
        if search:
            search_term = f'%{search}%'
            query = query.filter(
                db.or_(
                    Software.name.ilike(search_term),
                    Software.description.ilike(search_term),
                    Software.vendor.ilike(search_term)
                )
            )
        
        # Paginate results
        pagination = query.order_by(Software.name, Software.version.desc()).paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        return jsonify({
            'software': [s.to_dict() for s in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page,
            'per_page': per_page
        }), 200
        
    except Exception as e:
        app.logger.error(f'Error fetching software list: {str(e)}')
        return jsonify({'error': 'Failed to fetch software list'}), 500


@app.route('/api/software/<int:software_id>', methods=['GET'])
@jwt_required()
def get_software_detail(software_id):
    """Get detailed information about specific software"""
    software = Software.query.get(software_id)
    
    if not software:
        return jsonify({'error': 'Software not found'}), 404
    
    return jsonify(software.to_dict(include_stats=True)), 200


@app.route('/api/software/<int:software_id>/download', methods=['POST'])
@jwt_required()
def download_software(software_id):
    """Download software file"""
    try:
        current_user_id = get_jwt_identity()
        software = Software.query.get(software_id)
        
        if not software or not software.is_active:
            return jsonify({'error': 'Software not found or inactive'}), 404
        
        # Check if file exists
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], software.installer_filename)
        if not os.path.exists(file_path):
            app.logger.error(f'File not found: {file_path}')
            return jsonify({'error': 'Software file not found on server'}), 404
        
        # Log download
        download = Download(
            user_id=current_user_id,
            software_id=software_id,
            ip_address=get_client_ip(),
            user_agent=request.headers.get('User-Agent'),
            status='completed'
        )
        db.session.add(download)
        
        # Increment download count
        software.download_count += 1
        db.session.commit()
        
        log_audit('software_download', 'software', software_id, 
                 f'Downloaded: {software.name} v{software.version}')
        
        return send_file(
            file_path,
            as_attachment=True,
            download_name=software.installer_filename
        )
        
    except Exception as e:
        app.logger.error(f'Download error: {str(e)}')
        return jsonify({'error': 'Download failed'}), 500


@app.route('/api/software/upload', methods=['POST'])
@jwt_required()
@admin_required()
def upload_software():
    """Upload new software (Admin only)"""
    try:
        current_user_id = get_jwt_identity()
        
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename, app.config['ALLOWED_EXTENSIONS']):
            return jsonify({'error': 'File type not allowed'}), 400
        
        # Get metadata
        metadata = request.form.to_dict()
        required_fields = ['name', 'version', 'category', 'os', 'description']
        for field in required_fields:
            if field not in metadata:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Secure filename
        filename = secure_filename(file.filename)
        
        # Check if software already exists
        existing = Software.query.filter_by(
            name=metadata['name'],
            version=metadata['version'],
            os=metadata['os']
        ).first()
        
        if existing:
            return jsonify({'error': 'Software version already exists'}), 400
        
        # Save file
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        # Calculate checksum
        sha256_hash = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        checksum = sha256_hash.hexdigest()
        
        # Get file size
        file_size = os.path.getsize(file_path)
        
        # Create software entry
        software = Software(
            name=metadata['name'],
            version=metadata['version'],
            category=metadata['category'],
            os=metadata['os'],
            description=metadata['description'],
            installer_filename=filename,
            file_size=file_size,
            checksum=checksum,
            vendor=metadata.get('vendor'),
            license_type=metadata.get('license_type'),
            is_verified=metadata.get('is_verified', 'false').lower() == 'true',
            uploaded_by=current_user_id,
            notes=metadata.get('notes')
        )
        
        db.session.add(software)
        db.session.commit()
        
        log_audit('software_upload', 'software', software.id,
                 f'Uploaded: {software.name} v{software.version}')
        
        return jsonify({
            'message': 'Software uploaded successfully',
            'software': software.to_dict()
        }), 201
        
    except Exception as e:
        app.logger.error(f'Upload error: {str(e)}')
        if 'file_path' in locals() and os.path.exists(file_path):
            os.remove(file_path)
        db.session.rollback()
        return jsonify({'error': 'Upload failed'}), 500


@app.route('/api/software/<int:software_id>', methods=['PUT'])
@jwt_required()
@admin_required()
def update_software(software_id):
    """Update software metadata (Admin only)"""
    try:
        software = Software.query.get(software_id)
        
        if not software:
            return jsonify({'error': 'Software not found'}), 404
        
        data = request.get_json()
        
        # Update allowed fields
        updatable_fields = ['description', 'vendor', 'license_type', 'is_verified', 
                           'is_active', 'notes', 'category']
        
        for field in updatable_fields:
            if field in data:
                setattr(software, field, data[field])
        
        software.last_updated = datetime.utcnow()
        db.session.commit()
        
        log_audit('software_update', 'software', software_id,
                 f'Updated: {software.name} v{software.version}')
        
        return jsonify({
            'message': 'Software updated successfully',
            'software': software.to_dict()
        }), 200
        
    except Exception as e:
        app.logger.error(f'Update error: {str(e)}')
        db.session.rollback()
        return jsonify({'error': 'Update failed'}), 500


@app.route('/api/software/<int:software_id>', methods=['DELETE'])
@jwt_required()
@admin_required()
def delete_software(software_id):
    """Delete software (Admin only)"""
    try:
        software = Software.query.get(software_id)
        
        if not software:
            return jsonify({'error': 'Software not found'}), 404
        
        # Delete file
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], software.installer_filename)
        if os.path.exists(file_path):
            os.remove(file_path)
        
        # Delete database entry
        db.session.delete(software)
        db.session.commit()
        
        log_audit('software_delete', 'software', software_id,
                 f'Deleted: {software.name} v{software.version}')
        
        return jsonify({'message': 'Software deleted successfully'}), 200
        
    except Exception as e:
        app.logger.error(f'Delete error: {str(e)}')
        db.session.rollback()
        return jsonify({'error': 'Delete failed'}), 500


# ============= Analytics & Admin Routes =============

@app.route('/api/admin/stats', methods=['GET'])
@jwt_required()
@admin_required()
def get_admin_stats():
    """Get administrative statistics"""
    try:
        total_users = User.query.count()
        total_software = Software.query.filter_by(is_active=True).count()
        total_downloads = Download.query.count()
        
        # Recent downloads (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_downloads = Download.query.filter(
            Download.download_date >= thirty_days_ago
        ).count()
        
        # Top downloaded software
        top_software = db.session.query(
            Software.name,
            Software.version,
            Software.download_count
        ).order_by(Software.download_count.desc()).limit(10).all()
        
        # Categories distribution
        categories = db.session.query(
            Software.category,
            db.func.count(Software.id)
        ).group_by(Software.category).all()
        
        return jsonify({
            'total_users': total_users,
            'total_software': total_software,
            'total_downloads': total_downloads,
            'recent_downloads': recent_downloads,
            'top_software': [
                {'name': s[0], 'version': s[1], 'downloads': s[2]}
                for s in top_software
            ],
            'categories': [
                {'category': c[0], 'count': c[1]}
                for c in categories
            ]
        }), 200
        
    except Exception as e:
        app.logger.error(f'Stats error: {str(e)}')
        return jsonify({'error': 'Failed to fetch statistics'}), 500


@app.route('/api/admin/users', methods=['GET'])
@jwt_required()
@admin_required()
def get_users():
    """Get list of all users (Admin only)"""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        
        pagination = User.query.order_by(User.created_at.desc()).paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        return jsonify({
            'users': [u.to_dict() for u in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        app.logger.error(f'Error fetching users: {str(e)}')
        return jsonify({'error': 'Failed to fetch users'}), 500


@app.route('/api/admin/audit-logs', methods=['GET'])
@jwt_required()
@admin_required()
def get_audit_logs():
    """Get audit logs (Admin only)"""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 50))
        action = request.args.get('action')
        
        query = AuditLog.query
        
        if action:
            query = query.filter_by(action=action)
        
        pagination = query.order_by(AuditLog.timestamp.desc()).paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        return jsonify({
            'logs': [log.to_dict() for log in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        app.logger.error(f'Error fetching audit logs: {str(e)}')
        return jsonify({'error': 'Failed to fetch audit logs'}), 500


@app.route('/api/categories', methods=['GET'])
@jwt_required()
def get_categories():
    """Get list of all software categories"""
    try:
        categories = db.session.query(
            Software.category,
            db.func.count(Software.id).label('count')
        ).filter_by(is_active=True).group_by(Software.category).all()
        
        return jsonify({
            'categories': [
                {'name': c[0], 'count': c[1]}
                for c in categories
            ]
        }), 200
        
    except Exception as e:
        app.logger.error(f'Error fetching categories: {str(e)}')
        return jsonify({'error': 'Failed to fetch categories'}), 500


@app.route('/api/my-downloads', methods=['GET'])
@jwt_required()
def get_my_downloads():
    """Get current user's download history"""
    try:
        current_user_id = get_jwt_identity()
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        
        pagination = Download.query.filter_by(user_id=current_user_id).order_by(
            Download.download_date.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'downloads': [d.to_dict() for d in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        app.logger.error(f'Error fetching downloads: {str(e)}')
        return jsonify({'error': 'Failed to fetch download history'}), 500


# ============= Health Check =============

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat()
    }), 200


# ============= Initialize Database =============

@app.cli.command()
def init_db():
    """Initialize the database"""
    db.create_all()
    print('Database initialized!')


@app.cli.command()
def seed_admin():
    """Create initial admin user"""
    admin_email = os.getenv('ADMIN_EMAIL', 'admin@company.com')
    admin_password = os.getenv('ADMIN_PASSWORD', 'Admin@123')
    
    existing_admin = User.query.filter_by(email=admin_email).first()
    if existing_admin:
        print(f'Admin user already exists: {admin_email}')
        return
    
    admin = User(
        email=admin_email,
        username='admin',
        full_name='System Administrator',
        role='admin',
        is_active=True
    )
    admin.set_password(admin_password)
    
    db.session.add(admin)
    db.session.commit()
    
    print(f'Admin user created: {admin_email}')
    print(f'Password: {admin_password}')
    print('PLEASE CHANGE THE PASSWORD IMMEDIATELY!')


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
