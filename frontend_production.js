/**
 * Polymorphic Vault - Production Frontend
 * JWT Authentication, Production Security, Enhanced UI
 */

const API_BASE = '/api';
let authToken = localStorage.getItem('authToken');

// ============================================================
// AUTHENTICATION STATE
// ============================================================

const auth = {
    token: authToken || null,
    user: null,
    isAuthenticated: !!authToken,
    
    setToken(token) {
        this.token = token;
        this.isAuthenticated = !!token;
        if (token) {
            localStorage.setItem('authToken', token);
        } else {
            localStorage.removeItem('authToken');
        }
    },
    
    setUser(user) {
        this.user = user;
        localStorage.setItem('user', JSON.stringify(user));
    },
    
    getUser() {
        if (this.user) return this.user;
        const stored = localStorage.getItem('user');
        if (stored) {
            try {
                this.user = JSON.parse(stored);
                return this.user;
            } catch (e) {
                return null;
            }
        }
        return null;
    }
};

// ============================================================
// API UTILITY
// ============================================================

async function apiCall(endpoint, options = {}) {
    /**Make authenticated API call*/
    const headers = {
        'Content-Type': 'application/json',
        ...(auth.token && { 'Authorization': `Bearer ${auth.token}` }),
        ...options.headers
    };
    
    try {
        const response = await fetch(`${API_BASE}${endpoint}`, {
            ...options,
            headers
        });
        
        const data = await response.json();
        
        if (response.status === 401) {
            // Token expired
            auth.setToken(null);
            auth.setUser(null);
            showLogin();
            showToast('❌ Session expired. Please login again.', 'error');
            return null;
        }
        
        if (!response.ok) {
            throw new Error(data.error || 'API Error');
        }
        
        return data;
    } catch (error) {
        console.error('API Error:', error);
        showToast(`❌ ${error.message}`, 'error');
        return null;
    }
}

// ============================================================
// AUTHENTICATION HANDLERS
// ============================================================

async function handleRegister(event) {
    event.preventDefault();
    
    const username = document.getElementById('regUsername').value;
    const email = document.getElementById('regEmail').value;
    const password = document.getElementById('regPassword').value;
    const confirmPassword = document.getElementById('regConfirmPassword').value;
    
    if (password !== confirmPassword) {
        showToast('❌ Passwords do not match', 'error');
        return;
    }
    
    setLoading(true);
    
    const result = await apiCall('/auth/register', {
        method: 'POST',
        body: JSON.stringify({ username, email, password })
    });
    
    setLoading(false);
    
    if (result) {
        showToast('✅ Registration successful! Please login.', 'success');
        setTimeout(() => {
            document.getElementById('authTabs').click();
            document.getElementById('loginTab').click();
        }, 1500);
    }
}

async function handleLogin(event) {
    event.preventDefault();
    
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    const device_info = navigator.userAgent.substring(0, 100);
    
    setLoading(true);
    
    const result = await apiCall('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ username, password, device_info })
    });
    
    setLoading(false);
    
    if (result) {
        auth.setToken(result.access_token);
        auth.setUser(result.user);
        showToast(`✅ Welcome, ${result.user.username}!`, 'success');
        
        // Update UI
        updateUserDisplay();
        showVault();
        loadFiles();
    }
}

async function handleLogout() {
    if (!confirm('🚪 Logout and end session?')) return;
    
    await apiCall('/auth/logout', { method: 'POST' });
    
    auth.setToken(null);
    auth.setUser(null);
    showToast('🔐 Session ended', 'success');
    showLogin();
}

// ============================================================
// UI STATE MANAGEMENT
// ============================================================

function updateUserDisplay() {
    const user = auth.getUser();
    if (user) {
        document.getElementById('userDisplay').innerHTML = `
            <span>👤 ${user.username}</span>
            <button onclick="handleLogout()" class="logout-btn">Logout</button>
        `;
    }
}

function showLogin() {
    document.getElementById('loginPanel').classList.remove('hidden');
    document.getElementById('vaultPanel').classList.add('hidden');
    document.getElementById('viewerPanel').classList.add('hidden');
    document.getElementById('userDisplay').innerHTML = '';
}

function showVault() {
    document.getElementById('loginPanel').classList.add('hidden');
    document.getElementById('vaultPanel').classList.remove('hidden');
    document.getElementById('viewerPanel').classList.add('hidden');
    updateUserDisplay();
}

function showViewer() {
    document.getElementById('loginPanel').classList.add('hidden');
    document.getElementById('vaultPanel').classList.add('hidden');
    document.getElementById('viewerPanel').classList.remove('hidden');
}

// ============================================================
// FILE OPERATIONS
// ============================================================

async function uploadFile(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    const formData = new FormData();
    formData.append('file', file);
    
    showToast('📤 Uploading file...', 'info');
    
    try {
        const response = await fetch(`${API_BASE}/vault/upload`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${auth.token}`
            },
            body: formData
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || 'Upload failed');
        }
        
        showToast(`✅ File uploaded! Shattered into ${data.file.shard_count} shards`, 'success');
        await loadFiles();
        
    } catch (error) {
        showToast(`❌ ${error.message}`, 'error');
    }
}

async function loadFiles() {
    if (!auth.isAuthenticated) {
        showToast('❌ Please login first', 'error');
        return;
    }
    
    const result = await apiCall('/vault/files');
    
    if (result && result.files) {
        renderFileList(result.files);
    }
}

function renderFileList(files) {
    const container = document.getElementById('filesContainer');
    
    if (files.length === 0) {
        container.innerHTML = '<div class="no-files">📁 No files yet</div>';
        return;
    }
    
    container.innerHTML = files.map(file => `
        <div class="file-item">
            <div class="file-info">
                <div class="file-name">${file.filename}</div>
                <div class="file-meta">
                    Size: ${(file.original_size / 1024).toFixed(2)} KB | 
                    Shards: ${file.shard_count} | 
                    Uploaded: ${new Date(file.uploaded_at).toLocaleString()}
                </div>
            </div>
            <div class="file-actions">
                <button onclick="viewFile('${file.id}')" class="action-btn">👁️ View</button>
                <button onclick="downloadFile('${file.id}')" class="action-btn">📥 Download</button>
                <button onclick="deleteFile('${file.id}')" class="action-btn delete">🗑️ Delete</button>
            </div>
        </div>
    `).join('');
}

async function viewFile(fileId) {
    showToast('🔄 Retrieving file...', 'info');
    
    const result = await apiCall(`/vault/file/${fileId}`);
    
    if (result) {
        showToast(`✅ File retrieved from ${result.shards?.length || '?'} shards`, 'success');
        showViewer();
        // Load file preview here
    }
}

async function downloadFile(fileId) {
    window.open(`${API_BASE}/vault/file/${fileId}`, '_blank');
    showToast('📥 Download started', 'success');
}

async function deleteFile(fileId) {
    if (!confirm('❌ Delete this file? This cannot be undone.')) return;
    
    const result = await apiCall(`/vault/file/${fileId}`, { method: 'DELETE' });
    
    if (result) {
        showToast('✅ File deleted', 'success');
        await loadFiles();
    }
}

// ============================================================
// STATISTICS
// ============================================================

async function loadStats() {
    const result = await apiCall('/stats');
    
    if (result) {
        const stats = result.stats;
        document.getElementById('statsPanel').innerHTML = `
            <div class="stat-card">
                <span>📁 Files</span>
                <span>${stats.total_files}</span>
            </div>
            <div class="stat-card">
                <span>💾 Total Size</span>
                <span>${(stats.total_size_bytes / (1024 * 1024)).toFixed(2)} MB</span>
            </div>
            <div class="stat-card">
                <span>👁️ Views</span>
                <span>${stats.access_count}</span>
            </div>
        `;
    }
}

// ============================================================
// UTILITIES
// ============================================================

function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    document.getElementById('toastContainer').appendChild(toast);
    
    setTimeout(() => {
        toast.style.animation = 'slideOut 0.3s ease forwards';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

function setLoading(loading) {
    const button = document.querySelector('[type="submit"]');
    if (button) {
        button.disabled = loading;
        button.textContent = loading ? 'Loading...' : 'Login';
    }
}

// ============================================================
// INITIALIZATION
// ============================================================

document.addEventListener('DOMContentLoaded', () => {
    if (auth.isAuthenticated) {
        auth.setUser(JSON.parse(localStorage.getItem('user')));
        showVault();
        updateUserDisplay();
        loadFiles();
        loadStats();
    } else {
        showLogin();
    }
    
    // Event listeners
    const loginForm = document.getElementById('loginForm');
    if (loginForm) {
        loginForm.addEventListener('submit', handleLogin);
    }
    
    const registerForm = document.getElementById('registerForm');
    if (registerForm) {
        registerForm.addEventListener('submit', handleRegister);
    }
});
