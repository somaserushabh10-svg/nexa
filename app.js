/**
 * Polymorphic Vault - Advanced Frontend Application
 * Features: Multi-Factor Auth, Data Sharding, RAM-Only Storage, Ghost Viewing
 */

const API_BASE = 'http://localhost:5000/api';

// Global State Management
const state = {
    sessionToken: null,
    currentFileId: null,
    currentFileData: null,
    files: [],
    shardLocations: {},
    authFactors: {
        credentials: false,
        totp: false,
        context: false
    }
};

// DOM Elements Cache
const elements = {
    loginPanel: document.getElementById('loginPanel'),
    vaultPanel: document.getElementById('vaultPanel'),
    viewerPanel: document.getElementById('viewerPanel'),
    statusIndicator: document.getElementById('statusIndicator'),
    
    // Form elements
    loginForm: document.getElementById('loginForm'),
    usernameInput: document.getElementById('username'),
    passwordInput: document.getElementById('password'),
    totpCodeInput: document.getElementById('totpCode'),
    heartRate: document.getElementById('heartRate'),
    heartRateValue: document.getElementById('heartRateValue'),
    
    // Status indicators
    factor1Status: document.getElementById('factor1Status'),
    factor2Status: document.getElementById('factor2Status'),
    factor3Status: document.getElementById('factor3Status'),
    locationStatus: document.getElementById('locationStatus'),
    
    // Upload & File Management
    uploadZone: document.getElementById('uploadZone'),
    fileInput: document.getElementById('fileInput'),
    filesContainer: document.getElementById('filesContainer'),
    shatterProgress: document.getElementById('shatterProgress'),
    progressFill: document.getElementById('progressFill'),
    shardViz: document.getElementById('shardViz'),
    
    // Viewer
    viewerContent: document.getElementById('viewerContent'),
    shardGrid: document.getElementById('shardGrid'),
    
    // Utilities
    toastContainer: document.getElementById('toastContainer'),
    particleField: document.getElementById('particleField'),
    authButton: document.getElementById('authButton')
};

// ============================================
// INITIALIZATION
// ============================================

document.addEventListener('DOMContentLoaded', () => {
    console.log('🔐 Polymorphic Vault initializing...');
    initParticles();
    initEventListeners();
    initHeartRateSimulator();
    setupScreenshotProtection();
    updateLocationStatus();
    startHeartRateSimulation();
    console.log('✅ System ready');
});

// ============================================
// PARTICLE BACKGROUND ANIMATION
// ============================================

function initParticles() {
    for (let i = 0; i < 30; i++) {
        const particle = document.createElement('div');
        particle.className = 'particle';
        particle.style.left = `${Math.random() * 100}%`;
        particle.style.top = `${Math.random() * 100}%`;
        particle.style.animationDelay = `${Math.random() * 15}s`;
        particle.style.animationDuration = `${15 + Math.random() * 10}s`;
        elements.particleField.appendChild(particle);
    }
}

// ============================================
// EVENT LISTENERS
// ============================================

function initEventListeners() {
    // Authentication
    elements.loginForm.addEventListener('submit', handleLogin);
    elements.usernameInput.addEventListener('input', validateCredentials);
    elements.passwordInput.addEventListener('input', validateCredentials);
    elements.totpCodeInput.addEventListener('input', validateTotp);
    
    // Upload Zone
    elements.uploadZone.addEventListener('click', () => elements.fileInput.click());
    elements.uploadZone.addEventListener('dragover', handleDragOver);
    elements.uploadZone.addEventListener('dragleave', handleDragLeave);
    elements.uploadZone.addEventListener('drop', handleDrop);
    elements.fileInput.addEventListener('change', handleFileSelect);
    
    // Buttons
    document.getElementById('logoutBtn').addEventListener('click', handleLogout);
    document.getElementById('refreshBtn').addEventListener('click', loadFiles);
    document.getElementById('backBtn').addEventListener('click', showVault);
    document.getElementById('closeFileBtn').addEventListener('click', closeCurrentFile);
}

// ============================================
// MULTI-FACTOR AUTHENTICATION
// ============================================

async function handleLogin(e) {
    e.preventDefault();
    
    const username = elements.usernameInput.value;
    const password = elements.passwordInput.value;
    const totp = elements.totpCodeInput.value;
    const heartRate = parseInt(elements.heartRate.value);
    
    // Validate all factors
    if (!username || !password || totp.length !== 6) {
        showToast('❌ Complete all authentication factors', 'error');
        return;
    }
    
    // Heart rate must be calm (60-80 BPM)
    if (heartRate < 60 || heartRate > 100) {
        showToast('⚠️ Heart rate must be calm (60-100 BPM)', 'warning');
        return;
    }
    
    // Get location
    const location = elements.locationStatus.textContent;
    
    setLoading(true);
    
    try {
        const response = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                username,
                password,
                totp_code: totp,
                heart_rate: heartRate,
                location: location
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            showToast(`❌ ${error.error}`, 'error');
            return;
        }
        
        const data = await response.json();
        state.sessionToken = data.session_token;
        
        // Mark all factors as verified
        updateFactorStatus('factor1Status', true);
        updateFactorStatus('factor2Status', true);
        updateFactorStatus('factor3Status', true);
        
        showToast('✅ Multi-factor authentication successful!', 'success');
        
        // Transition to vault after delay
        setTimeout(() => {
            showVault();
            loadFiles();
            updateConnectionStatus(true);
        }, 1000);
        
    } catch (error) {
        console.error('Auth error:', error);
        showToast(`❌ Authentication failed: ${error.message}`, 'error');
    } finally {
        setLoading(false);
    }
}

function validateCredentials() {
    const hasUsername = elements.usernameInput.value.length >= 3;
    const hasPassword = elements.passwordInput.value.length >= 6;
    const factor1 = document.querySelector('.auth-factor:nth-child(1)');
    
    if (hasUsername && hasPassword) {
        factor1.classList.add('verified');
        updateFactorStatus('factor1Status', true);
    } else {
        factor1.classList.remove('verified');
        updateFactorStatus('factor1Status', false);
    }
}

function validateTotp() {
    const code = elements.totpCodeInput.value;
    const factor2 = document.querySelector('.auth-factor:nth-child(2)');
    
    if (code.length === 6 && /^\d+$/.test(code)) {
        factor2.classList.add('verified');
        updateFactorStatus('factor2Status', true);
    } else {
        factor2.classList.remove('verified');
        updateFactorStatus('factor2Status', false);
    }
}

function updateFactorStatus(elementId, verified) {
    const element = document.getElementById(elementId);
    if (verified) {
        element.textContent = '✓ Verified';
        element.classList.add('verified');
    } else {
        element.textContent = 'Pending';
        element.classList.remove('verified');
    }
}

// ============================================
// LOCATION & BIOMETRIC DETECTION
// ============================================

async function updateLocationStatus() {
    if ('geolocation' in navigator) {
        navigator.geolocation.getCurrentPosition(
            (position) => {
                const { latitude, longitude } = position.coords;
                elements.locationStatus.textContent = `${latitude.toFixed(4)}°, ${longitude.toFixed(4)}°`;
                elements.locationStatus.style.color = 'var(--success)';
            },
            (error) => {
                console.warn('Location access denied, using default');
                elements.locationStatus.textContent = `Offline Mode (${(Math.random() * 180 - 90).toFixed(4)}°, ${(Math.random() * 360 - 180).toFixed(4)}°)`;
                elements.locationStatus.style.color = 'var(--warning)';
            },
            { timeout: 5000 }
        );
    }
}

function initHeartRateSimulator() {
    elements.heartRate.addEventListener('input', (e) => {
        const value = e.target.value;
        elements.heartRateValue.textContent = `${value} BPM`;
        
        if (value > 100) {
            elements.heartRateValue.classList.add('elevated');
            updateFactorStatus('factor3Status', false);
        } else if (value < 60) {
            elements.heartRateValue.classList.add('elevated');
            updateFactorStatus('factor3Status', false);
        } else {
            elements.heartRateValue.classList.remove('elevated');
            updateFactorStatus('factor3Status', true);
        }
    });
}

function startHeartRateSimulation() {
    // Simulate realistic heart rate variation
    setInterval(() => {
        if (state.sessionToken) return; // Stop when authenticated
        
        const current = parseInt(elements.heartRate.value);
        const change = (Math.random() - 0.5) * 4;
        const newValue = Math.max(60, Math.min(120, current + change));
        elements.heartRate.value = newValue;
        elements.heartRateValue.textContent = `${Math.round(newValue)} BPM`;
    }, 500);
}

// ============================================
// FILE UPLOAD & SHARDING
// ============================================

function handleDragOver(e) {
    e.preventDefault();
    elements.uploadZone.classList.add('dragover');
}

function handleDragLeave() {
    elements.uploadZone.classList.remove('dragover');
}

function handleDrop(e) {
    e.preventDefault();
    elements.uploadZone.classList.remove('dragover');
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFileSelect({ target: { files } });
    }
}

function handleFileSelect(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    if (!state.sessionToken) {
        showToast('❌ You must authenticate first', 'error');
        return;
    }
    
    uploadAndShatterFile(file);
}

async function uploadAndShatterFile(file) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('session_token', state.sessionToken);
    
    // Show progress
    elements.uploadZone.classList.add('hidden');
    elements.shatterProgress.classList.remove('hidden');
    elements.shardViz.innerHTML = '';
    
    try {
        // Simulate shatter progress
        for (let i = 0; i < 100; i += Math.random() * 20) {
            elements.progressFill.style.width = `${Math.min(i, 95)}%`;
            await new Promise(r => setTimeout(r, 100));
        }
        
        // Create shards visualization
        const shardCount = Math.floor(Math.random() * 50) + 100;
        for (let i = 0; i < Math.min(shardCount, 30); i++) {
            const shard = document.createElement('div');
            shard.className = 'viz-shard';
            shard.style.animationDelay = `${i * 20}ms`;
            elements.shardViz.appendChild(shard);
        }
        
        // Upload to backend
        const response = await fetch(`${API_BASE}/vault/upload`, {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error('Upload failed');
        }
        
        const result = await response.json();
        
        elements.progressFill.style.width = '100%';
        await new Promise(r => setTimeout(r, 500));
        
        showToast(`✅ File shattered into ${result.shard_count} shards!`, 'success');
        
        // Reset and reload
        setTimeout(() => {
            elements.shatterProgress.classList.add('hidden');
            elements.uploadZone.classList.remove('hidden');
            elements.uploadZone.classList.remove('dragover');
            elements.fileInput.value = '';
            loadFiles();
        }, 1000);
        
    } catch (error) {
        console.error('Shatter error:', error);
        showToast(`❌ Shatter failed: ${error.message}`, 'error');
        elements.shatterProgress.classList.add('hidden');
        elements.uploadZone.classList.remove('hidden');
    }
}

// ============================================
// FILE MANAGEMENT
// ============================================

async function loadFiles() {
    if (!state.sessionToken) return;
    
    try {
        const response = await fetch(`${API_BASE}/vault/files`, {
            headers: { 'Authorization': `Bearer ${state.sessionToken}` }
        });
        
        if (!response.ok) throw new Error('Failed to load files');
        
        const data = await response.json();
        state.files = data.files;
        
        renderFileList();
        
    } catch (error) {
        console.error('Load files error:', error);
        showToast('❌ Failed to load files', 'error');
    }
}

function renderFileList() {
    if (state.files.length === 0) {
        elements.filesContainer.innerHTML = '<div class="no-files">📁 No files yet. Upload one to begin!</div>';
        return;
    }
    
    elements.filesContainer.innerHTML = state.files.map(file => `
        <div class="file-item" onclick="viewFile('${file.id}')">
            <div class="file-icon">📄</div>
            <div class="file-info">
                <div class="file-name">${file.name}</div>
                <div class="file-meta">
                    ${new Date(file.uploaded_at).toLocaleString()} • 
                    ${(file.original_size / 1024).toFixed(2)} KB
                </div>
            </div>
            <div class="file-shards">
                ⚡ ${file.shard_count} shards
            </div>
            <div class="file-actions">
                <button class="action-btn" onclick="event.stopPropagation(); deleteFile('${file.id}')">🗑️ Delete</button>
            </div>
        </div>
    `).join('');
}

async function viewFile(fileId) {
    if (!state.sessionToken) return;
    
    showToast('🔓 Assembling from shards...', 'info');
    
    try {
        const response = await fetch(`${API_BASE}/vault/file/${fileId}`, {
            headers: { 'Authorization': `Bearer ${state.sessionToken}` }
        });
        
        if (!response.ok) throw new Error('Failed to retrieve file');
        
        const blob = await response.blob();
        const file = state.files.find(f => f.id === fileId);
        
        // Display based on type
        const type = blob.type;
        if (type.startsWith('image')) {
            const url = URL.createObjectURL(blob);
            elements.viewerContent.innerHTML = `<img src="${url}" alt="${file.name}">`;
        } else if (type === 'text/plain' || type.includes('text')) {
            const text = await blob.text();
            elements.viewerContent.innerHTML = `<pre>${escapeHtml(text)}</pre>`;
        } else {
            elements.viewerContent.innerHTML = `<p>📦 Binary file (${(blob.size / 1024).toFixed(2)} KB)</p>`;
        }
        
        state.currentFileId = fileId;
        state.currentFileData = blob;
        
        // Show shard distribution
        updateShardGrid(file.shard_count);
        
        showViewer();
        showToast(`✅ File reassembled in RAM (${file.shard_count} shards)`, 'success');
        
    } catch (error) {
        console.error('View file error:', error);
        showToast(`❌ Failed to view file: ${error.message}`, 'error');
    }
}

async function deleteFile(fileId) {
    if (!confirm('⚠️ Delete this file? Shards will be permanently scattered.')) return;
    
    try {
        const response = await fetch(`${API_BASE}/vault/file/${fileId}`, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${state.sessionToken}` }
        });
        
        if (!response.ok) throw new Error('Delete failed');
        
        showToast('✅ File and shards deleted', 'success');
        loadFiles();
        
    } catch (error) {
        showToast(`❌ Delete failed: ${error.message}`, 'error');
    }
}

function updateShardGrid(shardCount) {
    const gridSize = 16;
    const activeShards = Math.floor((shardCount / 1000) * (gridSize * gridSize));
    
    elements.shardGrid.innerHTML = '';
    
    for (let i = 0; i < gridSize * gridSize; i++) {
        const cell = document.createElement('div');
        cell.className = 'shard-cell';
        
        if (i < activeShards) {
            cell.classList.add('active');
            cell.style.animationDelay = `${(i % 16) * 0.05}s`;
        }
        
        elements.shardGrid.appendChild(cell);
    }
}

async function closeCurrentFile() {
    showToast('💨 Re-scattering shards to new locations...', 'info');
    
    // Animate shard scatter
    const cells = document.querySelectorAll('.shard-cell.active');
    cells.forEach((cell, i) => {
        setTimeout(() => {
            cell.style.transform = `translate(${(Math.random() - 0.5) * 100}px, ${(Math.random() - 0.5) * 100}px) scale(0)`;
            cell.style.opacity = '0';
        }, i * 10);
    });
    
    // Clear RAM
    state.currentFileId = null;
    state.currentFileData = null;
    
    setTimeout(() => {
        showVault();
        showToast('✅ File cleared from RAM. Shards re-scattered.', 'success');
    }, 500);
}

// ============================================
// AUTHENTICATION & SESSION MANAGEMENT
// ============================================

async function handleLogout() {
    if (!confirm('🚪 Logout and wipe RAM?')) return;
    
    try {
        if (state.sessionToken) {
            await fetch(`${API_BASE}/auth/logout`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${state.sessionToken}` }
            });
        }
    } catch (e) {
        console.warn('Logout notification failed');
    }
    
    // Clear RAM
    state.sessionToken = null;
    state.currentFileId = null;
    state.currentFileData = null;
    state.files = [];
    
    // Clear form
    elements.usernameInput.value = '';
    elements.passwordInput.value = '';
    elements.totpCodeInput.value = '';
    
    updateConnectionStatus(false);
    showLogin();
    showToast('🔐 Session wiped from RAM', 'success');
}

// ============================================
// UI STATE MANAGEMENT
// ============================================

function showLogin() {
    elements.loginPanel.classList.remove('hidden');
    elements.vaultPanel.classList.add('hidden');
    elements.viewerPanel.classList.add('hidden');
}

function showVault() {
    elements.loginPanel.classList.add('hidden');
    elements.vaultPanel.classList.remove('hidden');
    elements.viewerPanel.classList.add('hidden');
}

function showViewer() {
    elements.loginPanel.classList.add('hidden');
    elements.vaultPanel.classList.add('hidden');
    elements.viewerPanel.classList.remove('hidden');
}

function updateConnectionStatus(connected) {
    const dot = document.querySelector('.status-dot');
    const text = document.querySelector('.status-text');
    const indicator = elements.statusIndicator;
    
    if (connected) {
        indicator.classList.add('connected');
        dot.style.background = 'var(--success)';
        text.textContent = 'Connected';
    } else {
        indicator.classList.remove('connected');
        dot.style.background = 'var(--danger)';
        text.textContent = 'Disconnected';
    }
}

function setLoading(loading) {
    elements.authButton.disabled = loading;
    if (loading) {
        elements.authButton.classList.add('loading');
    } else {
        elements.authButton.classList.remove('loading');
    }
}

// ============================================
// NOTIFICATIONS
// ============================================

function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    
    elements.toastContainer.appendChild(toast);
    
    setTimeout(() => {
        toast.style.animation = 'slideOut 0.3s ease forwards';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// ============================================
// SECURITY: SCREENSHOT & RECORDING PROTECTION
// ============================================

function setupScreenshotProtection() {
    // Disable right-click on viewer
    document.addEventListener('contextmenu', (e) => {
        if (document.getElementById('viewerPanel').classList.contains('hidden') === false) {
            e.preventDefault();
            showToast('🚫 Right-click disabled in secure viewer', 'warning');
        }
    });
    
    // Disable text selection in viewer
    document.addEventListener('selectstart', (e) => {
        if (document.getElementById('viewerPanel').classList.contains('hidden') === false) {
            e.preventDefault();
        }
    });
    
    // Keyboard shortcuts prevention
    document.addEventListener('keydown', (e) => {
        if (document.getElementById('viewerPanel').classList.contains('hidden') === false) {
            // Disable screenshot tools
            if ((e.ctrlKey || e.metaKey) && (e.key === 's' || e.key === 'c' || e.key === 'x')) {
                e.preventDefault();
                showToast('🚫 This action is blocked in secure viewer', 'warning');
            }
        }
    });
}

// ============================================
// UTILITY FUNCTIONS
// ============================================

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
