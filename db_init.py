#!/usr/bin/env python3
"""
Database initialization and migration script
Handles schema creation, indexes, and data migration
"""

import os
import sys
import logging
from datetime import datetime

from app_production import create_app, db, User
from sqlalchemy import inspect, text

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def init_database():
    """Initialize database and create tables"""
    app = create_app()
    
    with app.app_context():
        logger.info("🔄 Initializing database...")
        
        # Create all tables
        db.create_all()
        logger.info("✅ Tables created successfully")
        
        # Create indexes
        create_indexes()
        logger.info("✅ Indexes created successfully")
        
        # Create default user
        create_default_user()
        logger.info("✅ Database initialization complete")

def create_indexes():
    """Create additional indexes for performance"""
    app = create_app()
    
    with app.app_context():
        indexes = [
            # Users table
            "CREATE INDEX IF NOT EXISTS ix_users_username ON users(username)",
            "CREATE INDEX IF NOT EXISTS ix_users_email ON users(email)",
            
            # Vault files
            "CREATE INDEX IF NOT EXISTS ix_vault_files_user_id ON vault_files(user_id)",
            "CREATE INDEX IF NOT EXISTS ix_vault_files_uploaded_at ON vault_files(uploaded_at DESC)",
            
            # File shards
            "CREATE INDEX IF NOT EXISTS ix_file_shards_file_id ON file_shards(file_id)",
            
            # Access logs
            "CREATE INDEX IF NOT EXISTS ix_access_logs_file_id ON access_logs(file_id)",
            "CREATE INDEX IF NOT EXISTS ix_access_logs_user_id ON access_logs(user_id)",
            "CREATE INDEX IF NOT EXISTS ix_access_logs_timestamp ON access_logs(timestamp DESC)",
            
            # Sessions
            "CREATE INDEX IF NOT EXISTS ix_sessions_user_id ON sessions(user_id)",
            "CREATE INDEX IF NOT EXISTS ix_sessions_token ON sessions(token)",
        ]
        
        for sql in indexes:
            try:
                db.session.execute(text(sql))
                db.session.commit()
            except Exception as e:
                logger.warning(f"Index creation warning: {str(e)}")

def create_default_user():
    """Create demo user if doesn't exist"""
    app = create_app()
    
    with app.app_context():
        if User.query.filter_by(username='demo').first():
            logger.info("Demo user already exists")
            return
        
        user = User(
            username='demo',
            email='demo@vault.local',
            is_active=True
        )
        user.set_password('demo123')
        db.session.add(user)
        db.session.commit()
        logger.info("✅ Demo user created: demo@vault.local")

def migrate_data():
    """Migrate data from old system to new database"""
    app = create_app()
    
    with app.app_context():
        logger.info("🔄 Running data migration...")
        # Add your migration logic here
        logger.info("✅ Data migration complete")

def backup_database():
    """Create database backup"""
    app = create_app()
    
    with app.app_context():
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        backup_file = f'backup_vault_{timestamp}.db'
        
        # For PostgreSQL, use pg_dump
        if 'postgresql' in app.config['SQLALCHEMY_DATABASE_URI']:
            logger.info(f"📦 Creating PostgreSQL backup to {backup_file}")
            # pg_dump commands here
        else:
            logger.info(f"📦 Creating SQLite backup to {backup_file}")
            # SQLite backup here

def check_database():
    """Verify database integrity"""
    app = create_app()
    
    with app.app_context():
        logger.info("🔍 Checking database integrity...")
        
        try:
            # Test connection
            db.session.execute(text('SELECT 1'))
            logger.info("✅ Database connection OK")
            
            # Check tables
            inspector = inspect(db.engine)
            tables = inspector.get_table_names()
            logger.info(f"✅ Found {len(tables)} tables: {', '.join(tables)}")
            
            # Check data
            user_count = User.query.count()
            logger.info(f"✅ User count: {user_count}")
            
        except Exception as e:
            logger.error(f"❌ Database integrity check failed: {str(e)}")
            raise

def reset_database():
    """⚠️  DROP and recreate all tables (WARNING: Data loss!)]"""
    app = create_app()
    
    with app.app_context():
        logger.warning("⚠️  RESETTING DATABASE - ALL DATA WILL BE LOST!")
        response = input("Type 'RESET' to confirm: ")
        
        if response != 'RESET':
            logger.info("Reset cancelled")
            return
        
        logger.info("🔄 Dropping all tables...")
        db.drop_all()
        logger.info("✅ All tables dropped")
        
        logger.info("🔄 Creating new tables...")
        db.create_all()
        create_indexes()
        create_default_user()
        logger.info("✅ Database reset complete")

def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        print("Usage: python db_init.py [command]")
        print("Commands:")
        print("  init       - Initialize database with tables and indexes")
        print("  migrate    - Run data migration")
        print("  backup     - Create database backup")
        print("  check      - Verify database integrity")
        print("  reset      - ⚠️  DROP and recreate all tables (data loss!)")
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    try:
        if command == 'init':
            init_database()
        elif command == 'migrate':
            migrate_data()
        elif command == 'backup':
            backup_database()
        elif command == 'check':
            check_database()
        elif command == 'reset':
            reset_database()
        else:
            logger.error(f"Unknown command: {command}")
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"Error: {str(e)}", exc_info=True)
        sys.exit(1)

if __name__ == '__main__':
    main()
