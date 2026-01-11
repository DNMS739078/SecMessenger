from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import OperationalError
from .config_loader import config
import time

# Create a declarative base class for models
Base = declarative_base()

class Database:
    _instance = None
    _engine = None
    _SessionLocal = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Database, cls).__new__(cls)
            cls._instance._init_db()
        return cls._instance

    def _init_db(self):
        # Get database configuration
        db_config = config.get('db', {})
        
        # Create database URL
        DATABASE_URL = f"mysql+pymysql://{db_config['user']}:{db_config['password']}@{db_config['host']}:{db_config['port']}/{db_config['database']}?charset=utf8mb4"
        
        # Create engine with retry mechanism
        max_retries = 5
        retry_interval = 5
        
        for retry in range(max_retries):
            try:
                self._engine = create_engine(
                    DATABASE_URL,
                    pool_size=db_config.get('pool_size', 20),
                    max_overflow=db_config.get('max_overflow', 10),
                    pool_pre_ping=True
                )
                
                # Test the connection
                with self._engine.connect():
                    print(f"Database connection successful on attempt {retry + 1}")
                    break
            except OperationalError as e:
                if retry < max_retries - 1:
                    print(f"Database connection failed on attempt {retry + 1}. Retrying in {retry_interval} seconds...")
                    time.sleep(retry_interval)
                else:
                    print(f"Database connection failed after {max_retries} attempts. Error: {e}")
                    raise
        
        # Create session factory
        self._SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self._engine)

    def get_engine(self):
        return self._engine

    def get_db(self):
        db = self._SessionLocal()
        try:
            yield db
        finally:
            db.close()

    def create_tables(self):
        # Import all models to ensure they are registered with Base
        from app.models import user, email, contact, log, message, config, backup
        import logging
        from sqlalchemy import text
        
        Base.metadata.create_all(bind=self._engine)
        
        # Check and add missing columns for emails table
        # This handles the case where the table exists but with missing columns
        try:
            with self._engine.connect() as conn:
                # First, check if the emails table exists
                result = conn.execute(text("SHOW TABLES LIKE 'emails'")).fetchone()
                if result:
                    logging.info("Checking for missing columns in emails table...")
                    
                    # Check if tags column exists
                    tags_result = conn.execute(text("SHOW COLUMNS FROM emails LIKE 'tags'")).fetchone()
                    if not tags_result:
                        # Add tags column
                        conn.execute(text("ALTER TABLE emails ADD COLUMN tags VARCHAR(255) NULL"))
                        conn.commit()
                        logging.info("Added tags column to emails table")
                    
                    # Check if scheduled_send_time column exists
                    scheduled_result = conn.execute(text("SHOW COLUMNS FROM emails LIKE 'scheduled_send_time'")).fetchone()
                    if not scheduled_result:
                        # Add scheduled_send_time column
                        conn.execute(text("ALTER TABLE emails ADD COLUMN scheduled_send_time DATETIME NULL"))
                        conn.commit()
                        logging.info("Added scheduled_send_time column to emails table")
                    
                    logging.info("All missing columns added successfully")
                else:
                    logging.info("Emails table does not exist yet, no columns to add")
        except Exception as e:
            logging.error(f"Failed to check/add missing columns: {e}")
            # Continue execution, as this is not a critical error
            # The application might still work if the columns are not used

# Singleton instance
db = Database()