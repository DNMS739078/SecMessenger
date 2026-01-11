import tornado.web
import logging
from app.controllers.user_controller import BaseHandler
from app.models.user import User
from app.models.log import Log
from app.models.email import Email
from app.utils.db import db

class AdminBaseHandler(BaseHandler):
    """Base handler for admin pages that checks admin permission"""
    
    def prepare(self):
        super(AdminBaseHandler, self).prepare()
        
        # Check if user is authenticated and is admin
        if not self.current_user or not self.current_user.is_admin:
            raise tornado.web.HTTPError(403, "You are not authorized to access this page")

class AdminHomeHandler(AdminBaseHandler):
    """Admin home page handler"""
    
    def get(self):
        session = next(db.get_db())
        try:
            # Get statistics
            total_users = session.query(User).count()
            total_emails = session.query(Email).count()
            total_spam = session.query(Email).filter(Email.is_spam == True).count()
            total_alerts = session.query(Log).filter(Log.log_type == 'security_alert').count()
            
            # Get recent logs
            recent_logs = session.query(Log).order_by(Log.created_at.desc()).limit(20).all()
            
            self.render("admin/home.html", 
                       user=self.current_user,
                       total_users=total_users,
                       total_emails=total_emails,
                       total_spam=total_spam,
                       total_alerts=total_alerts,
                       recent_logs=recent_logs)
        finally:
            session.close()

class UserManagementHandler(AdminBaseHandler):
    """User management handler"""
    
    def get(self):
        session = next(db.get_db())
        try:
            # Get pagination parameters
            page = self.get_argument("page", "1")
            page = int(page) if page.isdigit() else 1
            per_page = 20
            
            # Get sorting parameters
            sort_by = self.get_argument("sort_by", "id")
            sort_order = self.get_argument("sort_order", "asc")
            
            # Get search parameters
            create_start = self.get_argument("create_start", "")
            create_end = self.get_argument("create_end", "")
            login_start = self.get_argument("login_start", "")
            login_end = self.get_argument("login_end", "")
            is_admin = self.get_argument("is_admin", "")
            full_name = self.get_argument("full_name", "")
            user_id = self.get_argument("user_id", "")
            email = self.get_argument("email", "")
            
            # Build query
            query = session.query(User)
            
            # Apply filters
            if full_name:
                query = query.filter(User.full_name.like(f"%{full_name}%"))
            
            if user_id:
                if user_id.isdigit():
                    query = query.filter(User.id == int(user_id))
            
            if email:
                query = query.filter(User.email.like(f"%{email}%"))
            
            if is_admin:
                is_admin_bool = is_admin.lower() == "yes"
                query = query.filter(User.is_admin == is_admin_bool)
            
            # Apply date filters for created_at
            from datetime import datetime, timedelta
            if create_start:
                try:
                    start_dt = datetime.strptime(create_start, "%Y-%m-%d")
                    query = query.filter(User.created_at >= start_dt)
                except ValueError:
                    pass
            
            if create_end:
                try:
                    end_dt = datetime.strptime(create_end, "%Y-%m-%d")
                    end_dt += timedelta(days=1)  # Include the entire end date
                    query = query.filter(User.created_at < end_dt)
                except ValueError:
                    pass
            
            # Apply date filters for last_login_at
            if login_start:
                try:
                    start_dt = datetime.strptime(login_start, "%Y-%m-%d")
                    query = query.filter(User.last_login_at >= start_dt)
                except ValueError:
                    pass
            
            if login_end:
                try:
                    end_dt = datetime.strptime(login_end, "%Y-%m-%d")
                    end_dt += timedelta(days=1)  # Include the entire end date
                    query = query.filter(User.last_login_at < end_dt)
                except ValueError:
                    pass
            
            # Apply sorting
            sort_column = getattr(User, sort_by, User.id)
            if sort_order == "desc":
                query = query.order_by(sort_column.desc())
            else:
                query = query.order_by(sort_column.asc())
            
            # Get total count for pagination
            total_count = query.count()
            
            # Calculate pagination
            total_pages = (total_count + per_page - 1) // per_page
            page = max(1, min(page, total_pages))
            offset = (page - 1) * per_page
            
            # Get users for current page
            users = query.offset(offset).limit(per_page).all()
            
            self.render("admin/users.html", 
                       user=self.current_user, 
                       users=users,
                       page=page,
                       per_page=per_page,
                       total_count=total_count,
                       total_pages=total_pages,
                       sort_by=sort_by,
                       sort_order=sort_order,
                       create_start=create_start,
                       create_end=create_end,
                       login_start=login_start,
                       login_end=login_end,
                       is_admin=is_admin,
                       full_name=full_name,
                       user_id=user_id,
                       email=email)
        finally:
            session.close()

class EditUserHandler(AdminBaseHandler):
    """Edit user handler"""
    
    def get(self, user_id):
        session = next(db.get_db())
        try:
            user = session.query(User).filter(User.id == int(user_id)).first()
            
            if not user:
                raise tornado.web.HTTPError(404, "User not found")
            
            self.render("admin/edit_user.html", user=self.current_user, edit_user=user, error="", success="")
        finally:
            session.close()
    
    def post(self, user_id):
        username = self.get_argument("username", "")
        email = self.get_argument("email", "")
        is_admin = self.get_argument("is_admin", "") == "on"
        is_active = self.get_argument("is_active", "") == "on"
        
        # Validate input
        if not username or not email:
            session = next(db.get_db())
            try:
                user = session.query(User).filter(User.id == int(user_id)).first()
                self.render("admin/edit_user.html", user=self.current_user, edit_user=user, error="Please enter username and email", success="")
            finally:
                session.close()
            return
        
        session = next(db.get_db())
        try:
            user = session.query(User).filter(User.id == int(user_id)).first()
            
            if not user:
                raise tornado.web.HTTPError(404, "User not found")
            
            # Check if username/email already exists for another user
            existing_user = session.query(User).filter(
                ((User.username == username) | (User.email == email)),
                User.id != int(user_id)
            ).first()
            
            if existing_user:
                self.render("admin/edit_user.html", user=self.current_user, edit_user=user, error="Username or email already exists", success="")
                return
            
            # Update user
            user.username = username
            user.email = email
            user.is_admin = is_admin
            user.is_active = is_active
            session.commit()
            
            # Log admin action using LoggerService
            from app.services.logger_service import LoggerService
            LoggerService.log_admin_action(
                user=self.current_user,
                action="edit_user",
                ip_address=self.request.remote_ip,
                description=f"Edited user {username}",
                details=f"User ID: {user.id}, Username: {username}, Email: {email}"
            )
            
            self.redirect("/admin/users")
        finally:
            session.close()

class DeleteUserHandler(AdminBaseHandler):
    """Delete user handler"""
    
    def get(self, user_id):
        session = next(db.get_db())
        try:
            user = session.query(User).filter(User.id == int(user_id)).first()
            
            if not user:
                raise tornado.web.HTTPError(404, "User not found")
            
            # Don't allow deleting current user
            if user.id == self.current_user.id:
                self.redirect("/admin/users")
                return
            
            session.delete(user)
            session.commit()
            
            # Log admin action using LoggerService
            from app.services.logger_service import LoggerService
            LoggerService.log_admin_action(
                user=self.current_user,
                action="delete_user",
                ip_address=self.request.remote_ip,
                description=f"Deleted user {user.username}",
                details=f"User ID: {user.id}, Username: {user.username}"
            )
            
            self.redirect("/admin/users")
        finally:
            session.close()

class LogsHandler(AdminBaseHandler):
    """Logs viewing handler"""
    
    def get(self):
        session = next(db.get_db())
        try:
            # Get pagination parameters
            page = self.get_argument("page", "1")
            page = int(page) if page.isdigit() else 1
            per_page = 20
            
            # Get sorting parameters
            sort_by = self.get_argument("sort_by", "created_at")
            sort_order = self.get_argument("sort_order", "desc")
            
            # Get search parameters
            start_date = self.get_argument("start_date", "")
            end_date = self.get_argument("end_date", "")
            log_type = self.get_argument("log_type", "")
            ip_address = self.get_argument("ip_address", "")
            user_id = self.get_argument("user_id", "")
            
            # Build query
            query = session.query(Log)
            
            # Apply filters
            if log_type:
                query = query.filter(Log.log_type == log_type)
            
            if ip_address:
                query = query.filter(Log.ip_address.like(f"%{ip_address}%"))
            
            if user_id:
                if user_id.isdigit():
                    query = query.filter(Log.user_id == int(user_id))
                else:
                    query = query.filter(Log.username.like(f"%{user_id}%"))
            
            # Apply date filters if provided
            if start_date:
                from datetime import datetime
                try:
                    start_dt = datetime.strptime(start_date, "%Y-%m-%d")
                    query = query.filter(Log.created_at >= start_dt)
                except ValueError:
                    pass
            
            if end_date:
                from datetime import datetime, timedelta
                try:
                    end_dt = datetime.strptime(end_date, "%Y-%m-%d")
                    # Add one day to include the entire end date
                    end_dt += timedelta(days=1)
                    query = query.filter(Log.created_at < end_dt)
                except ValueError:
                    pass
            
            # Apply sorting
            sort_column = getattr(Log, sort_by, Log.created_at)
            if sort_order == "desc":
                query = query.order_by(sort_column.desc())
            else:
                query = query.order_by(sort_column.asc())
            
            # Get total count for pagination
            total_count = query.count()
            
            # Calculate pagination
            total_pages = (total_count + per_page - 1) // per_page
            page = max(1, min(page, total_pages))
            offset = (page - 1) * per_page
            
            # Get logs for current page
            logs = query.offset(offset).limit(per_page).all()
            
            # Get distinct log types for filter
            log_types = session.query(Log.log_type).distinct().all()
            log_types = [lt[0] for lt in log_types]
            
            self.render("admin/logs.html", 
                       user=self.current_user, 
                       logs=logs,
                       page=page,
                       per_page=per_page,
                       total_count=total_count,
                       total_pages=total_pages,
                       sort_by=sort_by,
                       sort_order=sort_order,
                       start_date=start_date,
                       end_date=end_date,
                       log_type=log_type,
                       ip_address=ip_address,
                       user_id=user_id,
                       log_types=log_types)
        finally:
            session.close()

class SecurityHandler(AdminBaseHandler):
    """Security management handler"""
    
    def get(self):
        # Get success and error messages from URL parameters
        success = self.get_argument("success", "")
        error = self.get_argument("error", "")
        
        # Get config loader instance
        from app.utils.config_loader import config as yaml_config
        
        # Get security settings from config
        security_settings = {
            "max_login_attempts": yaml_config.get("security.max_login_attempts", 5),
            "lockout_duration": yaml_config.get("security.lockout_duration", 300),
            "session_timeout": yaml_config.get("security.session_timeout", 3600)
            #"password_hash_algorithm": yaml_config.get("security.password_hash_algorithm", "bcrypt"),
            #"csrf_protection": yaml_config.get("security.csrf_protection", True)
        }
        
        # Get email security settings from config
        email_security = {
            "spam_filter_enabled": yaml_config.get("email_security.spam_filter_enabled", True),
            "virus_scan_enabled": yaml_config.get("email_security.virus_scan_enabled", True),
            "max_attachment_size": yaml_config.get("email_security.max_attachment_size", 10485760),
            "allowed_attachment_types": yaml_config.get("email_security.allowed_attachment_types", ["pdf", "doc", "docx", "txt", "jpg", "jpeg", "png"])
        }
        
        self.render(
            "admin/security.html", 
            user=self.current_user,
            error=error,
            success=success,
            security_settings=security_settings,
            email_security=email_security
        )
    
    def post(self):
        try:
            # Get form data
            max_login_attempts = int(self.get_argument("max_login_attempts"))
            lockout_duration = int(self.get_argument("lockout_duration")) * 60  # Convert to seconds
            session_timeout = int(self.get_argument("session_timeout")) * 60  # Convert to seconds
            #password_hash_algorithm = self.get_argument("password_hash_algorithm")
            #csrf_protection = self.get_argument("csrf_protection", "off") == "on"
            spam_filter_enabled = self.get_argument("spam_filter_enabled", "off") == "on"
            virus_scan_enabled = self.get_argument("virus_scan_enabled", "off") == "on"
            max_attachment_size = int(self.get_argument("max_attachment_size")) * 1024 * 1024  # Convert to bytes
            allowed_attachment_types = self.get_argument("allowed_attachment_types").split(",")
            # Clean up attachment types (remove spaces, make lowercase)
            allowed_attachment_types = [ext.strip().lower() for ext in allowed_attachment_types if ext.strip()]
            
            # Get config loader instance
            from app.utils.config_loader import config as yaml_config
            from app.services.config_service import ConfigService
            
            # Update security settings in config
            yaml_config.set("security.max_login_attempts", max_login_attempts)
            yaml_config.set("security.lockout_duration", lockout_duration)
            yaml_config.set("security.session_timeout", session_timeout)
            #yaml_config.set("security.password_hash_algorithm", password_hash_algorithm)
            #yaml_config.set("security.csrf_protection", csrf_protection)
            
            # Update email security settings in config
            yaml_config.set("email_security.spam_filter_enabled", spam_filter_enabled)
            yaml_config.set("email_security.virus_scan_enabled", virus_scan_enabled)
            yaml_config.set("email_security.max_attachment_size", max_attachment_size)
            yaml_config.set("email_security.allowed_attachment_types", allowed_attachment_types)
            
            # Save config to yaml file
            yaml_config.save()
            
            # Also update config in database
            ConfigService.set_config("security.max_login_attempts", max_login_attempts, "Maximum login attempts", "int")
            ConfigService.set_config("security.lockout_duration", lockout_duration, "Account lockout duration in seconds", "int")
            ConfigService.set_config("security.session_timeout", session_timeout, "Session timeout in seconds", "int")
            #ConfigService.set_config("security.password_hash_algorithm", password_hash_algorithm, "Password hash algorithm", "string")
            #ConfigService.set_config("security.csrf_protection", csrf_protection, "Enable CSRF protection", "bool")
            
            ConfigService.set_config("email_security.spam_filter_enabled", spam_filter_enabled, "Enable spam filtering", "bool")
            ConfigService.set_config("email_security.virus_scan_enabled", virus_scan_enabled, "Enable virus scanning", "bool")
            ConfigService.set_config("email_security.max_attachment_size", max_attachment_size, "Maximum attachment size in bytes", "int")
            ConfigService.set_config("email_security.allowed_attachment_types", allowed_attachment_types, "Allowed attachment types", "json")
            
            # Redirect with success message
            self.redirect("/admin/security?success=安全设置已成功保存")
        except Exception as e:
            # Log error using LoggerService
            from app.services.logger_service import LoggerService
            LoggerService.log_admin_action(
                user=self.current_user,
                action="update_security_settings",
                ip_address=self.request.remote_ip,
                description=f"Failed to update security settings",
                details=f"Error: {e}",
                status="error"
            )
            # Redirect with error message
            self.redirect("/admin/security?error=保存安全设置失败: " + str(e))