# QUICK START GUIDE - Polymorphic Personal Data Vault

## 🚀 Get Started in 3 Minutes

### Prerequisites
- Windows OS
- Python 3.8+ (download from https://www.python.org/downloads/)
- Web browser

---

## Option 1: Fastest - One-Click Run (Recommended)

### Windows Users

**Double-click one of these files in the `nexa` folder:**

1. **`run.bat`** - For Command Prompt users
2. **`run.ps1`** - For PowerShell users

The script will:
- ✓ Check Python installation
- ✓ Create vault directories
- ✓ Install dependencies
- ✓ Start the server

**Expected Output:**
```
✓ Python found: Python 3.x.x
✓ Vault directories ready
✓ Dependencies installed
🚀 Starting Polymorphic Vault Server...

 * Running on http://localhost:5000
```

---

## Option 2: Manual Setup (If One-Click Doesn't Work)

### Step 1: Open Terminal in the `nexa` folder

**PowerShell:**
```powershell
# Navigate to the nexa folder
cd "C:\Users\RISHABH SOMASE\OneDrive\Desktop\nexa"
```

**Command Prompt:**
```cmd
# Navigate to the nexa folder
cd C:\Users\RISHABH SOMASE\OneDrive\Desktop\nexa
```

### Step 2: Install Dependencies

**PowerShell:**
```powershell
pip install -r requirements.txt
```

**Command Prompt:**
```cmd
pip install -r requirements.txt
```

Expected packages:
- flask (web framework)
- flask-cors (cross-origin requests)
- cryptography (encryption)
- numpy (data manipulation)

### Step 3: Run the Server

**PowerShell:**
```powershell
python server.py
```

**Command Prompt:**
```cmd
python server.py
```

### Step 4: Open Frontend in Browser

Copy and paste into your browser:
```
file:///c:/Users/RISHABH%20SOMASE/OneDrive/Desktop/nexa/index.html
```

---

## 🔐 Login to the Vault

### Multi-Factor Authentication (3 Steps)

**Factor 1: Credentials**
- Username: `demo`
- Password: `demo123`

**Factor 2: TOTP**
- Enter any 6-digit number: `123456`
- (Demo mode accepts any 6 digits)

**Factor 3: Context**
- Allow browser location access (optional)
- Adjust heart rate slider to 60-100 BPM
- Watch the "Calm" indicator turn green

Once all factors show green checkmarks ✓, click **"Authenticate"**

---

## 🎬 Try These Features

### 1. Upload a File
- Click the upload zone or drag & drop a file
- Watch it shatter into 100+ encrypted shards
- See shards scatter across different vault locations

### 2. View Secure File
- Click on a file in the list
- File reassembles in RAM from scattered shards
- See "💾 RAM Only" and "⚠️ Volatile Warning" indicators
- Try right-click or screenshot (blocked! 🚫)

### 3. Live Shard Visualization
- Toggle heart rate slider to see shard map update
- Slider at top = high HR, map shows glowing shards
- Slider at bottom = low HR, map shows inactive shards

### 4. Delete & Re-Shatter
- Click "💨 Close & Re-Shatter"
- Watch shards animate away
- File clears from RAM, shards scattered to new locations

### 5. Logout & Wipe
- Click "🚪 Logout & Wipe RAM"
- Session token deleted, all data cleared
- Return to login screen

---

## 📊 What's Happening Behind the Scenes

```
┌─────────────────────────────────────────────────────┐
│                                                     │
│  You upload: secret.jpg (100 KB)                   │
│       ↓                                             │
│  Split into 256 random-sized chunks                │
│       ↓                                             │
│  Encrypt each chunk with AES-128                   │
│       ↓                                             │
│  Scatter across 4 vault locations:                 │
│    • ./vaults/primary/      (64 shards)            │
│    • ./vaults/secondary/    (64 shards)            │
│    • ./vaults/tertiary/     (64 shards)            │
│    • ./vaults/quaternary/   (64 shards)            │
│       ↓                                             │
│  Create encrypted DNA map (shard location index)   │
│       ↓                                             │
│  DNA map stored separately from shards             │
│       ↓                                             │
│  File appears in your vault                        │
│                                                     │
└─────────────────────────────────────────────────────┘

When you VIEW the file:

┌─────────────────────────────────────────────────────┐
│                                                     │
│  Click file → retrieve all 256 shards              │
│       ↓                                             │
│  Decrypt each shard in memory                      │
│       ↓                                             │
│  Reassemble into original file (RAM only!)         │
│       ↓                                             │
│  Display in secure viewer (screenshot protected)   │
│       ↓                                             │
│  Close file → shards deleted, data wiped from RAM  │
│                                                     │
└─────────────────────────────────────────────────────┘
```

---

## 📁 Project Files

```
nexa/
├── index.html              ← Open this in browser
├── styles.css              ← Beautiful dark theme styling
├── app.js                  ← Frontend logic (1000+ lines)
├── server.py               ← Python backend (1000+ lines)
├── requirements.txt        ← Python dependencies
├── run.bat                 ← Windows one-click starter
├── run.ps1                 ← PowerShell one-click starter
├── README.md               ← Full documentation
├── QUICK_START.md          ← This file
└── vaults/                 ← Shard storage (auto-created)
    ├── primary/
    ├── secondary/
    ├── tertiary/
    └── quaternary/
```

---

## 🔧 Troubleshooting

### Server Won't Start

**Error:** "Python not recognized"
```
Solution: Python not in PATH
1. Uninstall Python
2. Reinstall from https://www.python.org/downloads/
3. ✓ CHECK "Add Python to PATH" during install
```

**Error:** "Port 5000 already in use"
```
Solution: Another app using port 5000
1. Open Task Manager
2. Find and close "python.exe"
3. Try again
```

### File Upload Fails

**Error:** "Failed to upload"
```
Solution: Check server terminal for errors
1. Ensure server is still running
2. Check vault directories exist
3. Verify Python dependencies installed correctly
```

### Browser Shows Blank Page

**Error:** "File not found" or white screen
```
Solution: Check file path
1. Right-click index.html → Properties → Copy path
2. Paste into browser address bar
3. Replace backslashes with forward slashes
4. Add file:/// at the beginning
```

### CORS Errors in Console

**Error:** "Access to XMLHttpRequest blocked"
```
Solution: Flask CORS should handle this
1. Ensure server running at http://localhost:5000
2. Check browser console for exact error
3. Try different browser
```

---

## 🌟 Advanced Features (Pro Tips)

### Increase Security with More Shards
Edit `server.py` line ~40:
```python
DEFAULT_SHARD_COUNT = 512  # More shards = more security
```

### Adjust Session Timeout
Edit `server.py` line ~38:
```python
SESSION_TIMEOUT = 7200  # 2 hours instead of 1
```

### Add Cloud Storage Locations
Edit `server.py` line ~47:
```python
SHARD_STORAGE_PATHS = [
    './vaults/primary',
    './vaults/secondary',
    './vaults/tertiary',
    './vaults/quaternary',
    # Add more locations:
    # 'C:\\CloudSync\\vault1',
    # 'D:\\SecureBackup\\vault2',
]
```

### Change Heart Rate Limits
Edit `server.py` line ~41:
```python
HEART_RATE_CALM_MIN = 50  # Lower min
HEART_RATE_CALM_MAX = 110  # Higher max
```

---

## 📚 Understanding the Architecture

### Multi-Factor Authentication Flow

```
Login Attempt
    ↓
[Factor 1] Username & Password
    ✓ Pass → Continue
    ✗ Fail → Access Denied
    ↓
[Factor 2] TOTP (6-digit code)
    ✓ Pass → Continue
    ✗ Fail → Access Denied
    ↓
[Factor 3] Context (Location + Heart Rate)
    ✓ Pass → Continue
    ✗ Fail → Access Denied
    ↓
All Factors Passed ✅
    ↓
Create Session Token
    ↓
Grant Access to Vault
```

### Encryption & Security

- **Algorithm**: Fernet (AES-128-CBC + HMAC-SHA256)
- **Per-Shard**: Each shard encrypted individually
- **DNA Map**: Separate encrypted index of shard locations
- **Key Storage**: Only in RAM during session
- **No Disk Write**: Files never written to disk during viewing

### Data Flow

```
Upload:
User File → Shatter → Encrypt → Distribute → Store on Disk

Retrieve:
Retrieve from Disk → Decrypt → Reassemble → RAM Only → Display

Delete:
Find Shards → Secure Wipe → Random Locations → Re-scatter
```

---

## 🎯 Demo Scenarios

### Test 1: Security is Real
1. Upload a secret document
2. Click to view it
3. Try right-clicking (blocked!)
4. Try Ctrl+C to copy (blocked!)
5. Try to screenshot (alert shown!)
6. Close file - data gone forever

### Test 2: Multi-Factor Protection
1. Try wrong password - rejected
2. Use correct password, wrong TOTP - rejected
3. Use correct password & TOTP, HR too high - rejected
4. Get all 3 factors green - success!

### Test 3: Shard Distribution
1. Upload a text file
2. Open terminal and browse `vaults` folders
3. See .meta files indicating shards there
4. Note: No original file anywhere!
5. Shards are meaningless without DNA map

### Test 4: RAM-Only Volatility
1. Upload file with 1000 bytes
2. View it in vault
3. Do NOT close file
4. Stop server (Ctrl+C)
5. Start server again
6. File still there (stored encrypted on disk but RAM cleared)
7. Retrieve and view again
8. Close file - RAM cleared, shards deleted

---

## 🔐 Security Notes

⚠️ **Important:**

1. **This is educational** - Not production-ready
2. **TOTP in demo** - Accepts any code (use real authenticator in production)
3. **Local storage** - Shards on local disk (use cloud in production)
4. **No HTTPS** - Use HTTPS in production
5. **Session timeout** - 1 hour, then auto-cleanup

---

## 📞 Need Help?

1. **Check README.md** - Complete documentation
2. **Check server terminal** - Error messages there
3. **Check browser console** - F12 → Console tab
4. **Check this guide** - Troubleshooting section above

---

## ✅ You're Ready!

```
🎉 Congratulations! 🎉

Your Polymorphic Personal Data Vault is ready to use.

Next Steps:
1. Run run.bat or run.ps1
2. Upload a file
3. Watch it shatter into encrypted shards
4. View it securely from RAM
5. See it vanish when you close

Enjoy! 🔐
```

---

**Happy Vaulting!**
