import logging
import json
from datetime import datetime
from app.models.config import Config
from app.utils.db import db
from app.utils.config_loader import config as yaml_config

class ConfigService:
    """Config service for handling system configuration business logic"""
    
    @staticmethod
    def get_config(key=None):
        """Get system configuration by key or all configurations if key is None"""
        session = next(db.get_db())
        try:
            if key:
                config = session.query(Config).filter(
                    Config.key == key,
                    Config.is_active == True
                ).first()
                return ConfigService._parse_value(config) if config else None
            else:
                configs = session.query(Config).filter(Config.is_active == True).all()
                result = {}
                for config in configs:
                    result[config.key] = ConfigService._parse_value(config)
                return result
        finally:
            session.close()
    
    @staticmethod
    def set_config(key, value, description=None, config_type="string"):
        """Set or update a system configuration"""
        session = next(db.get_db())
        try:
            # Check if config exists
            config = session.query(Config).filter(Config.key == key).first()
            
            # Convert value to string for storage
            string_value = ConfigService._serialize_value(value, config_type)
            
            if config:
                # Update existing config
                config.value = string_value
                config.description = description
                config.type = config_type
                config.is_active = True
            else:
                # Create new config
                config = Config(
                    key=key,
                    value=string_value,
                    description=description,
                    type=config_type,
                    is_active=True
                )
                session.add(config)
            
            session.commit()
            session.refresh(config)
            
            logging.info(f"Configuration updated: {key} = {value}")
            return ConfigService._parse_value(config)
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to update configuration {key}: {e}")
            raise
        finally:
            session.close()
    
    @staticmethod
    def delete_config(key):
        """Delete a system configuration (soft delete by setting is_active to False)"""
        session = next(db.get_db())
        try:
            config = session.query(Config).filter(Config.key == key).first()
            
            if not config:
                return False
            
            # Soft delete
            config.is_active = False
            session.commit()
            
            logging.info(f"Configuration deleted: {key}")
            return True
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to delete configuration {key}: {e}")
            raise
        finally:
            session.close()
    
    @staticmethod
    def restore_config(key):
        """Restore a deleted configuration"""
        session = next(db.get_db())
        try:
            config = session.query(Config).filter(Config.key == key).first()
            
            if not config:
                return False
            
            config.is_active = True
            session.commit()
            session.refresh(config)
            
            logging.info(f"Configuration restored: {key}")
            return ConfigService._parse_value(config)
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to restore configuration {key}: {e}")
            raise
        finally:
            session.close()
    
    @staticmethod
    def get_all_configs(include_inactive=False):
        """Get all configurations, including inactive ones if specified"""
        session = next(db.get_db())
        try:
            query = session.query(Config)
            if not include_inactive:
                query = query.filter(Config.is_active == True)
            
            configs = query.all()
            result = []
            for config in configs:
                result.append({
                    'key': config.key,
                    'value': ConfigService._parse_value(config),
                    'description': config.description,
                    'type': config.type,
                    'is_active': config.is_active,
                    'created_at': config.created_at,
                    'updated_at': config.updated_at
                })
            return result
        finally:
            session.close()
    
    @staticmethod
    def _parse_value(config):
        """Parse configuration value based on its type"""
        if not config:
            return None
        
        value = config.value
        config_type = config.type.lower()
        
        try:
            if config_type == "int":
                return int(value)
            elif config_type == "float":
                return float(value)
            elif config_type == "bool":
                return value.lower() in ("true", "1", "yes", "on")
            elif config_type == "json":
                return json.loads(value)
            else:  # string
                return value
        except Exception as e:
            logging.error(f"Failed to parse config value {config.key} ({config_type}): {e}")
            return value
    
    @staticmethod
    def _serialize_value(value, config_type):
        """Serialize configuration value based on its type"""
        config_type = config_type.lower()
        
        if config_type == "json":
            return json.dumps(value)
        else:
            return str(value)
    
    @staticmethod
    def load_initial_configs():
        """Load initial configurations from YAML file into database"""
        session = next(db.get_db())
        try:
            # Define initial config mappings with descriptions and types
            initial_configs = {
                # App config
                'app.name': {'description': 'Application name', 'type': 'string'}, 
                'app.debug': {'description': 'Debug mode', 'type': 'bool'}, 
                'app.port': {'description': 'Application port', 'type': 'int'}, 
                'app.host': {'description': 'Application host', 'type': 'string'}, 
                'app.cookie_secret': {'description': 'Cookie secret key', 'type': 'string'}, 
                'app.xsrf_cookies': {'description': 'Enable CSRF protection', 'type': 'bool'}, 
                'app.login_url': {'description': 'Login URL', 'type': 'string'},
                
                # DB config
                'db.host': {'description': 'Database host', 'type': 'string'}, 
                'db.port': {'description': 'Database port', 'type': 'int'}, 
                'db.user': {'description': 'Database username', 'type': 'string'}, 
                'db.password': {'description': 'Database password', 'type': 'string'}, 
                'db.database': {'description': 'Database name', 'type': 'string'}, 
                'db.pool_size': {'description': 'Database connection pool size', 'type': 'int'}, 
                'db.max_overflow': {'description': 'Database max overflow connections', 'type': 'int'},
                
                # Redis config
                'redis.host': {'description': 'Redis host', 'type': 'string'}, 
                'redis.port': {'description': 'Redis port', 'type': 'int'}, 
                'redis.db': {'description': 'Redis database index', 'type': 'int'},
                
                # SMTP config
                'smtp.host': {'description': 'SMTP server host', 'type': 'string'}, 
                'smtp.port': {'description': 'SMTP server port', 'type': 'int'}, 
                'smtp.user': {'description': 'SMTP username', 'type': 'string'}, 
                'smtp.password': {'description': 'SMTP password', 'type': 'string'}, 
                'smtp.ssl': {'description': 'Enable SMTP SSL', 'type': 'bool'}, 
                'smtp.tls': {'description': 'Enable SMTP TLS', 'type': 'bool'}, 
                'smtp.timeout': {'description': 'SMTP timeout in seconds', 'type': 'int'},
                
                # Security config
                #'security.password_hash_algorithm': {'description': 'Password hash algorithm', 'type': 'string'}, 
                'security.session_timeout': {'description': 'Session timeout in seconds', 'type': 'int'}, 
                'security.max_login_attempts': {'description': 'Maximum login attempts', 'type': 'int'}, 
                'security.lockout_duration': {'description': 'Account lockout duration in seconds', 'type': 'int'}, 
                #'security.csrf_protection': {'description': 'Enable CSRF protection', 'type': 'bool'},
                
                # Email security config
                'email_security.spam_filter_enabled': {'description': 'Enable spam filtering', 'type': 'bool'}, 
                'email_security.virus_scan_enabled': {'description': 'Enable virus scanning', 'type': 'bool'}, 
                'email_security.max_attachment_size': {'description': 'Maximum attachment size in bytes', 'type': 'int'}, 
                'email_security.allowed_attachment_types': {'description': 'Allowed attachment types', 'type': 'json'},
                
                # Backup config
                'backup.enabled': {'description': 'Enable automatic backups', 'type': 'bool'}, 
                'backup.interval': {'description': 'Backup interval in seconds', 'type': 'int'}, 
                'backup.retention_days': {'description': 'Backup retention period in days', 'type': 'int'}, 
                'backup.backup_dir': {'description': 'Backup directory path', 'type': 'string'}
            }
            
            # Load configs from YAML into database
            for key, config_info in initial_configs.items():
                # Get value from YAML config
                value = ConfigService._get_nested_value(yaml_config, key)
                if value is not None:
                    # Check if config already exists
                    existing_config = session.query(Config).filter(Config.key == key).first()
                    
                    if existing_config:
                        # Update existing config
                        existing_config.value = ConfigService._serialize_value(value, config_info['type'])
                        existing_config.description = config_info['description']
                        existing_config.type = config_info['type']
                        existing_config.is_active = True
                    else:
                        # Create new config
                        config = Config(
                            key=key,
                            value=ConfigService._serialize_value(value, config_info['type']),
                            description=config_info['description'],
                            type=config_info['type'],
                            is_active=True
                        )
                        session.add(config)
            
            session.commit()
            logging.info("Initial configurations loaded into database")
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to load initial configurations: {e}")
            raise
        finally:
            session.close()
    
    @staticmethod
    def _get_nested_value(d, key):
        """Get nested value from a dictionary using dot notation"""
        keys = key.split('.')
        value = d
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return None