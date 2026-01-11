import logging
import os
import subprocess
import shutil
from datetime import datetime, timedelta
from app.models.backup import Backup
from app.utils.db import db
from app.services.config_service import ConfigService

class BackupService:
    """Backup service for handling backup-related business logic"""
    
    @staticmethod
    def create_backup(backup_type="full"):
        """Create a new backup of the system"""
        # Get backup configuration
        backup_config = ConfigService.get_config("backup") or {}
        backup_dir = backup_config.get("backup_dir", "./backups")
        
        # Create backup directory if it doesn't exist
        os.makedirs(backup_dir, exist_ok=True)
        
        # Generate backup filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"smtp_server_{backup_type}_{timestamp}.sql.gz"
        backup_path = os.path.join(backup_dir, backup_filename)
        
        # Get database configuration
        db_config = ConfigService.get_config("db") or {}
        
        # Create backup using mysqldump
        try:
            # Mark backup as running in database
            session = next(db.get_db())
            backup_record = Backup(
                backup_type=backup_type,
                backup_file=backup_path,
                file_size=0,
                status="running"
            )
            session.add(backup_record)
            session.commit()
            session.refresh(backup_record)
            
            # Construct mysqldump command
            mysqldump_cmd = [
                "mysqldump",
                f"--host={db_config.get('host', 'localhost')}",
                f"--port={db_config.get('port', 3306)}",
                f"--user={db_config.get('user', 'root')}",
                f"--password={db_config.get('password', '')}",
                f"--databases={db_config.get('database', 'smtp_server')}",
                "--single-transaction",
                "--quick",
                "--add-drop-table",
                "--compress",
                f"--result-file={backup_path}"
            ]
            
            # Execute backup command
            result = subprocess.run(mysqldump_cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                # Get file size
                file_size = os.path.getsize(backup_path)
                
                # Update backup record
                backup_record.status = "completed"
                backup_record.file_size = file_size
            else:
                # Update backup record with error
                backup_record.status = "failed"
                backup_record.error_message = result.stderr
                
                # Clean up failed backup file
                if os.path.exists(backup_path):
                    os.remove(backup_path)
                    backup_record.backup_file = ""
            
            session.commit()
            logging.info(f"Backup created: {backup_filename}, type: {backup_type}, status: {backup_record.status}")
            
            # Apply retention policy
            BackupService.apply_retention_policy()
            
            return backup_record
        except Exception as e:
            # Update backup record with error
            session.rollback()
            backup_record = Backup(
                backup_type=backup_type,
                backup_file=backup_path,
                file_size=0,
                status="failed",
                error_message=str(e)
            )
            session.add(backup_record)
            session.commit()
            
            # Clean up failed backup file
            if os.path.exists(backup_path):
                os.remove(backup_path)
            
            logging.error(f"Failed to create backup: {e}")
            raise
        finally:
            session.close()
    
    @staticmethod
    def restore_from_backup(backup_id):
        """Restore system from a backup"""
        session = next(db.get_db())
        try:
            # Get backup record
            backup = session.query(Backup).filter(Backup.id == backup_id).first()
            if not backup:
                raise ValueError(f"Backup with id {backup_id} not found")
            
            if backup.status != "completed":
                raise ValueError(f"Cannot restore from backup {backup_id} - status is {backup.status}")
            
            # Check if backup file exists
            if not os.path.exists(backup.backup_file):
                raise ValueError(f"Backup file {backup.backup_file} not found")
            
            # Get database configuration
            db_config = ConfigService.get_config("db") or {}
            
            # Construct mysql restore command
            mysql_cmd = [
                "mysql",
                f"--host={db_config.get('host', 'localhost')}",
                f"--port={db_config.get('port', 3306)}",
                f"--user={db_config.get('user', 'root')}",
                f"--password={db_config.get('password', '')}",
                f"{db_config.get('database', 'smtp_server')}",
                f"< {backup.backup_file}"
            ]
            
            # Execute restore command
            result = subprocess.run(" ".join(mysql_cmd), shell=True, capture_output=True, text=True)
            
            if result.returncode == 0:
                # Update backup record
                backup.is_restored = True
                backup.restored_at = datetime.now()
                session.commit()
                logging.info(f"System restored from backup: {backup.backup_file}")
                return True
            else:
                logging.error(f"Failed to restore from backup: {result.stderr}")
                return False
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to restore from backup {backup_id}: {e}")
            raise
        finally:
            session.close()
    
    @staticmethod
    def get_backups(limit=50, offset=0):
        """Get backup history"""
        session = next(db.get_db())
        try:
            backups = session.query(Backup)\
            .order_by(Backup.created_at.desc())\
            .limit(limit)\
            .offset(offset)\
            .all()
            return backups
        finally:
            session.close()
    
    @staticmethod
    def get_backup_by_id(backup_id):
        """Get a specific backup by ID"""
        session = next(db.get_db())
        try:
            backup = session.query(Backup).filter(Backup.id == backup_id).first()
            return backup
        finally:
            session.close()
    
    @staticmethod
    def delete_backup(backup_id):
        """Delete a backup"""
        session = next(db.get_db())
        try:
            backup = session.query(Backup).filter(Backup.id == backup_id).first()
            if not backup:
                return False
            
            # Delete backup file if it exists
            if backup.backup_file and os.path.exists(backup.backup_file):
                os.remove(backup.backup_file)
                logging.info(f"Backup file deleted: {backup.backup_file}")
            
            # Delete backup record
            session.delete(backup)
            session.commit()
            logging.info(f"Backup record deleted: {backup_id}")
            return True
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to delete backup {backup_id}: {e}")
            raise
        finally:
            session.close()
    
    @staticmethod
    def apply_retention_policy():
        """Delete old backups based on retention policy"""
        # Get retention days from config
        backup_config = ConfigService.get_config("backup") or {}
        retention_days = backup_config.get("retention_days", 7)
        
        # Calculate cutoff date
        cutoff_date = datetime.now() - timedelta(days=retention_days)
        
        session = next(db.get_db())
        try:
            # Get old backups
            old_backups = session.query(Backup).filter(Backup.created_at < cutoff_date).all()
            
            for backup in old_backups:
                # Delete backup file if it exists
                if backup.backup_file and os.path.exists(backup.backup_file):
                    os.remove(backup.backup_file)
                    logging.info(f"Old backup file deleted: {backup.backup_file}")
                
                # Delete backup record
                session.delete(backup)
            
            session.commit()
            logging.info(f"Applied retention policy: deleted {len(old_backups)} old backups")
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to apply retention policy: {e}")
            raise
        finally:
            session.close()
    
    @staticmethod
    def start_backup_scheduler():
        """Start automatic backup scheduler"""
        import threading
        
        def schedule_backup():
            """Schedule backup at regular intervals"""
            while True:
                # Get backup configuration
                backup_config = ConfigService.get_config("backup") or {}
                enabled = backup_config.get("enabled", False)
                interval = backup_config.get("interval", 86400)  # Default: 24 hours
                
                if enabled:
                    try:
                        BackupService.create_backup("full")
                    except Exception as e:
                        logging.error(f"Scheduled backup failed: {e}")
                
                # Wait for next interval
                import time
                time.sleep(interval)
        
        # Start scheduler in a background thread
        scheduler_thread = threading.Thread(target=schedule_backup, daemon=True)
        scheduler_thread.start()
        logging.info("Backup scheduler started")
    
    @staticmethod
    def get_backup_stats():
        """Get backup statistics"""
        session = next(db.get_db())
        try:
            # Get total backups
            total_backups = session.query(Backup).count()
            
            # Get successful backups
            successful_backups = session.query(Backup).filter(Backup.status == "completed").count()
            
            # Get failed backups
            failed_backups = session.query(Backup).filter(Backup.status == "failed").count()
            
            # Get last backup
            last_backup = session.query(Backup).order_by(Backup.created_at.desc()).first()
            
            # Get total backup size
            total_size = session.query(Backup).with_entities(Backup.file_size).all()
            total_size = sum(size[0] for size in total_size)
            
            return {
                "total_backups": total_backups,
                "successful_backups": successful_backups,
                "failed_backups": failed_backups,
                "last_backup": last_backup,
                "total_size": total_size
            }
        finally:
            session.close()
    
    @staticmethod
    def export_backup(backup_id, destination_path):
        """Export a backup file to a specific destination"""
        # Get backup record
        backup = BackupService.get_backup_by_id(backup_id)
        if not backup:
            raise ValueError(f"Backup with id {backup_id} not found")
        
        if not backup.backup_file or not os.path.exists(backup.backup_file):
            raise ValueError(f"Backup file {backup.backup_file} not found")
        
        # Copy backup file to destination
        shutil.copy2(backup.backup_file, destination_path)
        logging.info(f"Backup exported: {backup.backup_file} -> {destination_path}")
        return True
    
    @staticmethod
    def import_backup(backup_file, backup_type="full"):
        """Import an external backup file"""
        if not os.path.exists(backup_file):
            raise ValueError(f"Backup file {backup_file} not found")
        
        # Get backup configuration
        backup_config = ConfigService.get_config("backup") or {}
        backup_dir = backup_config.get("backup_dir", "./backups")
        
        # Create backup directory if it doesn't exist
        os.makedirs(backup_dir, exist_ok=True)
        
        # Copy backup file to backup directory
        backup_filename = os.path.basename(backup_file)
        backup_path = os.path.join(backup_dir, backup_filename)
        shutil.copy2(backup_file, backup_path)
        
        # Create backup record
        session = next(db.get_db())
        try:
            backup_record = Backup(
                backup_type=backup_type,
                backup_file=backup_path,
                file_size=os.path.getsize(backup_path),
                status="completed"
            )
            session.add(backup_record)
            session.commit()
            session.refresh(backup_record)
            
            logging.info(f"Backup imported: {backup_file} -> {backup_path}")
            return backup_record
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to import backup {backup_file}: {e}")
            # Clean up copied file if import failed
            if os.path.exists(backup_path):
                os.remove(backup_path)
            raise
        finally:
            session.close()