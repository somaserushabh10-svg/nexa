# 🚀 DEPLOYMENT GUIDE - Polymorphic Personal Data Vault

## Table of Contents

1. [Local Development Setup](#local-development-setup)
2. [Production Deployment](#production-deployment)
3. [Docker Deployment](#docker-deployment)
4. [Database Setup](#database-setup)
5. [Security Configuration](#security-configuration)
6. [Monitoring & Maintenance](#monitoring--maintenance)
7. [Troubleshooting](#troubleshooting)

---

## Local Development Setup

### Prerequisites

- Python 3.11+
- PostgreSQL 14+ or SQLite for development
- Node.js/npm (optional, for frontend build tools)
- Docker & Docker Compose (for containerized deployment)

### Step 1: Clone and Setup

```bash
cd nexa
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate
```

### Step 2: Install Dependencies

```bash
pip install -r requirements_production.txt
```

### Step 3: Configure Environment

```bash
cp .env.example .env

# Edit .env and set:
# - DATABASE_URL for local development
# - JWT_SECRET_KEY
# - FLASK_ENV=development
```

### Step 4: Initialize Database

```bash
python db_init.py init
```

This will:
- Create all database tables
- Create indexes for performance
- Create demo user (demo@vault.local)

### Step 5: Run Development Server

```bash
python app_production.py
```

Server runs at `http://localhost:5000`

---

## Production Deployment

### Option 1: Traditional Linux Server (Ubuntu/CentOS)

#### Prerequisites

```bash
sudo apt-get update
sudo apt-get install -y python3.11 python3.11-venv postgresql postgresql-contrib nginx
```

#### Step 1: Deploy Application

```bash
# Clone repository
cd /opt
sudo git clone <your-repo> vault
sudo chown -R vault:vault vault
cd vault

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements_production.txt

# Initialize database
python db_init.py init
```

#### Step 2: Create Systemd Service

```bash
sudo nano /etc/systemd/system/vault.service
```

Add:

```ini
[Unit]
Description=Polymorphic Vault Server
After=network.target postgresql.service

[Service]
User=vault
Group=vault
WorkingDirectory=/opt/vault
Environment="PATH=/opt/vault/venv/bin"
EnvironmentFile=/opt/vault/.env
ExecStart=/opt/vault/venv/bin/gunicorn \
    --bind 0.0.0.0:5000 \
    --workers 4 \
    --timeout 120 \
    app_production:app

Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable vault
sudo systemctl start vault
```

#### Step 3: Setup Nginx Reverse Proxy

```bash
sudo cp nginx.conf /etc/nginx/sites-available/vault
sudo ln -s /etc/nginx/sites-available/vault /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

#### Step 4: SSL Certificate (Let's Encrypt)

```bash
sudo apt-get install certbot python3-certbot-nginx
sudo certbot certonly --nginx -d yourdomain.com
```

Update Nginx config with certificate paths.

---

### Option 2: Docker Deployment (Recommended)

#### Step 1: Build and Run

```bash
# Build image
docker build -t vault:latest .

# Run with docker-compose
docker-compose up -d
```

This starts:
- PostgreSQL database
- Redis cache
- Flask application
- Nginx reverse proxy

#### Step 2: Initialize Database

```bash
docker-compose exec app python db_init.py init
```

#### Step 3: Verify Services

```bash
# Check service health
docker-compose ps

# View logs
docker-compose logs -f app
```

---

## Database Setup

### PostgreSQL (Production Recommended)

#### Create Database and User

```sql
-- Connect as postgres
sudo -u postgres psql

-- Create user
CREATE USER vault_user WITH PASSWORD 'secure_password';

-- Create database
CREATE DATABASE vault_prod OWNER vault_user;

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE vault_prod TO vault_user;
```

#### Enable Extensions

```sql
\c vault_prod

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";
```

#### Initialize Schema

```bash
python db_init.py init
```

### Backup Strategy

```bash
# Daily backup
0 2 * * * pg_dump -U vault_user vault_prod | gzip > /backups/vault_$(date +\%Y\%m\%d).sql.gz

# Upload to S3
0 3 * * * aws s3 cp /backups/ s3://vault-backups/ --recursive
```

---

## Security Configuration

### SSL/TLS Certificate

```bash
# Generate self-signed certificate
openssl req -x509 -newkey rsa:4096 -nodes -out cert.pem -keyout key.pem -days 365
```

### Firewall Configuration

```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

### Environment Secrets

```bash
# Never commit .env file
echo ".env" >> .gitignore

# Use AWS Secrets Manager or HashiCorp Vault in production
# Example with AWS:
aws secretsmanager create-secret --name vault-config --secret-string file://.env.prod
```

---

## Monitoring & Maintenance

### System Monitoring

```bash
# Check application status
systemctl status vault

# View logs
journalctl -u vault -f

# Monitor resources
htop
```

### Database Maintenance

```bash
# Regular VACUUM and ANALYZE
VACUUM ANALYZE;

# Check index health
SELECT schemaname, tablename, indexname 
FROM pg_indexes 
WHERE schemaname != 'pg_catalog';
```

### Cleanup Orphaned Shards

```bash
python etl_pipeline.py optimize
```

### Generate Reports

```bash
python etl_pipeline.py report --output report.json
```

---

## Troubleshooting

### Issue: Database Connection Failed

```bash
# Check PostgreSQL running
systemctl status postgresql

# Test connection
psql -U vault_user -d vault_prod -c "SELECT 1"

# Check .env DATABASE_URL
cat .env | grep DATABASE_URL
```

### Issue: Port 5000 Already in Use

```bash
# Find process using port
lsof -i :5000

# Kill process
kill -9 <PID>
```

### Issue: Permission Denied on Vault Directory

```bash
sudo chown -R vault:vault /opt/vault
sudo chmod -R 755 /opt/vault/vaults
```

### Issue: Out of Disk Space

```bash
# Check disk usage
df -h

# Clean old backups
rm /backups/vault_*.sql.gz -dated -days +30

# Archive old access logs
python etl_pipeline.py archive --days 90
```

### Review Application Logs

```bash
# Tail logs
tail -f vault.log

# Search for errors
grep ERROR vault.log

# Parse JSON logs
cat vault.log | python -m json.tool
```

---

## Performance Tuning

### PostgreSQL Configuration

Edit `/etc/postgresql/14/main/postgresql.conf`:

```ini
max_connections = 200
shared_buffers = 256MB
effective_cache_size = 1GB
work_mem = 16MB
```

### Gunicorn Workers

```bash
# Formula: (2 × CPU_cores) + 1
workers = 9  # For 4-core server
```

### Connection Pooling

Add to application:

```python
from sqlalchemy.pool import QueuePool
db.engine.pool_pre_ping = True
```

---

## Scaling for Production

### Horizontal Scaling with Load Balancer

```nginx
upstream vault_backend {
    server app1.vault.local:5000;
    server app2.vault.local:5000;
    server app3.vault.local:5000;
}

server {
    location /api {
        proxy_pass http://vault_backend;
    }
}
```

### Distributed Shard Storage

1. **AWS S3 Integration**

```python
import boto3

s3_client = boto3.client('s3')
s3_client.put_object(
    Bucket='vault-shards',
    Key=f'shard_{uuid}',
    Body=shard_data
)
```

2. **Multi-Region Replication**

Setup S3 cross-region replication for disaster recovery.

---

## Deployment Checklist

- [ ] Install Python 3.11+
- [ ] Install PostgreSQL 14+
- [ ] Clone repository
- [ ] Create virtual environment
- [ ] Install dependencies
- [ ] Configure .env file
- [ ] Initialize database
- [ ] Generate SSL certificates
- [ ] Configure Nginx
- [ ] Setup systemd service
- [ ] Enable firewall
- [ ] Setup monitoring
- [ ] Configure backups
- [ ] Test application
- [ ] Domain configuration
- [ ] DNS records updated

---

## Post-Deployment Verification

```bash
# Test API endpoints
curl -H "Content-Type: application/json" \
     -X POST https://yourdomain.com/api/health

# Test authentication
curl -H "Content-Type: application/json" \
     -d '{"username":"demo","password":"demo123"}' \
     https://yourdomain.com/api/auth/login

# Check database connections
python -c "from app_production import db; db.engine.execute('SELECT 1')"

# Monitor logs
tail -f /opt/vault/vault.log
```

---

## Support & Documentation

- **API Docs**: `/api/docs` (Swagger UI)
- **Database**: See `db_init.py`
- **ETL**: See `etl_pipeline.py`
- **Issues**: Check application logs in `vault.log`

---

**Happy Deploying! 🚀**
