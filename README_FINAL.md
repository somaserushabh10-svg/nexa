# 🔐 Polymorphic Personal Data Vault - Production Edition

**A full-stack, enterprise-grade application for secure file storage with encrypted sharding, comprehensive security, and cloud-ready deployment.**

## Overview

This is a **production-ready full-stack application** featuring:

- 🔒 **Security-First**: JWT authentication, bcrypt password hashing, rate limiting, audit logging
- 🗄️ **Database-Backed**: PostgreSQL with SQLAlchemy ORM, 6 normalized models
- 🐳 **Cloud-Ready**: Docker containerization, docker-compose orchestration, Nginx configuration
- 📊 **Data Pipelines**: ETL framework for extraction, transformation, loading, and optimization
- ✅ **Tested**: 30+ unit and integration tests with pytest
- 📱 **Responsive**: Modern web frontend with JWT authentication
- 🚀 **Deployable**: Bash/Batch automation scripts, systemd service configuration

---

## Quick Start (30 seconds)

### Docker (Recommended)

```bash
# 1. Clone repository
cd your-project

# 2. Configure
cp .env.example .env
# Edit .env with your secrets

# 3. Deploy
docker-compose up -d

# 4. Initialize
docker-compose exec web python db_init.py init

# 5. Access
# Frontend: http://localhost
# API Health: http://localhost/api/health
```

### Traditional Linux/Mac

```bash
./deploy.sh prod
```

### Windows

```bash
deploy.bat
```

---

## System Architecture

```
┌─────────────────────────────────────────┐
│          Web Browser / Client            │
└──────────────────┬──────────────────────┘
                   │ HTTPS
┌──────────────────▼──────────────────────┐
│  Nginx (Reverse Proxy, SSL/TLS)         │
│  - Rate Limiting Zones                   │
│  - Security Headers (CSP, X-Frame-Opts) │
│  - Gzip Compression                     │
└──────────────────┬──────────────────────┘
                   │ HTTP
┌──────────────────▼──────────────────────┐
│  Flask Application (Gunicorn)            │
│  - JWT Authentication                    │
│  - File Shattering (256 fragments)      │
│  - Rate Limiting Enforcement             │
│  - Audit Logging                        │
└──────────────────┬──────────────────────┘
           ┌───────┴────────┬───────────┐
           │                │           │
      ┌────▼────┐      ┌────▼────┐    ┌▼────────┐
      │PostgreSQL│      │ Redis   │    │ Vault   │
      │ Database │      │ Cache   │    │ Shards  │
      └──────────┘      └─────────┘    └─────────┘
```

---

## Core Features

### 🔐 Security

- **Authentication**: JWT tokens with 24-hour expiry
- **Password**: Bcrypt hashing (12 rounds) with constant-time comparison
- **Rate Limiting**: 10 req/s API, 5 req/m login endpoint
- **Encryption**: Fernet (AES-128) per shard, end-to-end
- **Audit Trail**: All operations logged with timestamp, IP, user agent
- **CORS**: Origin validation, CSRF headers
- **SSL/TLS**: Support for 1.2/1.3

### 📁 File Management

- **Sharding**: 256 encrypted fragments per file
- **Distribution**: 4 vault directories (primary, secondary, tertiary, quaternary)
- **DNA Maps**: Encrypted shard location registry
- **Volatile Assembly**: RAM-only reassembly, never persisted to disk
- **Deletion**: Secure overwrite before removal

### 🗄️ Database

**Models** (6 total):
- `User` - User accounts with email, password history
- `Session` - Active login sessions with device tracking
- `VaultFile` - File metadata (name, size, hash, created/modified)
- `FileShard` - Encrypted file fragments with locations
- `AccessLog` - User activity tracking for compliance
- `AuditLog` - System events (login, file operations, config changes)

**Features**:
- Foreign key relationships with CASCADE deletes
- 10+ performance indexes on lookup columns
- Support for PostgreSQL (production) and SQLite (development)
- Decimal/GUID types for data integrity

### 📊 Data Pipelines (ETL)

**Extract**:
```bash
python etl_pipeline.py extract --type files --format csv
```

**Transform**:
```bash
python etl_pipeline.py transform --type statistics --output stats.json
```

**Load**:
```bash
python etl_pipeline.py load --file users.csv
```

**Optimize**:
```bash
python etl_pipeline.py optimize  # Rebalance shards, cleanup orphans
```

**Report**:
```bash
python etl_pipeline.py report --output system_report.json
```

### 🧪 Testing

```bash
# Run all tests
pytest test_app.py -v

# Run specific test class
pytest test_app.py::TestAuthentication -v

# Run with coverage
pytest test_app.py --cov=app_production --cov-report=html
```

**Coverage**:
- ✅ Authentication (register, login, logout)
- ✅ Vault operations (upload, list, delete)
- ✅ Security (unauthorized access, rate limiting)
- ✅ Profile management
- ✅ Statistics endpoint
- ✅ Health checks

---

## API Endpoints

### Authentication (`/api/auth`)

```
POST /api/auth/register
  Body: { username, email, password }
  Response: { user_id, token }

POST /api/auth/login
  Body: { username, password, device_info }
  Response: { token, expires_in }

POST /api/auth/logout
  Headers: Authorization: Bearer <token>
  Response: { message: "Logged out" }
```

### Vault Operations (`/api/vault`)

```
POST /api/vault/upload
  Body: multipart/form-data { file }
  Headers: Authorization: Bearer <token>
  Response: { file_id, name, size, created_at }

GET /api/vault/files
  Headers: Authorization: Bearer <token>
  Response: [{ file_id, name, size, created_at, modified_at }, ...]

GET /api/vault/file/{file_id}
  Headers: Authorization: Bearer <token>
  Response: file (binary) + Content-Disposition: attachment

DELETE /api/vault/file/{file_id}
  Headers: Authorization: Bearer <token>
  Response: { message: "File deleted securely" }
```

### User Profile (`/api/user`)

```
GET /api/user/profile
  Headers: Authorization: Bearer <token>
  Response: { username, email, created_at, files_count }

PUT /api/user/profile
  Body: { email, full_name, bio }
  Headers: Authorization: Bearer <token>
  Response: { success: true }
```

### Analytics (`/api/stats`)

```
GET /api/stats
  Headers: Authorization: Bearer <token>
  Response: {
    total_files: 42,
    total_storage: "2.5GB",
    recent_access: "2024-01-15T10:30:00Z",
    file_types: { pdf: 10, doc: 5, ... }
  }
```

### System (`/api`)

```
GET /api/health
  Response: { status: "online", uptime: 12345, version: "1.0.0" }
```

---

## Configuration

### Environment Variables (.env)

```bash
# Flask
FLASK_ENV=production
FLASK_DEBUG=False
SECRET_KEY=your-32-character-secret-key-here

# Database
DATABASE_URL=postgresql://vault_prod:password@localhost:5432/vault_prod

# JWT
JWT_SECRET_KEY=your-jwt-secret-key-change-this
JWT_ACCESS_TOKEN_EXPIRES=86400  # 24 hours

# Security
BCRYPT_LOG_ROUNDS=12
MAX_CONTENT_LENGTH=52428800  # 50MB max upload
ENVIRONMENT=production

# Rate Limiting
RATELIMIT_STORAGE_URL=redis://localhost:6379

# Vault Configuration
VAULT_STORAGE_PATHS=./vaults/primary,./vaults/secondary,./vaults/tertiary,./vaults/quaternary
SHARD_COUNT=256

# Optional: AWS S3 (for cloud storage)
# AWS_ACCESS_KEY_ID=your_key_id
# AWS_SECRET_ACCESS_KEY=your_secret_key
# AWS_S3_BUCKET=vault-backups
```

---

## Deployment Options

### 1. Docker (Recommended for Production)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f web

# Initialize database
docker-compose exec web python db_init.py init

# Stop services
docker-compose down
```

**Services Started**:
- PostgreSQL 15 (port 5432)
- Redis 7 (port 6379)
- Flask App (port 5000, proxied by Nginx)
- Nginx (ports 80, 443)

### 2. Traditional Linux with Systemd

```bash
# 1. Run deployment script
sudo bash ./deploy.sh prod

# 2. Configure environment
sudo nano /opt/vault/.env

# 3. Start service
sudo systemctl start vault

# 4. View logs
sudo journalctl -u vault -f
```

### 3. Windows

```bash
# Run batch deployment script
deploy.bat

# Follow interactive prompts for paths and configuration
```

---

## File Structure

```
project-root/
│
├── app_production.py          # Flask backend (900 lines)
├── db_init.py                 # Database management CLI
├── etl_pipeline.py            # Data pipeline framework
├── test_app.py                # Pytest test suite (30+ tests)
│
├── frontend_production.js      # Frontend logic (300 lines)
├── index.html                 # Web UI (500 lines)
├── styles.css                 # Styling
│
├── requirements_production.txt # Python dependencies
├── .env.example               # Configuration template
│
├── Dockerfile                 # Docker image definition
├── docker-compose.yml         # Container orchestration
├── nginx.conf                 # Reverse proxy configuration
│
├── deploy.sh                  # Linux/Mac deployment
├── deploy.bat                 # Windows deployment
│
├── DEPLOYMENT_GUIDE.md        # Full deployment guide (600+ lines)
├── PRODUCTION_SETUP.md        # Production setup reference
├── QUICK_DEPLOY.md            # Quick start guide
├── .instructions.md           # Project summary
│
└── vaults/                    # File storage (auto-created)
    ├── primary/
    ├── secondary/
    ├── tertiary/
    └── quaternary/
```

---

## Monitoring & Maintenance

### Application Logs

```bash
# Docker
docker-compose logs -f web

# Systemd
sudo journalctl -u vault -f

# File
tail -f /var/log/vault/error.log
```

### Database Maintenance

```bash
# Create backup
python db_init.py backup

# Check database health
python db_init.py check

# Run migrations
python db_init.py migrate
```

### Disk Space

```bash
# Monitor shard storage
du -sh /opt/vault/vaults/

# Find large files
find /opt/vault/vaults -size +100M

# Cleanup old shards
python etl_pipeline.py optimize
```

---

## Security Best Practices

✅ Always use HTTPS in production  
✅ Rotate JWT_SECRET_KEY and DATABASE_URL  
✅ Enable firewall (ports 22, 80, 443 only)  
✅ Disable root SSH login  
✅ Use strong database passwords  
✅ Enable automatic backups  
✅ Monitor audit logs regularly  
✅ Update dependencies regularly  
✅ Use SSL certificates from trusted CAs  
✅ Configure rate limiting appropriately

---

## Troubleshooting

### Application Won't Start

```bash
# Check logs
docker-compose logs web
# or
sudo journalctl -u vault -f

# Check database connection
docker-compose exec web python -c "from app_production import app; print('OK')"

# Check port availability
lsof -i :5000
```

### Database Connection Issues

```bash
# Test connection
psql postgresql://vault_prod:password@localhost:5432/vault_prod

# Check if PostgreSQL is running
sudo systemctl status postgresql

# View PostgreSQL logs
sudo tail -f /var/log/postgresql/postgresql.log
```

### High Memory Usage

```bash
# Check memory
docker-compose exec web free -m

# Reduce Gunicorn workers (edit docker-compose.yml)
command: gunicorn --workers 2 app_production:app

# Restart
docker-compose restart web
```

### File Upload Failures

```bash
# Check permissions
ls -la vaults/primary/

# Check disk space
df -h

# Ensure directories exist
mkdir -p vaults/{primary,secondary,tertiary,quaternary}
```

---

## Performance Optimization

### Scaling Horizontally

```yaml
# docker-compose.yml - multiple app instances
services:
  app1:
    build: .
  app2:
    build: .
  app3:
    build: .
```

### Database Optimization

```sql
-- Add indexes
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_vaultfiles_userid ON vault_files(user_id);

-- Analyze query performance
EXPLAIN ANALYZE SELECT * FROM audit_logs WHERE created_at > NOW() - INTERVAL 7 DAY;
```

### Caching With Redis

```python
# Already configured for rate limiting
# Can extend for session caching and query results
from flask_caching import Cache

cache = Cache(app, config={'CACHE_TYPE': 'redis'})

@app.route('/api/stats')
@cache.cached(timeout=3600)
def get_stats():
    ...
```

---

## Documentation

| File | Purpose |
|------|---------|
| `DEPLOYMENT_GUIDE.md` | Complete deployment guide (600+ lines) |
| `PRODUCTION_SETUP.md` | Production configuration reference |
| `QUICK_DEPLOY.md` | 30-second Docker quick start |
| `.instructions.md` | Project completion summary |
| `README.md` | This file |

---

## Support & Contributing

### Getting Help

1. Check `DEPLOYMENT_GUIDE.md` for common issues
2. Review logs: `docker-compose logs` or `journalctl -u vault`
3. Test API: `pytest test_app.py -v`
4. Check database: `python db_init.py check`

### Extending the Application

- **New API Endpoint**: Add route in `app_production.py` under `api` blueprint
- **Database Migration**: Use `db_init.py migrate` command
- **New ETL Operation**: Add to `etl_pipeline.py` with Click CLI
- **Frontend Feature**: Update `frontend_production.js` and `index.html`

---

## Roadmap

**Phase 1** ✅ **Complete**
- Basic file vault with sharding
- User authentication
- Database persistence

**Phase 2** ✅ **Complete**
- Production hardening (JWT, bcrypt, rate limiting)
- Docker containerization
- Deployment automation

**Phase 3** ✅ **Complete**
- ETL data pipelines
- Comprehensive testing
- Production documentation

**Phase 4** (Future)
- API documentation (Swagger/OpenAPI)
- Two-factor authentication
- Email notifications
- S3 integration for cloud storage
- Monitoring dashboard (Prometheus/Grafana)

---

## License

This project is provided as-is for educational and commercial use.

---

## Status

✅ **PRODUCTION READY**

All components are implemented, tested, and ready for deployment to production servers.

---

**Ready to deploy! 🚀**

For questions or issues, refer to the documentation files or check the code comments in `app_production.py`.

---

*Built with ❤️ for secure, scalable file storage*
