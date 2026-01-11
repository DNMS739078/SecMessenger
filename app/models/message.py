from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.utils.db import Base

class Message(Base):
    """Message model for storing system messages and notifications"""
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Message information
    message_type = Column(String(50), nullable=False)  # system, security, email, etc.
    subject = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    
    # Message status
    is_read = Column(Boolean, default=False, nullable=False)
    is_important = Column(Boolean, default=False, nullable=False)
    
    # Related data
    related_id = Column(Integer, nullable=True)  # ID of related object (e.g., email ID)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    read_at = Column(DateTime(timezone=True), nullable=True)
    
    def __repr__(self):
        return f"<Message(id={self.id}, type='{self.message_type}', subject='{self.subject}', user_id={self.user_id})>"