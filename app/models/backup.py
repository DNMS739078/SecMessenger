from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, Float, Enum
from sqlalchemy.sql import func
from app.utils.db import Base

class Backup(Base):
    """Backup model for storing backup records"""
    __tablename__ = "backups"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    backup_type = Column(String(20), nullable=False)  # full, incremental, differential
    backup_file = Column(String(255), nullable=False)  # Path to backup file
    file_size = Column(Integer, nullable=False)  # Size in bytes
    status = Column(String(20), nullable=False, default="completed")  # pending, running, completed, failed
    error_message = Column(Text, nullable=True)  # Error message if backup failed
    is_restored = Column(Boolean, default=False, nullable=False)  # Whether this backup has been used for restoration
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    restored_at = Column(DateTime(timezone=True), nullable=True)
    
    def __repr__(self):
        return f"<Backup(id={self.id}, type={self.backup_type}, file={self.backup_file}, status={self.status})>"