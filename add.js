/**
 * Polymorphic Vault - Frontend Application
 */

const API_BASE = '[localhost](http://localhost:5000/api)';

// State
const state = {
    sessionToken: null,
    currentFileId: null,
    files: []
};

// DOM Elements
const elements = {
    loginPanel: document.getElementById('loginPanel'),
    vaultPanel: document.getElementById('vaultPanel'),
    viewerPanel: document.getElementById('viewerPanel'),
    loginForm: document.getElementById('loginForm'),
    statusIndicator: document.getElementById('statusIndicator'),
    uploadZone: document.getElementById('uploadZone'),
    fileInput: document.getElementById('fileInput'),
    shatterProgress: document.getElementById('shatterProgress'),
    progressFill: document.getElementById('progressFill'),
    shardViz: document.getElementById('shardViz'),
    filesContainer: document.getElementById('filesContainer'),
    viewerContent: document.getElementById('viewerContent'),
    shardGrid: document.getElementById('shardGrid'),
    heartRate: document.getElementById('heartRate'),
    heartRateValue: document.getElementById('heartRateValue'),
    toastContainer: document.getElementById('toastContainer'),
    particleField: document.getElementById('particleField')
};

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initParticles();
    initEventListeners();
    initHeartRateSimulator();
    updateLocationStatus();
});

// Particle Background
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

// Event Listeners
function initEventListeners() {
    // Login Form
    elements.loginForm.addEventListener('submit', handleLogin);
    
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

// Heart Rate Simulator
function initHeartRateSimulator() {
    elements.heartRate.addEventListener('input', (e) => {
        const value = e.target.value;
        elements.heartRateValue.textContent = `${value} BPM`;
        elements.heartRateValue.className = value > 100 ? 'elevated' : '';
    });
}

// Location Status
async function updateLocationStatus() {
    const locationStatus = document.getElementById('locationStatus');
    
    if ('geolocation' in navigator) {
        try {
            const position = await new Promise((resolve, reject) => {
                navigator.geolocation.getCurrentPosition(resolve, reject, {
                    timeout: 5000
                });
            });
            locationStatus.textContent = `${position.coords.latitude.toFixed(2)}°, ${position.coords.longitude.toFixed(2)}°`;
            locationStatus.style.color = 'var(--success)';
        } catch {
            locationStatus.textContent = 'Location unavailable (allowed for demo)';
            locationStatus.style.color = 'var(--warning)';
        }
    } else {
        locationStatus.textContent = 'Not supported';
        locationStatus.style.color = 'var(--danger)';
    }
}

// Authentication
async function handleLogin(e) {
    e.preventDefault();
    
    const authButton = document.getElementById('authButton');
    authButton.classList.add('loading');
    authButton.disabled = true;
    
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    const totpCode = document.getElementById('totpCode').value || '000000';
    const heartRate = parseInt(elements.heartRate.value);
    
    // Get location if available
    let location = null;
    try {
        const position = await new Promise((resolve, reject) => {
            navigator.geolocation.getCurrentPosition(resolve, reject, { timeout: 3000 });
        });
        location = {
            lat: position.coords.latitude,
            lon: position.coords.longitude
        };
    } catch {
        // Location not required for demo
    }
    
    try {
        const response = await fetch(`${API_BASE}/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                username,
                password,
                totp_code: totpCode,
                location,
                heart_rate: heartRate
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            state.sessionToken = data.session_token;
            
            // Update factor statuses
            document.getElementById('factor1Status').textContent = '✓ Verified';
            document.getElementById('factor1Status').classList.add('verified');
            document.getElementById('factor2Status').textContent = '✓ Verified';
            document.getElementById('factor2Status').classList.add('verified');
            document.getElementById('factor3Status').textContent = '✓ Verified';
            document.getElementById('factor3Status').classList.add('verified');
            
            // Update connection status
            elements.statusIndicator.classList.add('connected');
            elements.statusIndicator.querySelector('.status-text').textContent = 'Authenticated';
            
            showToast('Authentication successful', 'success');
            
            setTimeout(() => {
                showVault();
                loadFiles();
            }, 500);
        } else {
            showToast(data.message || 'Authentication failed', 'error');
        }
    } catch (error) {
        showToast('Connection error', 'error');
        console.error(error);
    }
    
    authButton.classList.remove('loading');
    authButton.disabled = false;
}

async function handleLogout() {
    try {
        await fetch(`${API_BASE}/logout`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${state.sessionToken}`
            }
        });
    } catch {
        // Continue with local logout
    }
    
    state.sessionToken = null;
    state.currentFileId = null;
    state.files = [];
    
    elements.statusIndicator.classList.remove('connected');
    elements.statusIndicator.querySelector('.status-text').textContent = 'Disconnected';
    
    // Reset factor statuses
    ['factor1Status', 'factor2Status', 'factor3Status'].forEach(id => {
        const el = document.getElementById(id);
        el.textContent = 'Pending';
        el.classList.remove('verified');
    });
    
    showLogin();
    showToast('Logged out - All data wiped from RAM', 'info');
}

// File Operations
function handleDragOver(e) {
    e.preventDefault();
    elements.uploadZone.classList.add('dragover');
}

function handleDragLeave(e) {
    e.preventDefault();
    elements.uploadZone.classList.remove('dragover');
}

function handleDrop(e) {
    e.preventDefault();
    elements.uploadZone.classList.remove('dragover');
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        uploadFile(files[0]);
    }
}

function handleFileSelect(e) {
    if (e.target.files.length > 0) {
        uploadFile(e.target.files[0]);
    }
}

async function uploadFile(file) {
    elements.uploadZone.classList.add('hidden');
    elements.shatterProgress.classList.remove('hidden');
    elements.shardViz.innerHTML = '';
    
    const formData = new FormData();
    formData.append('file', file);
    
    // Simulate shattering animation
    const estimatedShards = Math.max(16, Math.ceil(file.size / 1024));
    let progress = 0;
    
    const progressInterval = setInterval(() => {
        progress += 5;
        elements.progressFill.style.width = `${Math.min(progress, 95)}%`;
        
        if (progress % 10 === 0) {
            const shard = document.createElement('div');
            shard.className = 'viz-shard';
            shard.style.animationDelay = `${Math.random() * 0.3}s`;
            elements.shardViz.appendChild(shard);
        }
    }, 100);
    
    try {
        const response = await fetch(`${API_BASE}/upload`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${state.sessionToken}`
            },
            body: formData
        });
        
        const data = await response.json();
        
        clearInterval(progressInterval);
        elements.progressFill.style.width = '100%';
        
        // Add remaining shards
        for (let i = elements.shardViz.children.length; i < estimatedShards; i++) {
            const shard = document.createElement('div');
            shard.className = 'viz-shard';
            shard.style.animationDelay = `${i * 0.02}s`;
            elements.shardViz.appendChild(shard);
        }
        
        if (data.success) {
            showToast(`File shattered into ${estimatedShards} encrypted shards`, 'success');
            
            setTimeout(() => {
                elements.uploadZone.classList.remove('hidden');
                elements.shatterProgress.classList.add('hidden');
                loadFiles();
            }, 1500);
        } else {
            showToast(data.message || 'Upload failed', 'error');
            elements.uploadZone.classList.remove('hidden');
            elements.shatterProgress.classList.add('hidden');
        }
    } catch (error) {
        clearInterval(progressInterval);
        showToast('Upload error', 'error');
        elements.uploadZone.classList.remove('hidden');
        elements.shatterProgress.classList.add('hidden');
        console.error(error);
    }
}

async function loadFiles() {
    try {
        const response = await fetch(`${API_BASE}/files`, {
            headers: {
                'Authorization': `Bearer ${state.sessionToken}`
            }
        });
        
        const data = await response.json();
        
        if (data.success) {
            state.files = data.files;
            renderFiles();
        }
    } catch (error) {
        showToast('Failed to load files', 'error');
        console.error(error);
    }
}

function renderFiles() {
    if (state.files.length === 0) {
        elements.filesContainer.innerHTML = `
            <div class="no-files">
                <p>No files in vault</p>
                <p style="font-size: 0.85rem; margin-top: 5px;">Upload a file to shatter it into secure storage</p>
            </div>
        `;
        return;
    }
    
    elements.filesContainer.innerHTML = state.files.map(file => `
        <div class="file-item" data-id="${file.file_id}">
            <span class="file-icon">${getFileIcon(file.filename)}</span>
            <div class="file-info">
                <div class="file-name">${file.filename}</div>
                <div class="file-meta">${formatSize(file.size)} • ${formatDate(file.created)}</div>
            </div>
            <div class="file-shards">
                <span>🔷</span>
                <span>${file.shards} shards</span>
            </div>
            <div class="file-actions">
                <button class="action-btn view-btn" onclick="viewFile('${file.file_id}')">👁️ View</button>
                <button class="action-btn delete" onclick="deleteFile('${file.file_id}')">🗑️</button>
            </div>
        </div>
    `).join('');
}

async function viewFile(fileId) {
    showToast('Reassembling file in RAM...', 'info');
    
    try {
        const response = await fetch(`${API_BASE}/retrieve/${fileId}`, {
            headers: {
                'Authorization': `Bearer ${state.sessionToken}`
            }
        });
        
        const data = await response.json();
        
        if (data.success) {
            state.currentFileId = fileId;
            
            // Decode and display content
            const binaryData = atob(data.data);
            const bytes = new Uint8Array(binaryData.length);
            for (let i = 0; i < binaryData.length; i++) {
                bytes[i] = binaryData.charCodeAt(i);
            }
            
            displayContent(data.filename, bytes);
            showViewer();
            loadShardMap(fileId);
            
            showToast('File assembled in volatile RAM', 'success');
        } else {
            showToast(data.message || 'Failed to retrieve file', 'error');
        }
    } catch (error) {
        showToast('Retrieval error', 'error');
        console.error(error);
    }
}

function displayContent(filename, bytes) {
    const ext = filename.split('.').pop().toLowerCase();
    const blob = new Blob([bytes]);
    
    if (['jpg', 'jpeg', 'png', 'gif', 'webp'].includes(ext)) {
        const url = URL.createObjectURL(blob);
        elements.viewerContent.innerHTML = `<img src="${url}" alt="${filename}" oncontextmenu="return false;">`;
    } else if (['txt', 'md', 'json', 'js', 'py', 'css', 'html'].includes(ext)) {
        const text = new TextDecoder().decode(bytes);
        elements.viewerContent.innerHTML = `<pre>${escapeHtml(text)}</pre>`;
    } else {
        elements.viewerContent.innerHTML = `
            <div style="text-align: center;">
                <p style="font-size: 3rem; margin-bottom: 20px;">📄</p>
                <p><strong>${filename}</strong></p>
                <p style="color: var(--text-muted); margin-top: 10px;">${formatSize(bytes.length)}</p>
                <p style="color: var(--accent-primary); margin-top: 20px;">File assembled in RAM</p>
            </div>
        `;
    }
}

async function loadShardMap(fileId) {
    try {
        const response = await fetch(`${API_BASE}/demo/shards/${fileId}`, {
            headers: {
                'Authorization': `Bearer ${state.sessionToken}`
            }
        });
        
        const data = await response.json();
        
        if (data.success) {
            renderShardGrid(data.shards);
        }
    } catch (error) {
        console.error('Failed to load shard map:', error);
    }
}

function renderShardGrid(shards) {
    // Create 16x8 grid (128 cells for buckets)
    const cells = [];
    for (let i = 0; i < 128; i++) {
        cells.push({ active: false });
    }
    
    // Mark cells with shards
    shards.forEach(shard => {
        const bucketNum = parseInt(shard.bucket.replace('bucket_', ''), 16);
        const cellIndex = bucketNum * 8 + (shard.index % 8);
        if (cellIndex < cells.length) {
            cells[cellIndex].active = true;
        }
    });
    
    elements.shardGrid.innerHTML = cells.map((cell, i) => `
        <div class="shard-cell ${cell.active ? 'active' : ''}" 
             style="animation-delay: ${i * 0.02}s"></div>
    `).join('');
}

async function closeCurrentFile() {
    if (!state.currentFileId) return;
    
    showToast('Wiping from RAM and rotating shards...', 'info');
    
    try {
        const response = await fetch(`${API_BASE}/close/${state.currentFileId}`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${state.sessionToken}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ rotate: true })
        });
        
        const data = await response.json();
        
        if (data.success) {
            showToast('File wiped and shards relocated', 'success');
        }
    } catch (error) {
        console.error(error);
    }
    
    state.currentFileId = null;
    elements.viewerContent.innerHTML = '';
    showVault();
}

async function deleteFile(fileId) {
    if (!confirm('Permanently delete this file? All shards will be securely wiped.')) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/delete/${fileId}`, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${state.sessionToken}`
            }
        });
        
        const data = await response.json();
        
        if (data.success) {
            showToast('File securely deleted', 'success');
            loadFiles();
        } else {
            showToast(data.message || 'Delete failed', 'error');
        }
    } catch (error) {
        showToast('Delete error', 'error');
        console.error(error);
    }
}

// Panel Navigation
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

// Utilities
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    
    const icons = { success: '✓', error: '✗', info: 'ℹ' };
    toast.innerHTML = `
        <span style="font-size: 1.2rem;">${icons[type]}</span>
        <span>${message}</span>
    `;
    
    elements.toastContainer.appendChild(toast);
    
    setTimeout(() => {
        toast.style.animation = 'slideIn 0.3s ease reverse forwards';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

function formatSize(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatDate(isoString) {
    const date = new Date(isoString);
    return date.toLocaleDateString(undefined, {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function getFileIcon(filename) {
    const ext = filename.split('.').pop().toLowerCase();
    const icons = {
        jpg: '🖼️', jpeg: '🖼️', png: '🖼️', gif: '🖼️', webp: '🖼️',
        pdf: '📕', doc: '📘', docx: '📘', txt: '📄',
        mp3: '🎵', wav: '🎵', mp4: '🎬', mov: '🎬',
        zip: '📦', rar: '📦', js: '📜', py: '🐍', json: '📋'
    };
    return icons[ext] || '📄';
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Make functions globally available
window.viewFile = viewFile;
window.deleteFile = deleteFile;
