from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, Float, Enum
from sqlalchemy.sql import func
from app.utils.db import Base

class Config(Base):
    """Config model for storing system configuration settings"""
    __tablename__ = "config"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    key = Column(String(50), unique=True, index=True, nullable=False)
    value = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    type = Column(String(20), nullable=False, default="string")  # string, int, float, bool, json
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<Config(key='{self.key}', value='{self.value}')>"