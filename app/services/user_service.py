import logging
from passlib.hash import bcrypt
from datetime import datetime, timedelta
from app.models.user import User
from app.utils.db import db

class UserService:
    """User service for handling user-related business logic"""
    
    @staticmethod
    def authenticate_user(username, password):
        """Authenticate a user by username and password"""
        session = next(db.get_db())
        try:
            user = session.query(User).filter(User.username == username).first()
            
            if user and bcrypt.verify(password, user.password_hash):
                # Update last login time
                user.last_login_at = datetime.utcnow()
                user.login_attempts = 0  # Reset login attempts on successful login
                session.commit()
                # Make a copy of user ID before closing session
                user_id = user.id
                # Return only the user ID instead of the entire object
                return user_id
            elif user:
                # Increment login attempts for failed login
                user.login_attempts += 1
                
                # Lock account if login attempts exceed limit
                if user.login_attempts >= 5:
                    user.locked_until = datetime.utcnow() + timedelta(minutes=5)
                    logging.warning(f"User {username} account locked due to too many failed login attempts")
                
                session.commit()
            
            return None
        finally:
            session.close()
    
    @staticmethod
    def create_user(username, email, password, **kwargs):
        """Create a new user"""
        # Hash the password
        hashed_password = bcrypt.hash(password)
        
        # Create user object
        user = User(
            username=username,
            email=email,
            password_hash=hashed_password,
            **kwargs
        )
        
        session = next(db.get_db())
        try:
            session.add(user)
            session.commit()
            session.refresh(user)
            logging.info(f"New user created: {username}")
            return user
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to create user {username}: {e}")
            raise
        finally:
            session.close()
    
    @staticmethod
    def get_user_by_id(user_id):
        """Get a user by their ID"""
        session = next(db.get_db())
        try:
            return session.query(User).filter(User.id == user_id).first()
        finally:
            session.close()
    
    @staticmethod
    def get_user_by_username(username):
        """Get a user by their username"""
        session = next(db.get_db())
        try:
            return session.query(User).filter(User.username == username).first()
        finally:
            session.close()
    
    @staticmethod
    def get_user_by_email(email):
        """Get a user by their email"""
        session = next(db.get_db())
        try:
            return session.query(User).filter(User.email == email).first()
        finally:
            session.close()
    
    @staticmethod
    def update_user(user_id, **kwargs):
        """Update user information"""
        session = next(db.get_db())
        try:
            user = session.query(User).filter(User.id == user_id).first()
            
            if not user:
                return None
            
            # Update user attributes
            for key, value in kwargs.items():
                if hasattr(user, key):
                    setattr(user, key, value)
            
            session.commit()
            session.refresh(user)
            logging.info(f"User {user.username} updated")
            return user
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to update user {user_id}: {e}")
            raise
        finally:
            session.close()
    
    @staticmethod
    def change_password(user_id, old_password, new_password):
        """Change user password"""
        session = next(db.get_db())
        try:
            user = session.query(User).filter(User.id == user_id).first()
            
            if not user:
                return False
            
            # Verify old password
            if not bcrypt.verify(old_password, user.password_hash):
                return False
            
            # Update with new password
            user.password_hash = bcrypt.hash(new_password)
            session.commit()
            logging.info(f"Password changed for user {user.username}")
            return True
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to change password for user {user_id}: {e}")
            raise
        finally:
            session.close()
    
    @staticmethod
    def reset_password(email):
        """Reset user password and send reset link"""
        session = next(db.get_db())
        try:
            user = session.query(User).filter(User.email == email).first()
            if not user:
                return False
            
            # Generate secure reset token
            import secrets
            reset_token = secrets.token_urlsafe(32)
            
            # Set token and expiration time (24 hours from now)
            user.reset_token = reset_token
            user.reset_token_expires_at = datetime.utcnow() + timedelta(hours=24)
            
            session.commit()
            logging.info(f"Password reset token generated for email {email}")
            return True
        finally:
            session.close()
    
    @staticmethod
    def verify_reset_token(token):
        """Verify a password reset token"""
        session = next(db.get_db())
        try:
            user = session.query(User).filter(User.reset_token == token).first()
            if not user or user.reset_token_expires_at < datetime.utcnow():
                return None
            
            logging.info(f"Password reset token verified for user {user.username}")
            return user
        finally:
            session.close()
    
    @staticmethod
    def update_password_with_token(token, new_password):
        """Update password using a reset token"""
        session = next(db.get_db())
        try:
            user = session.query(User).filter(User.reset_token == token).first()
            if not user or user.reset_token_expires_at < datetime.utcnow():
                return False
            
            # Update password
            user.password_hash = bcrypt.hash(new_password)
            
            # Invalidate token after use
            user.reset_token = None
            user.reset_token_expires_at = None
            
            session.commit()
            logging.info(f"Password reset successfully for user {user.username}")
            return True
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to reset password with token: {e}")
            return False
        finally:
            session.close()
    
    @staticmethod
    def is_account_locked(user):
        """Check if a user account is locked"""
        if not user.locked_until:
            return False
        
        return user.locked_until > datetime.utcnow()
    
    @staticmethod
    def unlock_account(user_id):
        """Unlock a locked user account"""
        session = next(db.get_db())
        try:
            user = session.query(User).filter(User.id == user_id).first()
            
            if user:
                user.locked_until = None
                user.login_attempts = 0
                session.commit()
                logging.info(f"User {user.username} account unlocked")
                return True
            
            return False
        finally:
            session.close()