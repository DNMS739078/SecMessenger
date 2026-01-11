#!/usr/bin/env python3
"""
Database reset script - drops and recreates all tables
"""

import logging
from app.utils.db import db
from sqlalchemy import text

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def reset_database():
    """Reset the database by dropping and recreating all tables"""
    try:
        logger.info("Resetting database...")
        
        # Get engine
        engine = db.get_engine()
        
        # Import all models to ensure they are registered with Base
        from app.models import user, email, contact, log, message, config, backup
        
        # Disable foreign key checks temporarily
        with engine.connect() as conn:
            conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
            conn.commit()
        
        # Drop all tables
        logger.info("Dropping all tables...")
        from app.utils.db import Base
        Base.metadata.drop_all(bind=engine)
        
        # Create all tables
        logger.info("Creating all tables...")
        Base.metadata.create_all(bind=engine)
        
        # Enable foreign key checks again
        with engine.connect() as conn:
            conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
            conn.commit()
        
        logger.info("✓ Database reset successfully!")
        return True
    except Exception as e:
        logger.error(f"✗ Failed to reset database: {e}")
        return False

if __name__ == "__main__":
    reset_database()
