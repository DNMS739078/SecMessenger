from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.utils.db import Base

class Log(Base):
    """Log model for storing system logs, user actions, and security events"""
    __tablename__ = "logs"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # Log type and action
    log_type = Column(String(50), nullable=False)  # user_action, system_event, security_alert, etc.
    action = Column(String(50), nullable=False)  # login, logout, send_email, delete_user, etc.
    
    # User information
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    username = Column(String(50), nullable=True)
    
    # Operation details
    ip_address = Column(String(50), nullable=True)
    description = Column(String(255), nullable=False)
    details = Column(Text, nullable=True)  # JSON format for additional details
    status = Column(String(20), nullable=False)  # success, failure, warning, etc.
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<Log(id={self.id}, type='{self.log_type}', action='{self.action}', username='{self.username}', status='{self.status}')>"