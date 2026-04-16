"""
Polymorphic Vault - Testing Suite
Comprehensive tests for backend API and core functionality
"""

import pytest
import json
from datetime import datetime
from app_production import create_app, db, User, VaultFile, AccessLog

@pytest.fixture
def app():
    """Create test application"""
    app = create_app('testing')
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    """Create test client"""
    return app.test_client()

@pytest.fixture
def auth_token(client):
    """Get authentication token"""
    # Register user
    client.post('/api/auth/register', 
        json={
            'username': 'testuser',
            'email': 'test@vault.local',
            'password': 'password123'
        }
    )
    
    # Login user
    response = client.post('/api/auth/login',
        json={
            'username': 'testuser',
            'password': 'password123',
            'device_info': 'Test Device'
        }
    )
    
    data = json.loads(response.data)
    return data['access_token']

# ============================================================
# AUTHENTICATION TESTS
# ============================================================

class TestAuthentication:
    """Test authentication endpoints"""
    
    def test_register_success(self, client):
        """Test successful user registration"""
        response = client.post('/api/auth/register',
            json={
                'username': 'newuser',
                'email': 'new@vault.local',
                'password': 'password123'
            },
            content_type='application/json'
        )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['success'] is True
        assert data['user']['username'] == 'newuser'
    
    def test_register_duplicate_username(self, client):
        """Test registration with duplicate username"""
        # Register first user
        client.post('/api/auth/register',
            json={
                'username': 'testuser',
                'email': 'test1@vault.local',
                'password': 'password123'
            }
        )
        
        # Try to register with same username
        response = client.post('/api/auth/register',
            json={
                'username': 'testuser',
                'email': 'test2@vault.local',
                'password': 'password123'
            }
        )
        
        assert response.status_code == 409
    
    def test_login_success(self, client):
        """Test successful login"""
        # Register user first
        client.post('/api/auth/register',
            json={
                'username': 'testuser',
                'email': 'test@vault.local',
                'password': 'password123'
            }
        )
        
        # Login
        response = client.post('/api/auth/login',
            json={
                'username': 'testuser',
                'password': 'password123',
                'device_info': 'Test Device'
            }
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'access_token' in data
        assert data['user']['username'] == 'testuser'
    
    def test_login_invalid_password(self, client):
        """Test login with invalid password"""
        # Register user
        client.post('/api/auth/register',
            json={
                'username': 'testuser',
                'email': 'test@vault.local',
                'password': 'password123'
            }
        )
        
        # Try wrong password
        response = client.post('/api/auth/login',
            json={
                'username': 'testuser',
                'password': 'wrongpassword',
                'device_info': 'Test Device'
            }
        )
        
        assert response.status_code == 401
    
    def test_logout(self, client, auth_token):
        """Test logout"""
        response = client.post('/api/auth/logout',
            headers={'Authorization': f'Bearer {auth_token}'}
        )
        
        assert response.status_code == 200

# ============================================================
# VAULT OPERATIONS TESTS
# ============================================================

class TestVaultOperations:
    """Test vault file operations"""
    
    def test_upload_file(self, client, auth_token):
        """Test file upload"""
        # Create test file
        data = b'Test file content'
        
        response = client.post('/api/vault/upload',
            headers={'Authorization': f'Bearer {auth_token}'},
            data={'file': (b'test.txt', data)}
        )
        
        assert response.status_code == 201
        resp_data = json.loads(response.data)
        assert resp_data['success'] is True
        assert resp_data['file']['filename'] == 'test.txt'
    
    def test_list_files(self, client, auth_token):
        """Test file listing"""
        # Upload file first
        client.post('/api/vault/upload',
            headers={'Authorization': f'Bearer {auth_token}'},
            data={'file': (b'test.txt', b'Test content')}
        )
        
        # List files
        response = client.get('/api/vault/files',
            headers={'Authorization': f'Bearer {auth_token}'}
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert len(data['files']) == 1
    
    def test_delete_file(self, client, auth_token):
        """Test file deletion"""
        # Upload file
        upload_response = client.post('/api/vault/upload',
            headers={'Authorization': f'Bearer {auth_token}'},
            data={'file': (b'test.txt', b'Test content')}
        )
        
        file_data = json.loads(upload_response.data)
        file_id = file_data['file']['id']
        
        # Delete file
        response = client.delete(f'/api/vault/file/{file_id}',
            headers={'Authorization': f'Bearer {auth_token}'}
        )
        
        assert response.status_code == 200

# ============================================================
# USER PROFILE TESTS
# ============================================================

class TestUserProfile:
    """Test user profile endpoints"""
    
    def test_get_profile(self, client, auth_token):
        """Test getting user profile"""
        response = client.get('/api/user/profile',
            headers={'Authorization': f'Bearer {auth_token}'}
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'user' in data
    
    def test_update_profile(self, client, auth_token):
        """Test updating user profile"""
        response = client.put('/api/user/profile',
            headers={'Authorization': f'Bearer {auth_token}'},
            json={'email': 'newemail@vault.local'}
        )
        
        assert response.status_code == 200

# ============================================================
# STATISTICS TESTS
# ============================================================

class TestStatistics:
    """Test statistics endpoints"""
    
    def test_get_stats(self, client, auth_token):
        """Test getting user statistics"""
        # Upload a file first
        client.post('/api/vault/upload',
            headers={'Authorization': f'Bearer {auth_token}'},
            data={'file': (b'test.txt', b'Test content')}
        )
        
        response = client.get('/api/stats',
            headers={'Authorization': f'Bearer {auth_token}'}
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['stats']['total_files'] == 1

# ============================================================
# SECURITY TESTS
# ============================================================

class TestSecurity:
    """Test security features"""
    
    def test_unauthorized_access(self, client):
        """Test access without token"""
        response = client.get('/api/vault/files')
        assert response.status_code == 401
    
    def test_invalid_token(self, client):
        """Test access with invalid token"""
        response = client.get('/api/vault/files',
            headers={'Authorization': 'Bearer invalid_token'}
        )
        assert response.status_code == 422
    
    def test_password_hashing(self):
        """Test password hashing"""
        from bcrypt import checkpw, gensalt, hashpw
        
        password = 'test_password_123'
        hashed = hashpw(password.encode(), gensalt(rounds=12))
        
        assert checkpw(password.encode(), hashed)
        assert not checkpw('wrong_password'.encode(), hashed)

# ============================================================
# HEALTH CHECK TESTS
# ============================================================

class TestHealth:
    """Test health check"""
    
    def test_health_endpoint(self, client):
        """Test health check endpoint"""
        response = client.get('/api/health')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'healthy'

# ============================================================
# RUN TESTS
# ============================================================

if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])
