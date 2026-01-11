#!/usr/bin/env python3
"""
Database initialization script
"""

import logging
from app.utils.db import db

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def init_database():
    """Initialize the database by creating all tables"""
    try:
        logger.info("Initializing database...")
        
        # Create all tables
        db.create_tables()
        
        logger.info("✓ Database initialized successfully!")
        return True
    except Exception as e:
        logger.error(f"✗ Failed to initialize database: {e}")
        return False

if __name__ == "__main__":
    init_database()
