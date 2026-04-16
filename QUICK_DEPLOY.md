# 🚀 QUICK START - Docker Deployment

## 30-Second Deploy

```bash
# 1. Clone & Enter
cd /opt && git clone <your-repo> vault
cd vault

# 2. Configure
cp .env.example .env
nano .env  # Edit database & JWT secrets

# 3. Deploy
docker-compose up -d

# 4. Initialize
docker-compose exec web python db_init.py init

# 5. Access
# Frontend: http://localhost
# API: http://localhost/api/health
```

---

## What Gets Created

### Services Running

```
✓ PostgreSQL 15     → Database (port 5432)
✓ Redis 7          → Rate limiter cache (port 6379)
✓ Flask App        → Python backend (port 5000 internal)
✓ Nginx            → Reverse proxy (ports 80 → 443)
```

### Data Volumes

```
vault_postgres_data/   → Database files
./vaults/              → File shards
./logs/                → Application logs
```

---

## Common Commands

```bash
# Start everything
docker-compose up -d

# Stop everything
docker-compose down

# View logs
docker-compose logs -f web

# Run database command
docker-compose exec web python db_init.py backup

# Stop and remove volumes
docker-compose down -v
```

---

## SSL Setup (Production)

Place your certificate files:

```
certificates/
├── server.crt
└── server.key
```

Then uncomment SSL lines in `docker-compose.yml`.

---

## Next Steps

1. **Update frontend**: Replace `app.js` with `frontend_production.js`
2. **Test API**: Use `test_app.py` → `pytest test_app.py`
3. **Monitor**: Check logs with `docker-compose logs -f`
4. **Scale**: Run multiple containers with load balancer
5. **Backup**: Use `db_init.py backup` for daily dumps

---

**System is production-ready. Deploy now!**
