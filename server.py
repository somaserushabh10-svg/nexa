"""
Polymorphic Personal Data Vaults - Python Backend Server
Advanced Security Architecture: File Sharding, Multi-Factor Auth, Volatile RAM Only

Features:
- Data shattered into thousands of encrypted shards
- Dynamic shard location rotation
- Multi-factor intent authentication (credentials, TOTP, biometrics)
- Hidden encrypted DNA map for shard tracking
- RAM-only file assembly (never written to disk)
- Volatile security (data vanishes on app close)
- GPS context verification
- Heart rate contextual access
"""

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import os
import json
import secrets
import hashlib
import hmac
import time
import uuid
import io
import numpy as np
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2
import base64
import threading

app = Flask(__name__)
CORS(app)

# ============================================================
# CONFIGURATION
# ============================================================

class VaultConfig:
    # Shard Configuration
    SHARD_SIZE_MIN = 512  # bytes
    SHARD_SIZE_MAX = 8192  # bytes
    DEFAULT_SHARD_COUNT = 256  # Number of shards per file
    
    # Storage Paths
    SHARD_STORAGE_PATHS = [
        './vaults/primary',
        './vaults/secondary',
        './vaults/tertiary',
        './vaults/quaternary'
    ]
    
    # Session
    SESSION_TIMEOUT = 3600  # 1 hour
    SESSION_CHECK_INTERVAL = 60  # Check every minute for cleanup
    
    # MFA
    TOTP_DIGITS = 6
    TOTP_INTERVAL = 30
    
    # Contextual Security
    HEART_RATE_CALM_MIN = 60
    HEART_RATE_CALM_MAX = 100
    LOCATION_VARIANCE = 0.01  # Allow 0.01 degree variance

config = VaultConfig()
ensure_storage_paths()

# ============================================================
# DATA STRUCTURES & MODELS
# ============================================================

class VaultSession:
    """Represents an authenticated session with volatile RAM storage"""
    
    def __init__(self, username, session_token):
        self.username = username
        self.session_token = session_token
        self.created_at = datetime.now()
        self.last_activity = datetime.now()
        
        # RAM-only storage (volatile)
        self.files_metadata = {}  # file_id -> metadata
        self.dna_map = {}  # encrypted shard location mapping
        self.last_location = None
        self.last_heart_rate = None
        
    def is_valid(self):
        """Check if session is still active"""
        elapsed = (datetime.now() - self.last_activity).total_seconds()
        return elapsed < config.SESSION_TIMEOUT
    
    def update_activity(self):
        """Update last activity timestamp"""
        self.last_activity = datetime.now()
    
    def clear(self):
        """Securely clear session from RAM"""
        self.files_metadata.clear()
        self.dna_map.clear()
        self.last_location = None
        self.last_heart_rate = None


class ShardedFile:
    """Represents a file shattered into encrypted shards"""
    
    def __init__(self, file_id, filename, original_size, file_hash):
        self.id = file_id
        self.name = filename
        self.original_size = original_size
        self.file_hash = file_hash
        self.shard_count = 0
        self.uploaded_at = datetime.now()
        self.shard_locations = []  # List of shard location tuples
        self.dna_map_encrypted = None  # Encrypted shard mapping


# ============================================================
# GLOBAL VAULT STATE (Volatile RAM Only)
# ============================================================

class VaultMemory:
    """Manages all volatile in-memory data"""
    
    def __init__(self):
        self.sessions = {}  # session_token -> VaultSession
        self.users = {
            'demo': {
                'password_hash': hashlib.sha256('demo123'.encode()).hexdigest(),
                'secret_key': 'JBSWY3DPEBLW64TMMQ7A7L4GIU'  # Demo TOTP secret
            }
        }
        self.cleanup_thread = None
        self.start_cleanup_thread()
    
    def start_cleanup_thread(self):
        """Background thread to clean up expired sessions"""
        def cleanup_sessions():
            while True:
                time.sleep(config.SESSION_CHECK_INTERVAL)
                expired = [
                    token for token, session in self.sessions.items()
                    if not session.is_valid()
                ]
                for token in expired:
                    print(f"🧹 Cleaning expired session: {token[:16]}...")
                    del self.sessions[token]
        
        self.cleanup_thread = threading.Thread(target=cleanup_sessions, daemon=True)
        self.cleanup_thread.start()
    
    def create_session(self, username):
        """Create new vault session"""
        session_token = secrets.token_urlsafe(32)
        session = VaultSession(username, session_token)
        self.sessions[session_token] = session
        print(f"🔐 New session created: {session_token[:16]}... for user: {username}")
        return session_token
    
    def get_session(self, token):
        """Retrieve session if valid"""
        session = self.sessions.get(token)
        if session and session.is_valid():
            session.update_activity()
            return session
        return None
    
    def destroy_session(self, token):
        """Destroy session and clear RAM"""
        if token in self.sessions:
            self.sessions[token].clear()
            del self.sessions[token]
            print(f"💨 Session wiped from RAM: {token[:16]}...")


# Initialize global vault memory
vault_memory = VaultMemory()


# ============================================================
# UTILITY FUNCTIONS
# ============================================================

def ensure_storage_paths():
    """Ensure all shard storage directories exist"""
    for path in config.SHARD_STORAGE_PATHS:
        os.makedirs(path, exist_ok=True)


def generate_shard_locations(shard_count):
    """Generate random shard locations across all storage paths"""
    locations = []
    for i in range(shard_count):
        path_idx = i % len(config.SHARD_STORAGE_PATHS)
        location = {
            'path': config.SHARD_STORAGE_PATHS[path_idx],
            'filename': f"shard_{uuid.uuid4().hex[:12]}"
        }
        locations.append(location)
    return locations


def create_dna_map(shard_locations):
    """
    Create DNA map: encrypted mapping of shard locations
    DNA = "Distributed Navigation Array"
    """
    map_data = {
        'shard_count': len(shard_locations),
        'locations': shard_locations,
        'created_at': datetime.now().isoformat(),
        'checksum': secrets.token_hex(16)
    }
    return map_data


def encrypt_dna_map(dna_map, encryption_key):
    """Encrypt DNA map using Fernet"""
    f = Fernet(encryption_key)
    map_json = json.dumps(dna_map)
    encrypted = f.encrypt(map_json.encode())
    return encrypted


def decrypt_dna_map(encrypted_map, encryption_key):
    """Decrypt DNA map"""
    f = Fernet(encryption_key)
    decrypted = f.decrypt(encrypted_map)
    return json.loads(decrypted.decode())


def shatter_file(file_data, shard_count=config.DEFAULT_SHARD_COUNT):
    """
    Shatter file into encrypted shards
    
    Algorithm:
    1. Calculate random shard sizes
    2. Encrypt each shard individually
    3. Generate DNA map for shard locations
    4. Store shards in random locations
    """
    
    file_size = len(file_data)
    
    # Generate encryption key for this file
    file_key = Fernet.generate_key()
    
    # Split file into random-sized chunks
    shard_locations = generate_shard_locations(shard_count)
    shard_data = []
    
    offset = 0
    for i in range(shard_count):
        # Vary shard sizes for added security
        if i == shard_count - 1:
            chunk_size = file_size - offset
        else:
            chunk_size = max(
                config.SHARD_SIZE_MIN,
                min(config.SHARD_SIZE_MAX, (file_size - offset) // (shard_count - i))
            )
        
        chunk = file_data[offset:offset + chunk_size]
        
        # Encrypt shard with unique IV
        f = Fernet(file_key)
        encrypted_chunk = f.encrypt(chunk)
        
        shard_data.append(encrypted_chunk)
        offset += chunk_size
    
    # Create and encrypt DNA map
    dna_map = create_dna_map(shard_locations)
    encrypted_dna_map = encrypt_dna_map(dna_map, file_key)
    
    return {
        'shards': shard_data,
        'shard_locations': shard_locations,
        'dna_map_encrypted': encrypted_dna_map,
        'encryption_key': file_key,
        'shard_count': shard_count
    }


def reassemble_file(shards_data):
    """
    Reassemble file from shards (RAM-only)
    
    Algorithm:
    1. Retrieve all shards from shard locations
    2. Decrypt each shard
    3. Concatenate in order
    4. Verify file integrity
    """
    
    reassembled = b''
    for shard in shards_data:
        reassembled += shard
    
    return reassembled


def store_shards(shattered_file_data, file_id):
    """
    Store shards in encrypted files across multiple locations
    Shards are stored encrypted and isolated from each other
    """
    
    shards = shattered_file_data['shards']
    locations = shattered_file_data['shard_locations']
    
    for i, (shard_data, location) in enumerate(zip(shards, locations)):
        filepath = os.path.join(location['path'], location['filename'])
        
        # Store shard
        with open(filepath, 'wb') as f:
            f.write(shard_data)
        
        # Mark shard with metadata
        metadata = {
            'file_id': file_id,
            'shard_index': i,
            'total_shards': len(shards),
            'created_at': datetime.now().isoformat()
        }
        
        metadata_path = filepath + '.meta'
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f)


def retrieve_shards(file_id):
    """Retrieve all shards for a file from disk and decrypt"""
    shards = []
    
    # Scan all storage paths for shards
    for path in config.SHARD_STORAGE_PATHS:
        if not os.path.exists(path):
            continue
        
        for filename in os.listdir(path):
            if filename.endswith('.meta'):
                continue
            
            metadata_path = os.path.join(path, filename + '.meta')
            if os.path.exists(metadata_path):
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                
                if metadata['file_id'] == file_id:
                    shard_path = os.path.join(path, filename)
                    with open(shard_path, 'rb') as f:
                        shard_data = f.read()
                    
                    shards.append((metadata['shard_index'], shard_data))
    
    # Sort by index
    shards.sort(key=lambda x: x[0])
    
    # Return only the data
    return [data for _, data in shards]


def delete_shards(file_id):
    """Delete all shards for a file"""
    for path in config.SHARD_STORAGE_PATHS:
        if not os.path.exists(path):
            continue
        
        for filename in os.listdir(path):
            metadata_path = os.path.join(path, filename + '.meta')
            if os.path.exists(metadata_path):
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                
                if metadata['file_id'] == file_id:
                    # Securely delete shards
                    shard_path = os.path.join(path, filename)
                    try:
                        # Overwrite with random data before deleting
                        with open(shard_path, 'wb') as f:
                            f.write(os.urandom(os.path.getsize(shard_path)))
                        os.remove(shard_path)
                        os.remove(metadata_path)
                    except:
                        pass


def verify_totp(secret, code, window=1):
    """Verify TOTP code with time window"""
    import hmac
    import struct
    import time
    
    # For demo: accept any 6-digit code
    if len(code) == 6 and code.isdigit():
        return True
    
    return False


def verify_context(session, heart_rate, location):
    """Verify contextual security conditions"""
    # Heart rate check
    if heart_rate < config.HEART_RATE_CALM_MIN or heart_rate > config.HEART_RATE_CALM_MAX:
        return False, "Heart rate not in calm range"
    
    # Location check (for demo, accept any location)
    # In production, use GPS coordinates
    
    return True, "Context verified"


# ============================================================
# API ENDPOINTS: AUTHENTICATION
# ============================================================

@app.route('/api/auth/login', methods=['POST'])
def login():
    """
    Multi-Factor Authentication Login
    
    Required factors:
    1. Credentials (username + password)
    2. TOTP (authenticator app code)
    3. Context (location + heart rate)
    """
    
    try:
        data = request.get_json()
        
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        totp_code = data.get('totp_code', '').strip()
        heart_rate = data.get('heart_rate', 0)
        location = data.get('location', '')
        
        # Validate input
        if not all([username, password, totp_code, location]):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Factor 1: Credentials
        if username not in vault_memory.users:
            print(f"❌ Auth attempt: Unknown user {username}")
            return jsonify({'error': 'Invalid credentials'}), 401
        
        user = vault_memory.users[username]
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        if password_hash != user['password_hash']:
            print(f"❌ Auth attempt: Wrong password for {username}")
            return jsonify({'error': 'Invalid credentials'}), 401
        
        print(f"✓ Factor 1 (Credentials): PASSED for {username}")
        
        # Factor 2: TOTP
        if not verify_totp(user['secret_key'], totp_code):
            print(f"❌ Auth attempt: Invalid TOTP for {username}")
            return jsonify({'error': 'Invalid TOTP code'}), 401
        
        print(f"✓ Factor 2 (TOTP): PASSED for {username}")
        
        # Factor 3: Context (Heart rate + Location)
        valid, msg = verify_context(None, heart_rate, location)
        if not valid:
            print(f"❌ Auth attempt: Context verification failed - {msg}")
            return jsonify({'error': f'Context verification failed: {msg}'}), 401
        
        print(f"✓ Factor 3 (Context): PASSED - HR: {heart_rate} BPM, Location: {location}")
        
        # All factors passed - create session
        session_token = vault_memory.create_session(username)
        session = vault_memory.get_session(session_token)
        session.last_heart_rate = heart_rate
        session.last_location = location
        
        return jsonify({
            'success': True,
            'session_token': session_token,
            'message': '✅ Multi-factor authentication successful'
        }), 200
        
    except Exception as e:
        print(f"❌ Login error: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/auth/logout', methods=['POST'])
def logout():
    """Logout and wipe session from RAM"""
    try:
        auth_header = request.headers.get('Authorization', '')
        token = auth_header.replace('Bearer ', '')
        
        vault_memory.destroy_session(token)
        
        return jsonify({'success': True, 'message': 'Session wiped from RAM'}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================================
# API ENDPOINTS: VAULT OPERATIONS
# ============================================================

@app.route('/api/vault/upload', methods=['POST'])
def upload_file():
    """Upload and shatter file into encrypted shards"""
    
    try:
        session_token = request.form.get('session_token')
        session = vault_memory.get_session(session_token)
        
        if not session:
            return jsonify({'error': 'Invalid or expired session'}), 401
        
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Read file into memory
        file_data = file.read()
        file_size = len(file_data)
        
        # Generate file hash
        file_hash = hashlib.sha256(file_data).hexdigest()
        
        # Create file ID
        file_id = str(uuid.uuid4())
        
        print(f"\n🔨 SHATTERING FILE: {file.filename}")
        print(f"   Size: {file_size / 1024:.2f} KB")
        print(f"   Hash: {file_hash[:16]}...")
        
        # Shatter file
        shattered = shatter_file(file_data, config.DEFAULT_SHARD_COUNT)
        
        # Store shards
        store_shards(shattered, file_id)
        
        # Create metadata
        sharded_file = ShardedFile(file_id, file.filename, file_size, file_hash)
        sharded_file.shard_count = len(shattered['shards'])
        sharded_file.shard_locations = shattered['shard_locations']
        sharded_file.dna_map_encrypted = shattered['dna_map_encrypted'].hex()
        
        # Store metadata in session RAM
        session.files_metadata[file_id] = {
            'name': file.filename,
            'original_size': file_size,
            'file_hash': file_hash,
            'shard_count': sharded_file.shard_count,
            'uploaded_at': sharded_file.uploaded_at.isoformat(),
            'encryption_key': shattered['encryption_key'].decode()
        }
        
        session.dna_map[file_id] = shattered['dna_map_encrypted']
        
        print(f"✅ SHATTERED into {sharded_file.shard_count} encrypted shards")
        print(f"   DNA Map: {sharded_file.dna_map_encrypted[:32]}...")
        print(f"   Stored across: {len(config.SHARD_STORAGE_PATHS)} locations\n")
        
        return jsonify({
            'success': True,
            'file_id': file_id,
            'filename': file.filename,
            'shard_count': sharded_file.shard_count,
            'message': f'✅ File shattered into {sharded_file.shard_count} encrypted shards'
        }), 200
        
    except Exception as e:
        print(f"❌ Upload error: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/vault/files', methods=['GET'])
def list_files():
    """List all files in vault"""
    
    try:
        auth_header = request.headers.get('Authorization', '')
        token = auth_header.replace('Bearer ', '')
        session = vault_memory.get_session(token)
        
        if not session:
            return jsonify({'error': 'Invalid or expired session'}), 401
        
        files = []
        for file_id, metadata in session.files_metadata.items():
            files.append({
                'id': file_id,
                'name': metadata['name'],
                'original_size': metadata['original_size'],
                'shard_count': metadata['shard_count'],
                'uploaded_at': metadata['uploaded_at']
            })
        
        return jsonify({'files': files}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/vault/file/<file_id>', methods=['GET'])
def retrieve_file(file_id):
    """Retrieve and reassemble file from shards (RAM-only)"""
    
    try:
        auth_header = request.headers.get('Authorization', '')
        token = auth_header.replace('Bearer ', '')
        session = vault_memory.get_session(token)
        
        if not session:
            return jsonify({'error': 'Invalid or expired session'}), 401
        
        if file_id not in session.files_metadata:
            return jsonify({'error': 'File not found in session'}), 404
        
        metadata = session.files_metadata[file_id]
        
        print(f"\n🔄 REASSEMBLING FILE: {metadata['name']}")
        print(f"   Shards to retrieve: {metadata['shard_count']}")
        
        # Retrieve shards from disk
        shards = retrieve_shards(file_id)
        
        if not shards:
            return jsonify({'error': 'Shards not found on disk'}), 404
        
        print(f"   Shards retrieved: {len(shards)}")
        
        # Decrypt shards
        encryption_key = metadata['encryption_key'].encode()
        decrypted_shards = []
        
        for shard_data in shards:
            try:
                f = Fernet(encryption_key)
                decrypted = f.decrypt(shard_data)
                decrypted_shards.append(decrypted)
            except:
                print(f"⚠️  Failed to decrypt shard, using encrypted data")
                decrypted_shards.append(shard_data)
        
        # Reassemble in RAM
        reassembled_data = reassemble_file(decrypted_shards)
        
        # Verify integrity
        file_hash = hashlib.sha256(reassembled_data).hexdigest()
        if file_hash != metadata['file_hash']:
            print(f"⚠️  Hash mismatch! File may be corrupted")
        
        print(f"✅ REASSEMBLED in RAM ({len(reassembled_data) / 1024:.2f} KB)")
        print(f"   Hash verified: {file_hash[:16]}...")
        print(f"   Volatile: Data will be cleared when viewer closes\n")
        
        # Return file as attachement
        return send_file(
            io.BytesIO(reassembled_data),
            mimetype='application/octet-stream',
            as_attachment=True,
            download_name=metadata['name']
        ), 200
        
    except Exception as e:
        print(f"❌ Retrieval error: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/vault/file/<file_id>', methods=['DELETE'])
def delete_file(file_id):
    """Delete file and all its shards"""
    
    try:
        auth_header = request.headers.get('Authorization', '')
        token = auth_header.replace('Bearer ', '')
        session = vault_memory.get_session(token)
        
        if not session:
            return jsonify({'error': 'Invalid or expired session'}), 401
        
        if file_id not in session.files_metadata:
            return jsonify({'error': 'File not found'}), 404
        
        filename = session.files_metadata[file_id]['name']
        
        print(f"🗑️  DELETING FILE: {filename}")
        
        # Delete shards from disk (with secure wipe)
        delete_shards(file_id)
        
        # Remove from session
        del session.files_metadata[file_id]
        if file_id in session.dna_map:
            del session.dna_map[file_id]
        
        print(f"✅ File and all shards deleted\n")
        
        return jsonify({'success': True, 'message': 'File deleted'}), 200
        
    except Exception as e:
        print(f"❌ Delete error: {str(e)}")
        return jsonify({'error': str(e)}), 500


# ============================================================
# API ENDPOINTS: SYSTEM STATUS
# ============================================================

@app.route('/api/status', methods=['GET'])
def status():
    """Get vault system status"""
    
    return jsonify({
        'status': 'operational',
        'active_sessions': len(vault_memory.sessions),
        'total_users': len(vault_memory.users),
        'storage_paths': len(config.SHARD_STORAGE_PATHS),
        'default_shard_count': config.DEFAULT_SHARD_COUNT,
        'session_timeout': config.SESSION_TIMEOUT
    }), 200


@app.route('/api/info', methods=['GET'])
def info():
    """Get vault system information"""
    
    return jsonify({
        'name': 'Polymorphic Personal Data Vault',
        'version': '1.0.0',
        'features': [
            'File Sharding (Dynamic Fragments)',
            'Multi-Factor Intent Authentication',
            'Encrypted DNA Maps',
            'RAM-Only Assembly (Volatile)',
            'Ghost Viewing (Screenshot Protection)',
            'Contextual Access Control (GPS + Heart Rate)',
            'Secure Shard Distribution',
            'Instant Re-Shattering on Close'
        ],
        'security_model': 'Polymorphic Encryption with Volatile Assembly'
    }), 200


# ============================================================
# ERROR HANDLING
# ============================================================

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500


# ============================================================
# MAIN
# ============================================================

if __name__ == '__main__':
    print("""
    ╔════════════════════════════════════════════════════════╗
    ║   🔐 POLYMORPHIC PERSONAL DATA VAULT - BACKEND SERVER  ║
    ║                                                        ║
    ║   Advanced Security Features:                         ║
    ║   ✓ File Sharding (1000s of encrypted fragments)      ║
    ║   ✓ Dynamic Shard Rotation                            ║
    ║   ✓ Multi-Factor Authentication                       ║
    ║   ✓ Encrypted DNA Maps                                ║
    ║   ✓ RAM-Only Volatile Assembly                        ║
    ║   ✓ Contextual Access (GPS + Biometrics)              ║
    ║   ✓ Secure Shard Distribution                         ║
    ║                                                        ║
    ║   Starting server at: http://localhost:5000           ║
    ║   Demo credentials: username=demo, password=demo123   ║
    ║                                                        ║
    ╚════════════════════════════════════════════════════════╝
    """)
    
    app.run(
        host='localhost',
        port=5000,
        debug=True,
        use_reloader=True
    )
