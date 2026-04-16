"""
ETL Pipeline for Polymorphic Vault
Handles data extraction, transformation, and loading
Features:
- Data import from various sources
- Shard optimization and rebalancing
- Data export and reporting
- Backup and recovery
"""

import os
import json
import logging
import csv
from datetime import datetime, timedelta
from typing import List, Dict, Any
from io import StringIO

from app_production import create_app, db, VaultFile, User, AccessLog, AuditLog, FileShard

logger = logging.getLogger(__name__)

class VaultETL:
    """ETL Pipeline for Vault Operations"""
    
    def __init__(self):
        self.app = create_app()
        self.app.app_context().push()
    
    # ============================================================
    # EXTRACT - Data Extraction
    # ============================================================
    
    def extract_user_files(self, user_id: int) -> List[Dict]:
        """Extract all files for a user"""
        logger.info(f"Extracting files for user {user_id}...")
        
        files = VaultFile.query.filter_by(user_id=user_id).all()
        
        data = []
        for file in files:
            file_data = file.to_dict()
            file_data['shard_locations'] = [
                shard.storage_location for shard in file.shards
            ]
            data.append(file_data)
        
        logger.info(f"✅ Extracted {len(data)} files")
        return data
    
    def extract_access_logs(self, user_id: int = None, 
                           days: int = 30) -> List[Dict]:
        """Extract access logs for analysis"""
        query = AccessLog.query
        
        if user_id:
            query = query.filter_by(user_id=user_id)
        
        since = datetime.utcnow() - timedelta(days=days)
        query = query.filter(AccessLog.timestamp >= since)
        
        logs = query.all()
        
        data = [
            {
                'timestamp': log.timestamp.isoformat(),
                'action': log.action,
                'file_id': log.file_id,
                'user_id': log.user_id,
                'ip_address': log.ip_address
            }
            for log in logs
        ]
        
        logger.info(f"✅ Extracted {len(data)} access logs")
        return data
    
    def extract_audit_logs(self, status: str = None,
                          days: int = 30) -> List[Dict]:
        """Extract audit logs for compliance"""
        query = AuditLog.query
        
        if status:
            query = query.filter_by(status=status)
        
        since = datetime.utcnow() - timedelta(days=days)
        query = query.filter(AuditLog.timestamp >= since)
        
        logs = query.all()
        
        data = [
            {
                'timestamp': log.timestamp.isoformat(),
                'action': log.action,
                'status': log.status,
                'resource': log.resource,
                'user_id': log.user_id
            }
            for log in logs
        ]
        
        logger.info(f"✅ Extracted {len(data)} audit logs")
        return data
    
    # ============================================================
    # TRANSFORM - Data Transformation
    # ============================================================
    
    def transform_to_csv(self, data: List[Dict]) -> str:
        """Transform data to CSV format"""
        if not data:
            return ""
        
        output = StringIO()
        writer = csv.DictWriter(output, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
        
        return output.getvalue()
    
    def transform_to_json(self, data: List[Dict]) -> str:
        """Transform data to JSON format"""
        return json.dumps(data, indent=2, default=str)
    
    def generate_user_statistics(self, user_id: int) -> Dict[str, Any]:
        """Generate statistics for a user"""
        logger.info(f"Generating stats for user {user_id}...")
        
        user = User.query.get(user_id)
        if not user:
            return {}
        
        # File statistics
        files = VaultFile.query.filter_by(user_id=user_id).all()
        total_size = sum(f.original_size for f in files) or 0
        avg_file_size = total_size / len(files) if files else 0
        
        # Access statistics
        access_logs = AccessLog.query.filter_by(user_id=user_id).all()
        access_by_action = {}
        for log in access_logs:
            access_by_action[log.action] = access_by_action.get(log.action, 0) + 1
        
        # Storage efficiency
        total_shards = sum(f.shard_count for f in files) or 0
        shard_overhead = (total_shards * 256) / total_size if total_size > 0 else 0
        
        stats = {
            'user_id': user_id,
            'username': user.username,
            'email': user.email,
            'files': {
                'total': len(files),
                'total_size_bytes': total_size,
                'total_size_mb': total_size / (1024 * 1024),
                'average_size_bytes': avg_file_size,
                'largest_file': max((f.original_size for f in files), default=0),
                'oldest_file': min((f.uploaded_at for f in files), default=None).isoformat() if files else None,
                'newest_file': max((f.uploaded_at for f in files), default=None).isoformat() if files else None,
            },
            'access': {
                'total_accesses': len(access_logs),
                'by_action': access_by_action,
                'last_access': max((log.timestamp for log in access_logs), default=None).isoformat() if access_logs else None,
            },
            'storage': {
                'total_shards': total_shards,
                'shard_overhead_percent': round(shard_overhead, 2),
                'average_shards_per_file': total_shards / len(files) if files else 0,
            },
            'security': {
                'last_login': user.last_login.isoformat() if user.last_login else None,
                'account_created': user.created_at.isoformat(),
                'account_age_days': (datetime.utcnow() - user.created_at).days,
            }
        }
        
        logger.info(f"✅ Generated statistics for user {user_id}")
        return stats
    
    # ============================================================
    # LOAD - Data Loading
    # ============================================================
    
    def bulk_create_users(self, users_data: List[Dict]) -> int:
        """Bulk create users from data"""
        logger.info(f"Bulk creating {len(users_data)} users...")
        
        count = 0
        for user_data in users_data:
            try:
                if User.query.filter_by(username=user_data['username']).first():
                    logger.warning(f"User {user_data['username']} already exists")
                    continue
                
                user = User(
                    username=user_data['username'],
                    email=user_data['email'],
                    is_active=user_data.get('is_active', True)
                )
                user.set_password(user_data['password'])
                db.session.add(user)
                count += 1
            except Exception as e:
                logger.error(f"Error creating user: {str(e)}")
                db.session.rollback()
        
        db.session.commit()
        logger.info(f"✅ Created {count} users")
        return count
    
    # ============================================================
    # OPTIMIZATION
    # ============================================================
    
    def rebalance_shards(self, file_id: str) -> bool:
        """Rebalance shards across locations"""
        logger.info(f"Rebalancing shards for file {file_id}...")
        
        try:
            file = VaultFile.query.get(file_id)
            if not file:
                return False
            
            locations = [
                './vaults/primary',
                './vaults/secondary',
                './vaults/tertiary',
                './vaults/quaternary'
            ]
            
            # Redistribute shards evenly
            shards = FileShard.query.filter_by(file_id=file_id).all()
            for i, shard in enumerate(shards):
                new_location = locations[i % len(locations)]
                shard.storage_location = new_location
            
            db.session.commit()
            logger.info(f"✅ Rebalanced {len(shards)} shards")
            return True
            
        except Exception as e:
            logger.error(f"Rebalance error: {str(e)}")
            db.session.rollback()
            return False
    
    def cleanup_orphaned_shards(self) -> int:
        """Remove shards for deleted files"""
        logger.info("Cleaning up orphaned shards...")
        
        try:
            # Find shards without files
            orphaned = db.session.execute('''
                SELECT fs.id FROM file_shards fs
                WHERE NOT EXISTS (SELECT 1 FROM vault_files WHERE id = fs.file_id)
            ''').fetchall()
            
            count = len(orphaned)
            for shard_id in orphaned:
                shard = FileShard.query.get(shard_id[0])
                if shard and os.path.exists(shard.storage_path):
                    os.remove(shard.storage_path)
                db.session.delete(shard)
            
            db.session.commit()
            logger.info(f"✅ Cleaned {count} orphaned shards")
            return count
            
        except Exception as e:
            logger.error(f"Cleanup error: {str(e)}")
            db.session.rollback()
            return 0
    
    # ============================================================
    # REPORTING
    # ============================================================
    
    def generate_system_report(self) -> Dict[str, Any]:
        """Generate comprehensive system report"""
        logger.info("Generating system report...")
        
        report = {
            'timestamp': datetime.utcnow().isoformat(),
            'users': {
                'total': User.query.count(),
                'active': User.query.filter_by(is_active=True).count(),
                'inactive': User.query.filter_by(is_active=False).count(),
            },
            'files': {
                'total': VaultFile.query.count(),
                'total_size_bytes': db.session.query(
                    db.func.sum(VaultFile.original_size)
                ).scalar() or 0,
                'average_size_bytes': float(
                    db.session.query(
                        db.func.avg(VaultFile.original_size)
                    ).scalar() or 0
                ),
            },
            'shards': {
                'total': FileShard.query.count(),
            },
            'access': {
                'total_accesses': AccessLog.query.count(),
                'recent_views': AccessLog.query.filter_by(
                    action='view'
                ).count(),
            },
            'security': {
                'recent_failures': AuditLog.query.filter_by(
                    status='failure'
                ).filter(
                    AuditLog.timestamp >= datetime.utcnow() - timedelta(days=1)
                ).count(),
            }
        }
        
        logger.info("✅ Report generated")
        return report
    
    def export_report(self, report: Dict, format: str = 'json') -> str:
        """Export report in specified format"""
        if format == 'json':
            return self.transform_to_json([report])
        elif format == 'csv':
            return self.transform_to_csv([report])
        else:
            raise ValueError(f"Unsupported format: {format}")

# ============================================================
# MAIN EXECUTION
# ============================================================

def main():
    """Main ETL execution"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Vault ETL Pipeline')
    parser.add_argument('command', choices=['extract', 'transform', 'load', 'optimize', 'report'])
    parser.add_argument('--user-id', type=int, help='User ID for extraction')
    parser.add_argument('--format', choices=['json', 'csv'], default='json')
    parser.add_argument('--output', help='Output file path')
    
    args = parser.parse_args()
    
    etl = VaultETL()
    
    try:
        if args.command == 'extract':
            if args.user_id:
                data = etl.extract_user_files(args.user_id)
            else:
                data = []
            result = etl.transform_to_json(data)
            
        elif args.command == 'report':
            report = etl.generate_system_report()
            result = etl.export_report(report, format=args.format)
            
        elif args.command == 'optimize':
            etl.cleanup_orphaned_shards()
            result = "✅ Optimization complete"
            
        else:
            result = "Not implemented"
        
        if args.output:
            with open(args.output, 'w') as f:
                f.write(result)
            print(f"✅ Output saved to {args.output}")
        else:
            print(result)
            
    except Exception as e:
        logger.error(f"ETL Error: {str(e)}", exc_info=True)
        raise

if __name__ == '__main__':
    main()
