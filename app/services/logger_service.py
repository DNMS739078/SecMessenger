import logging
from datetime import datetime
from app.models.log import Log
from app.utils.db import db

class LoggerService:
    """Service for logging user actions and system events to the database"""
    
    @staticmethod
    def log_action(log_type, action, user=None, ip_address=None, description="", details=None, status="success"):
        """Log a user action or system event to the database
        
        Args:
            log_type (str): Type of log (user_action, system_event, security_alert, etc.)
            action (str): Action being logged (login, send_email, delete_user, etc.)
            user (User, optional): User object performing the action
            ip_address (str, optional): IP address of the user
            description (str, optional): Description of the action
            details (str, optional): Additional details in JSON format
            status (str, optional): Status of the action (success, failure, warning, etc.)
        """
        session = next(db.get_db())
        try:
            # Create log entry
            log = Log(
                log_type=log_type,
                action=action,
                user_id=user.id if user else None,
                username=user.username if user else None,
                ip_address=ip_address,
                description=description,
                details=details,
                status=status
            )
            
            session.add(log)
            session.commit()
            
            # Also log to file for redundancy
            logger = logging.getLogger(__name__)
            logger.info(f"{log_type.upper()} [{action}] - {description} - Status: {status}")
            
        except Exception as e:
            session.rollback()
            # Log the error to file since database logging failed
            logging.error(f"Failed to log action to database: {e}")
        finally:
            session.close()
    
    @staticmethod
    def log_user_action(user, action, ip_address=None, description="", details=None, status="success"):
        """Convenience method for logging user actions"""
        LoggerService.log_action(
            log_type="user_action",
            action=action,
            user=user,
            ip_address=ip_address,
            description=description,
            details=details,
            status=status
        )
    
    @staticmethod
    def log_system_event(action, ip_address=None, description="", details=None, status="success"):
        """Convenience method for logging system events"""
        LoggerService.log_action(
            log_type="system_event",
            action=action,
            ip_address=ip_address,
            description=description,
            details=details,
            status=status
        )
    
    @staticmethod
    def log_security_alert(action, user=None, ip_address=None, description="", details=None, status="warning"):
        """Convenience method for logging security alerts"""
        LoggerService.log_action(
            log_type="security_alert",
            action=action,
            user=user,
            ip_address=ip_address,
            description=description,
            details=details,
            status=status
        )
    
    @staticmethod
    def log_admin_action(user, action, ip_address=None, description="", details=None, status="success"):
        """Convenience method for logging admin actions"""
        LoggerService.log_action(
            log_type="admin_action",
            action=action,
            user=user,
            ip_address=ip_address,
            description=description,
            details=details,
            status=status
        )
