import tornado.web
import tornado.gen
import logging
from app.services.user_service import UserService

class BaseHandler(tornado.web.RequestHandler):
    """Base handler that provides common functionality for all handlers"""
    
    def _get_action_from_path(self, path, method):
        """Determine the action from the request path and method"""
        if path == '/':
            return 'home_page_access'
        elif path == '/login':
            return 'user_login' if method == 'POST' else 'page_access'
        elif path == '/logout':
            return 'user_logout'
        elif path == '/register':
            return 'user_register' if method == 'POST' else 'page_access'
        elif path == '/change_password':
            return 'user_change_password' if method == 'POST' else 'page_access'
        elif path == '/forgot_password':
            return 'user_forgot_password' if method == 'POST' else 'page_access'
        elif path == '/reset_password':
            return 'user_reset_password' if method == 'POST' else 'page_access'
        elif path.startswith('/admin/users/edit'):
            return 'admin_edit_user' if method == 'POST' else 'page_access'
        elif path.startswith('/admin/users/delete'):
            return 'admin_delete_user'
        elif path == '/admin/security':
            return 'admin_update_security_settings' if method == 'POST' else 'page_access'
        elif path.startswith('/admin'):
            return 'admin_page_access'
        elif path.startswith('/email'):
            if path == '/email/compose':
                return 'email_compose' if method == 'POST' else 'page_access'
            elif path.startswith('/email/view'):
                return 'email_view'
            elif path.startswith('/email/delete'):
                return 'email_delete'
            else:
                return 'email_page_access'
        elif path.startswith('/contacts'):
            if path == '/contacts/add':
                return 'contact_add' if method == 'POST' else 'page_access'
            elif path.startswith('/contacts/edit'):
                return 'contact_edit' if method == 'POST' else 'page_access'
            elif path.startswith('/contacts/delete'):
                return 'contact_delete'
            else:
                return 'contact_page_access'
        else:
            return 'page_access'
    
    def prepare(self):
        """Prepare the request, logging page access"""
        from app.services.logger_service import LoggerService
        
        # Get request details
        request_path = self.request.path
        ip_address = self.request.remote_ip
        user = self.get_current_user()
        method = self.request.method
        
        # Determine log type and status
        log_status = "success"
        
        # Determine the action based on path and method
        action = self._get_action_from_path(request_path, method)
        
        # List of paths that are allowed for unauthenticated users
        allowed_paths = [
            '/login', '/register', '/forgot_password', '/reset_password', '/'
        ]
        
        # Determine if this is a page that requires authentication
        requires_auth = True
        if request_path in allowed_paths:
            requires_auth = False
        # Also check for paths that start with reset_password (which has token parameter)
        elif request_path.startswith('/reset_password'):
            requires_auth = False
        
        # Log page access based on user role and path
        if user:
            # User is authenticated
            if request_path.startswith('/admin') and not user.is_admin:
                # Unauthorized admin access attempt by regular user
                LoggerService.log_security_alert(
                    user=user,
                    action=action,
                    ip_address=ip_address,
                    description=f"Unauthorized admin access attempt to page: {request_path}",
                    details=f"Path: {request_path}, Method: {method}",
                    status="warning"
                )
            elif user.is_admin:
                # Admin user accessing any page
                LoggerService.log_admin_action(
                    user=user,
                    action=action,
                    ip_address=ip_address,
                    description=f"Accessed page: {request_path}",
                    details=f"Path: {request_path}, Method: {method}",
                    status=log_status
                )
            else:
                # Regular user accessing allowed page
                LoggerService.log_user_action(
                    user=user,
                    action=action,
                    ip_address=ip_address,
                    description=f"Accessed page: {request_path}",
                    details=f"Path: {request_path}, Method: {method}",
                    status=log_status
                )
        else:
            # User is not authenticated
            if requires_auth:
                # Unauthorized access attempt to protected page
                LoggerService.log_security_alert(
                    action=action,
                    ip_address=ip_address,
                    description=f"Unauthorized access attempt to page: {request_path}",
                    details=f"Path: {request_path}, Method: {method}",
                    status="warning"
                )
            # Do not log security alert for allowed paths like /login, /register, etc.
        
    def get_current_user(self):
        """Get the current user from the session"""
        user_id = self.get_secure_cookie("user_id")
        if not user_id:
            return None
        
        # Get user using UserService
        return UserService.get_user_by_id(int(user_id))

class HomeHandler(BaseHandler):
    """Home page handler"""
    
    @tornado.web.authenticated
    def get(self):
        from app.services.email_service import EmailService
        from app.services.contact_service import ContactService
        
        # Get current user ID
        user_id = self.current_user.id
        
        # Get email counts for each folder
        email_counts = {
            'inbox': EmailService.get_email_count_by_folder(user_id, 'inbox'),
            'sent': EmailService.get_email_count_by_folder(user_id, 'sent'),
            'draft': EmailService.get_email_count_by_folder(user_id, 'draft')
        }
        
        # Get contacts count
        contacts_count = ContactService.get_contacts_count(user_id)
        
        # Get recent emails
        recent_emails = EmailService.get_recent_emails(user_id)
        
        from datetime import datetime
        
        self.render(
            "home.html", 
            user=self.current_user,
            email_counts=email_counts,
            contacts_count=contacts_count,
            recent_emails=recent_emails,
            datetime=datetime
        )

class LoginHandler(BaseHandler):
    """User login handler"""
    
    def get(self):
        next_url = self.get_argument("next", "/")
        
        # Check if password was changed
        password_changed = self.get_secure_cookie("password_changed")
        if password_changed:
            # Clear the cookie
            self.clear_cookie("password_changed")
            self.render("login.html", error="", success="密码已成功修改，请重新登录", next=next_url)
        else:
            self.render("login.html", error="", success="None", next=next_url)
    
    def post(self):
        username = self.get_argument("username", "")
        password = self.get_argument("password", "")
        next_url = self.get_argument("next", "/")
        
        # Validate input
        if not username or not password:
            self.render("login.html", error="Please enter both username and password", success="", next=next_url)
            return
        
        # Authenticate user using UserService
        user_id = UserService.authenticate_user(username, password)
        
        if user_id:
            # Set secure cookie
            self.set_secure_cookie("user_id", str(user_id))
            
            # Get user object for logging
            user = UserService.get_user_by_id(user_id)
            
            # Log login using LoggerService
            from app.services.logger_service import LoggerService
            LoggerService.log_user_action(
                user=user,
                action="user_login",
                ip_address=self.request.remote_ip,
                description=f"User {username} logged in successfully",
                details=f"Username: {username}",
                status="success"
            )
            
            logging.info(f"User {username} logged in successfully")
            self.redirect(next_url)
        else:
            self.render("login.html", error="用户名或密码错误", success="None", next=next_url)

class LogoutHandler(BaseHandler):
    """User logout handler"""
    
    def get(self):
        self.clear_cookie("user_id")
        logging.info(f"User {self.current_user.username if self.current_user else 'unknown'} logged out")
        self.redirect("/login")

class RegisterHandler(BaseHandler):
    """User registration handler"""
    
    def get(self):
        self.render("register.html", error="", success="")
    
    def post(self):
        username = self.get_argument("username", "")
        email = self.get_argument("email", "")
        password = self.get_argument("password", "")
        confirm_password = self.get_argument("confirm_password", "")
        
        # Validate input
        if not all([username, email, password, confirm_password]):
            self.render("register.html", error="Please fill in all fields", success="")
            return
        
        if password != confirm_password:
            self.render("register.html", error="Passwords do not match", success="")
            return
        
        if len(password) < 8:
            self.render("register.html", error="Password must be at least 8 characters long", success="")
            return
        
        # Check if username or email already exists
        existing_user = UserService.get_user_by_username(username)
        if existing_user:
            self.render("register.html", error="Username already exists", success="")
            return
        
        existing_email = UserService.get_user_by_email(email)
        if existing_email:
            self.render("register.html", error="Email already exists", success="")
            return
        
        # Create new user using UserService
        try:
            new_user = UserService.create_user(
                username=username,
                email=email,
                password=password,
                is_active=True,
                is_admin=False
            )
            
            logging.info(f"New user registered: {username}")
            
            # Auto-login after registration
            self.set_secure_cookie("user_id", str(new_user.id))
            self.redirect("/")
        except Exception as e:
            logging.error(f"Failed to register user {username}: {e}")
            self.render("register.html", error="Failed to register user. Please try again later.", success="")

class ForgotPasswordHandler(BaseHandler):
    """Forgot password handler"""
    
    def get(self):
        self.render("forgot_password.html", error="", success="")
    
    def post(self):
        email = self.get_argument("email", "")
        
        if not email:
            self.render("forgot_password.html", error="Please enter your email address", success="")
            return
        
        # Generate reset token and update user record
        success = UserService.reset_password(email)
        
        # Show success message regardless of whether email exists for security reasons
        self.render("forgot_password.html", error="", success="A password reset link has been sent to your email")

class ResetPasswordHandler(BaseHandler):
    """Reset password handler"""
    
    def get(self, token):
        # Verify reset token
        user = UserService.verify_reset_token(token)
        
        if not user:
            self.render("reset_password.html", error="Invalid or expired reset token", success="", token=token)
            return
        
        self.render("reset_password.html", error="", success="", token=token)
    
    def post(self, token):
        # Get password input
        new_password = self.get_argument("new_password", "")
        confirm_password = self.get_argument("confirm_password", "")
        
        # Validate input
        if not new_password or not confirm_password:
            self.render("reset_password.html", error="Please fill in all fields", success="", token=token)
            return
        
        if new_password != confirm_password:
            self.render("reset_password.html", error="Passwords do not match", success="", token=token)
            return
        
        if len(new_password) < 8:
            self.render("reset_password.html", error="Password must be at least 8 characters long", success="", token=token)
            return
        
        # Update password using the token
        success = UserService.update_password_with_token(token, new_password)
        
        if success:
            self.render("reset_password.html", error="", success="Password has been reset successfully. You can now log in with your new password.", token=token)
        else:
            self.render("reset_password.html", error="Invalid or expired reset token", success="", token=token)

class ChangePasswordHandler(BaseHandler):
    """Change password handler for logged-in users"""
    
    @tornado.web.authenticated
    def get(self):
        self.render("change_password.html", error="", success="")
    
    @tornado.web.authenticated
    def post(self):
        old_password = self.get_argument("old_password", "")
        new_password = self.get_argument("new_password", "")
        confirm_password = self.get_argument("confirm_password", "")
        
        # Validate input
        if not all([old_password, new_password, confirm_password]):
            self.render("change_password.html", error="Please fill in all fields", success="")
            return
        
        if new_password != confirm_password:
            self.render("change_password.html", error="Passwords do not match", success="")
            return
        
        if len(new_password) < 8:
            self.render("change_password.html", error="Password must be at least 8 characters long", success="")
            return
        
        # Change password using UserService
        success = UserService.change_password(self.current_user.id, old_password, new_password)
        
        if success:
            # Clear user cookie and redirect to login page for security
            self.clear_cookie("user_id")
            logging.info(f"User {self.current_user.username} changed password and was logged out")
            # Set success message in cookie to display on login page
            self.set_secure_cookie("password_changed", "true")
            self.redirect("/login")
        else:
            self.render("change_password.html", error="Old password is incorrect", success="")

class ProfileHandler(BaseHandler):
    """User profile handler"""
    
    @tornado.web.authenticated
    def get(self):
        self.render("profile.html", user=self.current_user)