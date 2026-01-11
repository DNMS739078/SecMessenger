from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.utils.db import Base

class Email(Base):
    """Email model for storing email information"""
    __tablename__ = "emails"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # Sender information
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    sender_email = Column(String(100), nullable=False)
    
    # Recipient information
    recipient_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    recipient = Column(String(100), nullable=False)
    
    # Email content
    subject = Column(String(255), nullable=False)
    body = Column(Text, nullable=False)
    
    # Email metadata
    is_read = Column(Boolean, default=False, nullable=False)
    is_important = Column(Boolean, default=False, nullable=False)
    folder = Column(String(20), default="inbox", nullable=False)
    
    # Security flags
    is_spam = Column(Boolean, default=False, nullable=False)
    has_attachments = Column(Boolean, default=False, nullable=False)
    attachments_size = Column(Integer, default=0, nullable=False)
    
    # Delivery information
    delivery_status = Column(String(20), default="pending", nullable=False)
    delivery_error = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    sent_at = Column(DateTime(timezone=True), nullable=True)
    read_at = Column(DateTime(timezone=True), nullable=True)
    
    # Additional fields
    tags = Column(String(255), nullable=True)  # Comma-separated tags
    scheduled_send_time = Column(DateTime(timezone=True), nullable=True)  # For scheduled emails
    
    def __repr__(self):
        return f"<Email(id={self.id}, subject='{self.subject}', sender='{self.sender_email}', recipient='{self.recipient}')>"