# 🔐 PRODUCTION SETUP GUIDE - Polymorphic Personal Data Vault

## Overview

This guide covers everything needed to deploy Polymorphic Vault to production. The application is now a **full-stack production-ready system** with:

- ✅ PostgreSQL database with ORM
- ✅ JWT authentication & bcrypt hashing
- ✅ Docker containerization
- ✅ Nginx reverse proxy with SSL
- ✅ Comprehensive logging & monitoring
- ✅ ETL pipelines for data management
- ✅ Rate limiting & security headers
- ✅ Backup & recovery procedures

---

## Architecture

```
                    Users
                      ↓
                   [Nginx]
                   (SSL/TLS)
                      ↓
        ┌─────────────┴──────────────┐
        ↓                            ↓
    [App Instance 1]        [App Instance N]
    (Flask + Gunicorn)       (Flask + Gunicorn)
        ↓                            ↓
        └─────────────┬──────────────┘
                      ↓
    ┌─────────────────┼─────────────────┐
    ↓                 ↓                 ↓
[PostgreSQL]      [Redis]        [File Storage]
(Database)      (Caching)        (Shards)
    ↓                 ↓                 ↓
[Backups]      [Rate Limit]    [Vault Dirs]
                                primary/
                                secondary/
                                tertiary/
                                quaternary/
```

---

## System Requirements (Production)

### Hardware

- **CPU**: 4+ cores recommended
- **RAM**: 8GB minimum (16GB recommended)
- **Storage**: 100GB+ for shards and backups
- **Network**: Dedicated IP, 1Gbps connection

### Software

- **OS**: Ubuntu 20.04 LTS, CentOS 8, or similar
- **Python**: 3.11+
- **PostgreSQL**: 14+
- **Redis**: 6+ (for rate limiting)
- **Nginx**: 1.19+
- **Docker**: 20.10+ (if using containers)

---

## Installation Steps

### 1. Initial Server Setup

```bash
# Update system
sudo apt-get update && sudo apt-get upgrade -y

# Install dependencies
sudo apt-get install -y \
    python3.11 \
    python3.11-dev \
    python3.11-venv \
    postgresql \
    postgresql-contrib \
    redis-server \
    nginx \
    git \
    curl \
    wget \
    certbot \
    python3-certbot-nginx

# Create vault user
sudo useradd -m -s /bin/bash -d /home/vault vault
```

### 2. Setup Application

```bash
# Clone application
cd /opt
sudo git clone <your-repo> vault
sudo chown -R vault:vault vault
cd vault

# Setup Python environment
sudo -u vault python3.11 -m venv venv
sudo -u vault venv/bin/pip install -r requirements_production.txt

# Copy and configure .env
sudo -u vault cp .env.example .env
sudo nano ..env  # Edit with production values
```

### 3. Database Setup

```bash
# Create database user and database
sudo -u postgres psql << EOF
CREATE USER vault_prod WITH PASSWORD 'secure_password_here';
CREATE DATABASE vault_prod OWNER vault_prod;
GRANT ALL PRIVILEGES ON DATABASE vault_prod TO vault_prod;
\c vault_prod
CREATE EXTENSION IF NOT EXISTS uuid-ossp;
EOF

# Initialize schema
sudo -u vault venv/bin/python db_init.py init
```

### 4. Application Service

Create `/etc/systemd/system/vault.service`:

```ini
[Unit]
Description=Polymorphic Vault API Server
After=network.target postgresql.service redis-server.service

[Service]
Type=notify
User=vault
Group=vault
WorkingDirectory=/opt/vault
Environment="PATH=/opt/vault/venv/bin"
EnvironmentFile=/opt/vault/.env
ExecStart=/opt/vault/venv/bin/gunicorn \
    --bind unix:/run/vault.sock \
    --workers 4 \
    --timeout 120 \
    --access-logfile /var/log/vault/access.log \
    --error-logfile /var/log/vault/error.log \
    app_production:app

ExecReload=/bin/kill -s HUP $MAINPID
KillMode=mixed
KillSignal=SIGTERM
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable vault
sudo systemctl start vault
```

### 5. Nginx Configuration

Create `/etc/nginx/sites-available/vault`:

```nginx
# HTTP redirect to HTTPS
server {
    listen 80;
    server_name yourdomain.com;
    return 301 https://$server_name$request_uri;
}

# HTTPS
server {
    listen 443 ssl http2;
    server_name yourdomain.com;

    # SSL Certificates
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;

    # API proxy
    location /api/ {
        proxy_pass http://unix:/run/vault.sock;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Frontend
    location / {
        root /var/www/vault;
        try_files $uri $uri/ /index.html;
    }
}
```

Enable site:

```bash
sudo ln -s /etc/nginx/sites-available/vault /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### 6. SSL Certificate

```bash
# Get certificate from Let's Encrypt
sudo certbot certonly --nginx -d yourdomain.com

# Auto-renewal
sudo systemctl enable certbot.timer
```

---

## Configuration Reference

### Environment Variables (.env)

```bash
# Flask
FLASK_ENV=production
FLASK_DEBUG=False
SECRET_KEY=your-secret-key-32-chars-minimum

# Database
DATABASE_URL=postgresql://vault_prod:password@localhost:5432/vault_prod

# JWT
JWT_SECRET_KEY=your-jwt-secret-key-change-this

# Vault
SHARD_COUNT=256
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587

# Rate Limiting
RATELIMIT_STORAGE_URL=redis://localhost:6379

# Monitoring
LOG_LEVEL=INFO
```

### Database Connection Pooling

Edit `app_production.py`:

```python
SQLALCHEMY_ENGINE_OPTIONS = {
    'pool_size': 20,
    'pool_recycle': 3600,
    'pool_pre_ping': True,
}
```

---

## Deployment Verification

### Test API Endpoints

```bash
# Health check
curl https://yourdomain.com/api/health

# Register user
curl -X POST https://yourdomain.com/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","email":"test@vault.local","password":"password123"}'

# Login
curl -X POST https://yourdomain.com/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"password123","device_info":"curl"}'
```

### Monitor Services

```bash
# Check application
sudo systemctl status vault
sudo journalctl -u vault -f

# Check Nginx
sudo systemctl status nginx
sudo nginx -t

# Check PostgreSQL
sudo -u postgres psql -d vault_prod -c "SELECT NOW();"

# Check Redis
redis-cli ping
```

---

## Backup & Recovery

### Automated Daily Backup

Create `/opt/vault/backup.sh`:

```bash
#!/bin/bash

BACKUP_DIR="/backups/vault"
DATE=$(date +%Y%m%d_%H%M%S)
DB_BACKUP="$BACKUP_DIR/vault_db_$DATE.sql.gz"
SHARD_BACKUP="$BACKUP_DIR/vault_shards_$DATE.tar.gz"

# Database backup
pg_dump -U vault_prod vault_prod | gzip > "$DB_BACKUP"

# Shards backup
tar czf "$SHARD_BACKUP" /opt/vault/vaults/

# Upload to S3 (optional)
aws s3 cp "$BACKUP_DIR/" s3://vault-backups/ --recursive

# Keep only last 30 days
find "$BACKUP_DIR" -mtime +30 -delete
```

Add to crontab:

```bash
0 2 * * * /opt/vault/backup.sh
```

### Restore from Backup

```bash
# Restore database
gunzip < /backups/vault/vault_db_20240101_020000.sql.gz | psql -U vault_prod vault_prod

# Restore shards
tar xzf /backups/vault/vault_shards_20240101_020000.tar.gz -C /
```

---

## Monitoring & Maintenance

### Application Metrics

```bash
# Monitor logs
sudo tail -f /var/log/vault/error.log

# Count requests
sudo grep "GET\|POST\|DELETE" /var/log/vault/access.log | wc -l

# Check file counts
find /opt/vault/vaults -type f | wc -l
```

### Database Maintenance

```sql
-- Weekly maintenance
VACUUM ANALYZE;

-- Check table sizes
SELECT 
  schemaname, 
  tablename, 
  pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) 
FROM pg_tables 
WHERE schemaname='public';

-- Check slow queries
SELECT 
  query, 
  calls, 
  mean_time 
FROM pg_stat_statements 
ORDER BY mean_time DESC LIMIT 5;
```

### Cleanup Old Data

```bash
# Remove access logs older than 90 days
python etl_pipeline.py archive --days 90

# Cleanup orphaned shards
python etl_pipeline.py optimize
```

---

## Scaling for Growth

### Horizontal Scaling

Setup multiple app instances with load balancer:

```nginx
upstream vault_backend {
    server app1.internal:5000;
    server app2.internal:5000;
    server app3.internal:5000;
}

server {
    location /api {
        proxy_pass http://vault_backend;
        proxy_next_upstream error timeout invalid_header http_500 http_502;
    }
}
```

### Cloud Storage Integration

For large-scale deployments:

```python
# AWS S3 integration
import boto3

s3 = boto3.client('s3')

# Upload shard to S3
s3.put_object(
    Bucket='vault-shards',
    Key=f'shard_{uuid}',
    Body=shard_data
)
```

### Performance Tuning

```ini
# PostgreSQL tuning
max_connections = 200
shared_buffers = 256MB
effective_cache_size = 2GB
work_mem = 16MB
maintenance_work_mem = 64MB
random_page_cost = 1.1
```

---

## Security Hardening

### Firewall Rules

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp     # SSH
sudo ufw allow 80/tcp     # HTTP
sudo ufw allow 443/tcp    # HTTPS
sudo ufw enable
```

### SSH Hardening

Edit `/etc/ssh/sshd_config`:

```
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
X11Forwarding no
MaxAuthTries 3
```

### Application Security

- ✅ Django's CSRF protection enabled
- ✅ Rate limiting on auth endpoints
- ✅ SQL injection prevention (SQLAlchemy ORM)
- ✅ XSS protection via CSP headers
- ✅ SQL injection protected
- ✅ Secure password hashing (bcrypt)

---

## Troubleshooting

### 503 Service Unavailable

```bash
# Check application status
sudo systemctl status vault

# Check socket
ls -la /run/vault.sock

# Restart service
sudo systemctl restart vault
```

### Database Connection Issues

```bash
# Test PostgreSQL connection
sudo -u vault psql -d vault_prod -c "SELECT 1;"

# Check PostgreSQL logs
sudo tail -f /var/log/postgresql/postgresql.log
```

### High Memory Usage

```bash
# Check process memory
ps aux | grep gunicorn

# Reduce workers if needed
# Edit vault.service: --workers 2

# Restart
sudo systemctl restart vault
```

---

## Emergency Recovery

### If Database Corrupted

```bash
# Stop application
sudo systemctl stop vault

# Restore from backup
gunzip < /backups/vault/vault_db_latest.sql.gz | psql -U vault_prod vault_prod

# Restart
sudo systemctl start vault
```

### If Shards Lost

```bash
# If you have S3 backup
aws s3 sync s3://vault-backups/shards/ /opt/vault/vaults/

# Change shard locations
python etl_pipeline.py rebalance
```

---

## Support & Documentation

- **Logs**: `/var/log/vault/` and `journalctl -u vault`
- **Database**: See `db_init.py` for schema
- **API**: POST/GET requests to `/api/` endpoints
- **Admin**: Check `AuditLog` table for system events

---

## Deployment Checklist

- [ ] Server provisioned with required specs
- [ ] Dependencies installed
- [ ] Python environment created
- [ ] PostgreSQL database configured
- [ ] Redis cache running
- [ ] Application service created
- [ ] Nginx configured
- [ ] SSL certificate installed
- [ ] Firewall rules configured
- [ ] Backup strategy implemented
- [ ] Monitoring configured
- [ ] Team trained on deployment
- [ ] DNS records updated
- [ ] Application tested end-to-end
- [ ] Monitoring alerts configured

---

**Ready for Production Deployment! 🚀**

For support and updates, check the GitHub repository and documentation.
