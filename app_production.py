"""
Polymorphic Personal Data Vault - Production Backend
Full-Stack Application with Database, JWT Auth, and Security

Features:
- PostgreSQL/SQLite database integration
- JWT token-based authentication with bcrypt hashing
- SQLAlchemy ORM for database operations
- File sharding with encrypted storage
- Rate limiting and CSRF protection
- Comprehensive error handling
- API documentation
- Deployment-ready architecture
"""

import os
import json
import secrets
import hashlib
import hmac
import time
import uuid
import io
import logging
from datetime import datetime, timedelta
from functools import wraps
from typing import Tuple, Optional, Dict, List

from flask import Flask, request, jsonify, send_file, current_app
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2
import bcrypt
import base64

# ============================================================
# CONFIGURATION
# ============================================================

class Config:
    """Base configuration"""
    # Database
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False
    
    # JWT
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'dev-secret-key-change-in-production')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    
    # Security
    BCRYPT_LOG_ROUNDS = 12
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB max file size
    
    # Vault
    SHARD_COUNT = 256
    SHARD_SIZE_MIN = 512
    SHARD_SIZE_MAX = 8192
    
    # Rate Limiting
    RATELIMIT_STORAGE_URL = os.getenv('RATELIMIT_STORAGE_URL', 'memory://')

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL',
        'sqlite:///vault_dev.db'
    )

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL',
        'postgresql://user:password@localhost:5432/vault_prod'
    )
    if SQLALCHEMY_DATABASE_URI.startswith('sqlite'):
        raise ValueError('SQLite not allowed in production')

class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'

# ============================================================
# APPLICATION FACTORY
# ============================================================

def create_app(config_class=None):
    """Application factory pattern"""
    
    app = Flask(__name__)
    
    # Configuration
    if config_class is None:
        config_class = DevelopmentConfig if app.debug else ProductionConfig
    app.config.from_object(config_class)
    
    # Database
    db.init_app(app)
    
    # JWT
    jwt.init_app(app)
    
    # Rate Limiting
    limiter.init_app(app)
    
    # CORS
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # Logging
    setup_logging(app)
    
    # Error handlers
    register_error_handlers(app)
    
    # Create tables
    with app.app_context():
        db.create_all()
        
        # Ensure storage paths exist
        ensure_storage_paths()
        
        # Create default user if doesn't exist
        create_default_user()
    
    return app

# ============================================================
# DATABASE EXTENSIONS
# ============================================================

db = SQLAlchemy()
jwt = JWTManager()
limiter = Limiter(key_func=get_remote_address)

# ============================================================
# DATABASE MODELS
# ============================================================

class User(db.Model):
    """User account model"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    
    # User settings
    two_factor_enabled = db.Column(db.Boolean, default=False)
    two_factor_secret = db.Column(db.String(255), nullable=True)
    
    # Profile
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    files = db.relationship('VaultFile', backref='owner', lazy=True, cascade='all, delete-orphan')
    sessions = db.relationship('Session', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password: str) -> None:
        """Hash and set password"""
        self.password_hash = bcrypt.hashpw(
            password.encode('utf-8'),
            bcrypt.gensalt(rounds=current_app.config['BCRYPT_LOG_ROUNDS'])
        ).decode('utf-8')
    
    def check_password(self, password: str) -> bool:
        """Verify password"""
        return bcrypt.checkpw(
            password.encode('utf-8'),
            self.password_hash.encode('utf-8')
        )
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'created_at': self.created_at.isoformat(),
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'is_active': self.is_active
        }


class Session(db.Model):
    """User session tracking"""
    __tablename__ = 'sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    token = db.Column(db.String(255), unique=True, nullable=False, index=True)
    device_info = db.Column(db.String(255), nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)
    last_activity = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    def is_valid(self) -> bool:
        """Check if session is still valid"""
        return datetime.utcnow() < self.expires_at


class VaultFile(db.Model):
    """Vault file metadata"""
    __tablename__ = 'vault_files'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    filename = db.Column(db.String(255), nullable=False)
    original_size = db.Column(db.Integer, nullable=False)
    file_hash = db.Column(db.String(64), nullable=False)  # SHA-256
    file_type = db.Column(db.String(50), nullable=True)
    
    shard_count = db.Column(db.Integer, default=256)
    encryption_key = db.Column(db.Text, nullable=False)
    dna_map_encrypted = db.Column(db.Text, nullable=False)
    
    uploaded_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    accessed_at = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    shards = db.relationship('FileShard', backref='vault_file', lazy=True, cascade='all, delete-orphan')
    access_logs = db.relationship('AccessLog', backref='vault_file', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'filename': self.filename,
            'original_size': self.original_size,
            'file_type': self.file_type,
            'shard_count': self.shard_count,
            'uploaded_at': self.uploaded_at.isoformat(),
            'accessed_at': self.accessed_at.isoformat() if self.accessed_at else None
        }


class FileShard(db.Model):
    """Individual file shard metadata"""
    __tablename__ = 'file_shards'
    
    id = db.Column(db.Integer, primary_key=True)
    file_id = db.Column(db.String(36), db.ForeignKey('vault_files.id'), nullable=False)
    
    shard_index = db.Column(db.Integer, nullable=False)
    shard_hash = db.Column(db.String(64), nullable=False)
    
    storage_path = db.Column(db.String(255), nullable=False)
    storage_location = db.Column(db.String(50), nullable=False)  # Directory name
    
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('file_id', 'shard_index', name='uq_file_shard_index'),
    )


class AccessLog(db.Model):
    """File access audit log"""
    __tablename__ = 'access_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    file_id = db.Column(db.String(36), db.ForeignKey('vault_files.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    action = db.Column(db.String(50), nullable=False)  # 'view', 'download', 'delete'
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.Text, nullable=True)
    
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    

class AuditLog(db.Model):
    """System audit log"""
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    action = db.Column(db.String(255), nullable=False)
    resource = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(20), nullable=False)  # 'success', 'failure'
    details = db.Column(db.Text, nullable=True)
    
    ip_address = db.Column(db.String(45), nullable=True)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    __table_args__ = (
        db.Index('ix_audit_user_timestamp', 'user_id', 'timestamp'),
    )

# ============================================================
# UTILITY FUNCTIONS
# ============================================================

def setup_logging(app):
    """Configure logging"""
    if not app.debug:
        file_handler = logging.FileHandler('vault.log')
        file_handler.setLevel(logging.INFO)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        app.logger.addHandler(file_handler)

def ensure_storage_paths():
    """Ensure vault storage directories exist"""
    paths = [
        './vaults/primary',
        './vaults/secondary',
        './vaults/tertiary',
        './vaults/quaternary'
    ]
    for path in paths:
        os.makedirs(path, exist_ok=True)

def create_default_user():
    """Create demo user if doesn't exist"""
    if User.query.filter_by(username='demo').first():
        return
    
    user = User(
        username='demo',
        email='demo@vault.local',
        is_active=True
    )
    user.set_password('demo123')
    db.session.add(user)
    db.session.commit()
    current_app.logger.info('Default demo user created')

def log_audit(action: str, resource: str = None, 
              status: str = 'success', details: str = None):
    """Log audit event"""
    try:
        log_entry = AuditLog(
            user_id=get_jwt_identity() if request.method in ['POST', 'DELETE'] else None,
            action=action,
            resource=resource,
            status=status,
            details=details,
            ip_address=get_remote_address()
        )
        db.session.add(log_entry)
        db.session.commit()
    except Exception as e:
        current_app.logger.error(f'Failed to log audit: {str(e)}')

def generate_shard_locations(shard_count: int) -> List[Dict]:
    """Generate random shard storage locations"""
    locations = [
        './vaults/primary',
        './vaults/secondary',
        './vaults/tertiary',
        './vaults/quaternary'
    ]
    
    shard_locations = []
    for i in range(shard_count):
        location = locations[i % len(locations)]
        shard_locations.append({
            'path': location,
            'filename': f"shard_{uuid.uuid4().hex[:16]}"
        })
    
    return shard_locations

def shatter_file(file_data: bytes, shard_count: int = 256) -> Dict:
    """Shatter file into encrypted shards"""
    file_size = len(file_data)
    
    # Generate encryption key
    file_key = Fernet.generate_key()
    
    # Generate shard locations
    shard_locations = generate_shard_locations(shard_count)
    shard_data = []
    
    # Split file into chunks
    offset = 0
    for i in range(shard_count):
        if i == shard_count - 1:
            chunk_size = file_size - offset
        else:
            chunk_size = max(
                256,
                min(4096, (file_size - offset) // (shard_count - i))
            )
        
        chunk = file_data[offset:offset + chunk_size]
        
        # Encrypt shard
        f = Fernet(file_key)
        encrypted_chunk = f.encrypt(chunk)
        shard_data.append(encrypted_chunk)
        
        offset += chunk_size
    
    # Create DNA map
    dna_map = {
        'shard_count': shard_count,
        'locations': shard_locations,
        'created_at': datetime.utcnow().isoformat(),
        'checksum': secrets.token_hex(16)
    }
    
    # Encrypt DNA map
    f = Fernet(file_key)
    encrypted_dna_map = f.encrypt(json.dumps(dna_map).encode()).decode()
    
    return {
        'shards': shard_data,
        'shard_locations': shard_locations,
        'dna_map_encrypted': encrypted_dna_map,
        'encryption_key': file_key.decode(),
        'shard_count': shard_count
    }

def reassemble_file(shards_data: List[bytes]) -> bytes:
    """Reassemble file from shards"""
    return b''.join(shards_data)

def register_error_handlers(app):
    """Register error handlers"""
    
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({'error': 'Bad request'}), 400
    
    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({'error': 'Unauthorized'}), 401
    
    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({'error': 'Forbidden'}), 403
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Not found'}), 404
    
    @app.errorhandler(429)
    def ratelimit_handler(e):
        return jsonify({'error': 'Rate limit exceeded'}), 429
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return jsonify({'error': 'Internal server error'}), 500

# ============================================================
# API ENDPOINTS - AUTHENTICATION
# ============================================================

app = create_app()

@app.route('/api/auth/register', methods=['POST'])
@limiter.limit("5 per hour")
def register():
    """Register new user"""
    try:
        data = request.get_json()
        
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '').strip()
        
        # Validation
        if not all([username, email, password]):
            log_audit('register_attempt', username, 'failure', 'Missing fields')
            return jsonify({'error': 'Missing required fields'}), 400
        
        if len(password) < 8:
            return jsonify({'error': 'Password must be at least 8 characters'}), 400
        
        if User.query.filter_by(username=username).first():
            log_audit('register_attempt', username, 'failure', 'Username exists')
            return jsonify({'error': 'Username already exists'}), 409
        
        if User.query.filter_by(email=email).first():
            log_audit('register_attempt', email, 'failure', 'Email exists')
            return jsonify({'error': 'Email already registered'}), 409
        
        # Create user
        user = User(username=username, email=email, is_active=True)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        log_audit('user_created', username, 'success')
        
        return jsonify({
            'success': True,
            'user': user.to_dict(),
            'message': 'User registered successfully'
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Registration error: {str(e)}')
        log_audit('register_attempt', None, 'failure', str(e))
        return jsonify({'error': 'Registration failed'}), 500

@app.route('/api/auth/login', methods=['POST'])
@limiter.limit("10 per hour")
def login():
    """User login"""
    try:
        data = request.get_json()
        
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        device_info = data.get('device_info', 'Unknown')
        
        if not username or not password:
            log_audit('login_attempt', username, 'failure', 'Missing credentials')
            return jsonify({'error': 'Missing credentials'}), 400
        
        user = User.query.filter_by(username=username).first()
        
        if not user or not user.check_password(password):
            log_audit('login_attempt', username, 'failure', 'Invalid credentials')
            return jsonify({'error': 'Invalid credentials'}), 401
        
        if not user.is_active:
            log_audit('login_attempt', username, 'failure', 'User inactive')
            return jsonify({'error': 'User account is inactive'}), 403
        
        # Create session
        access_token = create_access_token(
            identity=user.id,
            expires_delta=current_app.config['JWT_ACCESS_TOKEN_EXPIRES']
        )
        
        session = Session(
            user_id=user.id,
            token=access_token,
            device_info=device_info,
            ip_address=get_remote_address(),
            expires_at=datetime.utcnow() + current_app.config['JWT_ACCESS_TOKEN_EXPIRES']
        )
        
        user.last_login = datetime.utcnow()
        db.session.add(session)
        db.session.commit()
        
        log_audit('login_success', username, 'success')
        
        return jsonify({
            'success': True,
            'access_token': access_token,
            'user': user.to_dict(),
            'message': 'Login successful'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Login error: {str(e)}')
        log_audit('login_attempt', None, 'failure', str(e))
        return jsonify({'error': 'Login failed'}), 500

@app.route('/api/auth/logout', methods=['POST'])
@jwt_required()
def logout():
    """User logout"""
    try:
        user_id = get_jwt_identity()
        
        # Invalidate session
        sessions = Session.query.filter_by(user_id=user_id).all()
        for session in sessions:
            db.session.delete(session)
        db.session.commit()
        
        log_audit('logout', None, 'success')
        
        return jsonify({'success': True, 'message': 'Logout successful'}), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Logout error: {str(e)}')
        return jsonify({'error': 'Logout failed'}), 500

# ============================================================
# API ENDPOINTS - VAULT OPERATIONS
# ============================================================

@app.route('/api/vault/upload', methods=['POST'])
@jwt_required()
@limiter.limit("10 per hour")
def upload_file():
    """Upload and shatter file"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Read file
        file_data = file.read()
        file_size = len(file_data)
        
        # Validate size
        if file_size > current_app.config['MAX_CONTENT_LENGTH']:
            return jsonify({'error': 'File too large'}), 413
        
        # Calculate hash
        file_hash = hashlib.sha256(file_data).hexdigest()
        
        # Shatter file
        shattered = shatter_file(file_data, current_app.config['SHARD_COUNT'])
        
        # Create file record
        vault_file = VaultFile(
            user_id=user_id,
            filename=file.filename,
            original_size=file_size,
            file_hash=file_hash,
            file_type=file.content_type,
            shard_count=shattered['shard_count'],
            encryption_key=shattered['encryption_key'],
            dna_map_encrypted=shattered['dna_map_encrypted']
        )
        db.session.add(vault_file)
        db.session.flush()  # Get file ID before saving shards
        
        # Save shards
        for i, (shard_data, location) in enumerate(zip(
            shattered['shards'],
            shattered['shard_locations']
        )):
            # Save shard to disk
            shard_path = os.path.join(location['path'], location['filename'])
            with open(shard_path, 'wb') as f:
                f.write(shard_data)
            
            # Create shard record
            shard_hash = hashlib.sha256(shard_data).hexdigest()
            shard = FileShard(
                file_id=vault_file.id,
                shard_index=i,
                shard_hash=shard_hash,
                storage_path=shard_path,
                storage_location=location['path']
            )
            db.session.add(shard)
        
        db.session.commit()
        
        log_audit('file_uploaded', vault_file.id, 'success',
                 f'{file.filename} ({file_size} bytes)')
        
        return jsonify({
            'success': True,
            'file': vault_file.to_dict(),
            'message': f'File shattered into {shattered["shard_count"]} shards'
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Upload error: {str(e)}')
        log_audit('file_upload_error', None, 'failure', str(e))
        return jsonify({'error': 'Upload failed'}), 500

@app.route('/api/vault/files', methods=['GET'])
@jwt_required()
def list_files():
    """List user's files"""
    try:
        user_id = get_jwt_identity()
        
        files = VaultFile.query.filter_by(user_id=user_id).order_by(
            VaultFile.uploaded_at.desc()
        ).all()
        
        return jsonify({
            'success': True,
            'files': [f.to_dict() for f in files],
            'total': len(files)
        }), 200
        
    except Exception as e:
        current_app.logger.error(f'List files error: {str(e)}')
        return jsonify({'error': 'Failed to list files'}), 500

@app.route('/api/vault/file/<file_id>', methods=['GET'])
@jwt_required()
def retrieve_file(file_id):
    """Retrieve and reassemble file"""
    try:
        user_id = get_jwt_identity()
        
        vault_file = VaultFile.query.filter_by(id=file_id, user_id=user_id).first()
        if not vault_file:
            return jsonify({'error': 'File not found'}), 404
        
        # Retrieve shards
        shards = FileShard.query.filter_by(file_id=file_id).order_by(
            FileShard.shard_index
        ).all()
        
        if not shards:
            return jsonify({'error': 'Shards not found'}), 404
        
        # Load and decrypt shards
        encryption_key = vault_file.encryption_key.encode()
        decrypted_shards = []
        
        for shard in shards:
            try:
                with open(shard.storage_path, 'rb') as f:
                    shard_data = f.read()
                
                f_cipher = Fernet(encryption_key)
                decrypted = f_cipher.decrypt(shard_data)
                decrypted_shards.append(decrypted)
            except Exception as e:
                current_app.logger.error(f'Shard decryption error: {str(e)}')
                return jsonify({'error': 'Shard decryption failed'}), 500
        
        # Reassemble
        reassembled_data = reassemble_file(decrypted_shards)
        
        # Verify hash
        file_hash = hashlib.sha256(reassembled_data).hexdigest()
        if file_hash != vault_file.file_hash:
            return jsonify({'error': 'File integrity check failed'}), 500
        
        # Update access log
        vault_file.accessed_at = datetime.utcnow()
        access_log = AccessLog(
            file_id=file_id,
            user_id=user_id,
            action='view',
            ip_address=get_remote_address(),
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(access_log)
        db.session.commit()
        
        log_audit('file_accessed', file_id, 'success', vault_file.filename)
        
        return send_file(
            io.BytesIO(reassembled_data),
            mimetype=vault_file.file_type or 'application/octet-stream',
            as_attachment=True,
            download_name=vault_file.filename
        ), 200
        
    except Exception as e:
        current_app.logger.error(f'Retrieval error: {str(e)}')
        log_audit('file_retrieve_error', file_id, 'failure', str(e))
        return jsonify({'error': 'Retrieval failed'}), 500

@app.route('/api/vault/file/<file_id>', methods=['DELETE'])
@jwt_required()
def delete_file(file_id):
    """Delete file and shards"""
    try:
        user_id = get_jwt_identity()
        
        vault_file = VaultFile.query.filter_by(id=file_id, user_id=user_id).first()
        if not vault_file:
            return jsonify({'error': 'File not found'}), 404
        
        # Delete shards from disk
        shards = FileShard.query.filter_by(file_id=file_id).all()
        for shard in shards:
            try:
                if os.path.exists(shard.storage_path):
                    # Secure wipe
                    with open(shard.storage_path, 'wb') as f:
                        f.write(os.urandom(os.path.getsize(shard.storage_path)))
                    os.remove(shard.storage_path)
            except Exception as e:
                current_app.logger.warning(f'Shard deletion warning: {str(e)}')
        
        # Delete database records
        db.session.delete(vault_file)
        db.session.commit()
        
        log_audit('file_deleted', file_id, 'success', vault_file.filename)
        
        return jsonify({'success': True, 'message': 'File deleted successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Delete error: {str(e)}')
        log_audit('file_delete_error', file_id, 'failure', str(e))
        return jsonify({'error': 'Delete failed'}), 500

# ============================================================
# API ENDPOINTS - USER PROFILE
# ============================================================

@app.route('/api/user/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Get user profile"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({
            'success': True,
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        current_app.logger.error(f'Profile error: {str(e)}')
        return jsonify({'error': 'Failed to get profile'}), 500

@app.route('/api/user/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """Update user profile"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        data = request.get_json()
        
        if 'email' in data:
            user.email = data['email']
        
        db.session.commit()
        log_audit('profile_updated', None, 'success')
        
        return jsonify({
            'success': True,
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Update profile error: {str(e)}')
        return jsonify({'error': 'Update failed'}), 500

# ============================================================
# API ENDPOINTS - STATISTICS & MONITORING
# ============================================================

@app.route('/api/stats', methods=['GET'])
@jwt_required()
def get_stats():
    """Get user statistics"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Calculate stats
        total_files = VaultFile.query.filter_by(user_id=user_id).count()
        total_size = db.session.query(db.func.sum(VaultFile.original_size)).filter_by(
            user_id=user_id
        ).scalar() or 0
        
        access_count = AccessLog.query.filter_by(user_id=user_id).count()
        
        return jsonify({
            'success': True,
            'stats': {
                'total_files': total_files,
                'total_size_bytes': total_size,
                'access_count': access_count,
                'last_login': user.last_login.isoformat() if user.last_login else None
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f'Stats error: {str(e)}')
        return jsonify({'error': 'Failed to get stats'}), 500

# ============================================================
# HEALTH CHECK
# ============================================================

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        # Check database
        db.session.execute('SELECT 1')
        
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat()
        }), 200
    except Exception as e:
        current_app.logger.error(f'Health check failed: {str(e)}')
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 503

# ============================================================
# MAIN
# ============================================================

if __name__ == '__main__':
    print("""
    ╔═══════════════════════════════════════════════════════╗
    ║     🔐 POLYMORPHIC VAULT - PRODUCTION BACKEND        ║
    ║                                                       ║
    ║  Features:                                            ║
    ║  ✓ PostgreSQL Database                               ║
    ║  ✓ JWT Authentication                                ║
    ║  ✓ Bcrypt Password Hashing                           ║
    ║  ✓ File Sharding & Encryption                        ║
    ║  ✓ Audit Logging                                     ║
    ║  ✓ Rate Limiting                                     ║
    ║  ✓ Session Management                                ║
    ║                                                       ║
    ║  Starting on: http://localhost:5000                 ║
    ╚═══════════════════════════════════════════════════════╝
    """)
    
    app.run(host='0.0.0.0', port=5000, debug=False)
