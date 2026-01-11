import tornado.web
import tornado.gen
import json
import logging
from app.controllers.user_controller import BaseHandler
from app.services.user_service import UserService

class ApiBaseHandler(BaseHandler):
    """Base handler for API endpoints"""
    
    def set_default_headers(self):
        """Set default headers for API responses"""
        self.set_header("Content-Type", "application/json")
    
    def write_error(self, status_code, **kwargs):
        """Write error responses in JSON format"""
        self.set_status(status_code)
        self.write({
            "success": False,
            "error": {
                "code": status_code,
                "message": self._reason
            }
        })
    
    def write_response(self, data, message="Success", status_code=200):
        """Write successful JSON response"""
        self.set_status(status_code)
        self.write({
            "success": True,
            "message": message,
            "data": data
        })
    
    def get_current_user(self):
        """Get current user from API token or session"""
        # Check for API token in headers or query params
        api_token = self.request.headers.get("Authorization", "").replace("Bearer ", "")
        if not api_token:
            api_token = self.get_argument("token", "")
        
        # Check for session cookie if no API token
        if not api_token:
            return super().get_current_user()
        
        # TODO: Implement API token validation
        # For now, we'll fall back to session-based authentication
        return super().get_current_user()

class ApiUserHandler(ApiBaseHandler):
    """API handler for user-related endpoints"""
    
    @tornado.web.authenticated
    def get(self, user_id=None):
        """Get user information or list of users"""
        if user_id:
            # Get specific user
            user = UserService.get_user_by_id(int(user_id))
            if not user:
                self.write_error(404, reason="User not found")
                return
            
            # Convert user to dict and remove sensitive fields
            user_dict = {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "full_name": user.full_name,
                "is_active": user.is_active,
                "is_admin": user.is_admin,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None
            }
            
            self.write_response(user_dict, "User retrieved successfully")
        else:
            # Get all users (admin only)
            if not self.current_user.is_admin:
                self.write_error(403, reason="Admin access required")
                return
            
            # TODO: Implement pagination and filtering
            # For now, return empty list
            self.write_response([], "Users retrieved successfully")
    
    def post(self):
        """Create new user (registration)"""
        try:
            # Parse request body
            data = json.loads(self.request.body)
        except json.JSONDecodeError:
            self.write_error(400, reason="Invalid JSON format")
            return
        
        # Validate required fields
        username = data.get("username")
        email = data.get("email")
        password = data.get("password")
        
        if not all([username, email, password]):
            self.write_error(400, reason="Missing required fields")
            return
        
        # Create user
        try:
            user = UserService.create_user(
                username=username,
                email=email,
                password=password,
                is_active=True,
                is_admin=False
            )
            
            # Return user info without sensitive fields
            user_dict = {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "full_name": user.full_name,
                "is_active": user.is_active,
                "is_admin": user.is_admin,
                "created_at": user.created_at.isoformat() if user.created_at else None
            }
            
            self.write_response(user_dict, "User created successfully", 201)
        except Exception as e:
            logging.error(f"Failed to create user: {e}")
            self.write_error(400, reason=str(e))
    
    @tornado.web.authenticated
    def put(self, user_id):
        """Update user information"""
        # Check if user is updating their own profile or is admin
        if int(user_id) != self.current_user.id and not self.current_user.is_admin:
            self.write_error(403, reason="Unauthorized to update this user")
            return
        
        try:
            # Parse request body
            data = json.loads(self.request.body)
        except json.JSONDecodeError:
            self.write_error(400, reason="Invalid JSON format")
            return
        
        # Update user
        try:
            user = UserService.update_user(int(user_id), **data)
            if not user:
                self.write_error(404, reason="User not found")
                return
            
            # Return updated user info
            user_dict = {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "full_name": user.full_name,
                "is_active": user.is_active,
                "is_admin": user.is_admin,
                "updated_at": user.updated_at.isoformat() if user.updated_at else None
            }
            
            self.write_response(user_dict, "User updated successfully")
        except Exception as e:
            logging.error(f"Failed to update user: {e}")
            self.write_error(400, reason=str(e))
    
    @tornado.web.authenticated
    def delete(self, user_id):
        """Delete user (admin only)"""
        if not self.current_user.is_admin:
            self.write_error(403, reason="Admin access required")
            return
        
        # TODO: Implement user deletion
        self.write_error(501, reason="Not implemented")

class ApiAuthHandler(ApiBaseHandler):
    """API handler for authentication endpoints"""
    
    def post(self):
        """User login"""
        try:
            # Parse request body
            data = json.loads(self.request.body)
        except json.JSONDecodeError:
            self.write_error(400, reason="Invalid JSON format")
            return
        
        username = data.get("username")
        password = data.get("password")
        
        if not all([username, password]):
            self.write_error(400, reason="Missing required fields")
            return
        
        # Authenticate user
        user = UserService.authenticate_user(username, password)
        
        if user:
            # Set secure cookie
            self.set_secure_cookie("user_id", str(user.id))
            
            # Return user info and token (TODO: Implement JWT token generation)
            user_dict = {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "full_name": user.full_name,
                "is_active": user.is_active,
                "is_admin": user.is_admin,
                "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None
            }
            
            self.write_response({
                "user": user_dict,
                "token": None  # TODO: Generate JWT token
            }, "Login successful")
        else:
            self.write_error(401, reason="Invalid username or password")
    
    @tornado.web.authenticated
    def delete(self):
        """User logout"""
        # Clear secure cookie
        self.clear_cookie("user_id")
        self.write_response({}, "Logout successful")

class ApiEmailHandler(ApiBaseHandler):
    """API handler for email-related endpoints"""
    
    @tornado.web.authenticated
    def get(self, email_id=None):
        """Get email information or list of emails"""
        from app.services.email_service import EmailService
        from app.utils.db import db
        
        if email_id:
            # Get specific email
            email = EmailService.get_email_by_id(email_id, self.current_user.id)
            if not email:
                self.write_error(404, reason="Email not found")
                return
            
            # Convert email to dict
            email_dict = {
                "id": email.id,
                "sender_id": email.sender_id,
                "sender_email": email.sender_email,
                "recipient": email.recipient,
                "recipient_id": email.recipient_id,
                "subject": email.subject,
                "body": email.body,
                "folder": email.folder,
                "is_read": email.is_read,
                "is_spam": email.is_spam,
                "delivery_status": email.delivery_status,
                "has_attachments": email.has_attachments,
                "attachments_size": email.attachments_size,
                "created_at": email.created_at.isoformat() if email.created_at else None,
                "sent_at": email.sent_at.isoformat() if email.sent_at else None,
                "read_at": email.read_at.isoformat() if email.read_at else None
            }
            
            self.write_response(email_dict, "Email retrieved successfully")
        else:
            # Check if this is a request for email count or latest emails
            action = self.get_argument("action", None)
            folder = self.get_argument("folder", "inbox")
            
            if action == "count":
                # Get email count by folder
                session = next(db.get_db())
                try:
                    from app.models.email import Email
                    
                    # Determine query based on folder type
                    if folder == "inbox":
                        # Inbox emails are those sent to the user
                        count = session.query(Email).filter(
                            Email.recipient_id == self.current_user.id,
                            Email.folder == folder
                        ).count()
                    elif folder == "sent":
                        # Sent emails are those sent by the user
                        count = session.query(Email).filter(
                            Email.sender_id == self.current_user.id,
                            Email.folder == folder
                        ).count()
                    elif folder in ["draft", "trash", "spam"]:
                        # These folders can contain both sent and received emails
                        count = session.query(Email).filter(
                            ((Email.sender_id == self.current_user.id) | (Email.recipient_id == self.current_user.id)),
                            Email.folder == folder
                        ).count()
                    else:
                        # Default to inbox
                        count = session.query(Email).filter(
                            Email.recipient_id == self.current_user.id,
                            Email.folder == "inbox"
                        ).count()
                    
                    self.write_response({
                        "count": count,
                        "folder": folder
                    }, "Email count retrieved successfully")
                finally:
                    session.close()
            elif action == "latest":
                # Get latest emails by folder
                limit = int(self.get_argument("limit", 20))
                emails = EmailService.get_emails_by_folder(self.current_user.id, folder, limit, offset=0)
                
                # Convert emails to list of dicts
                emails_list = []
                for email in emails:
                    emails_list.append({
                        "id": email.id,
                        "sender_id": email.sender_id,
                        "sender_email": email.sender_email,
                        "sender_name": getattr(email, 'sender_name', email.sender_email),  # Add sender_name if available
                        "recipient": email.recipient,
                        "subject": email.subject,
                        "body": email.body[:100] + "..." if email.body else None,  # Preview
                        "folder": email.folder,
                        "is_read": email.is_read,
                        "is_important": email.is_important,
                        "is_spam": email.is_spam,
                        "delivery_status": email.delivery_status,
                        "has_attachments": email.has_attachments,
                        "created_at": email.created_at.isoformat() if email.created_at else None,
                        "sent_at": email.sent_at.isoformat() if email.sent_at else None
                    })
                
                self.write_response({
                    "emails": emails_list,
                    "folder": folder,
                    "count": len(emails_list)
                }, "Latest emails retrieved successfully")
            else:
                # Get emails by folder (default behavior)
                limit = int(self.get_argument("limit", 50))
                offset = int(self.get_argument("offset", 0))
                
                emails = EmailService.get_emails_by_folder(self.current_user.id, folder, limit, offset)
                
                # Convert emails to list of dicts
                emails_list = []
                for email in emails:
                    emails_list.append({
                        "id": email.id,
                        "sender_id": email.sender_id,
                        "sender_email": email.sender_email,
                        "sender_name": getattr(email, 'sender_name', email.sender_email),  # Add sender_name if available
                        "recipient": email.recipient,
                        "subject": email.subject,
                        "body": email.body[:100] + "..." if email.body else None,  # Preview
                        "folder": email.folder,
                        "is_read": email.is_read,
                        "is_important": email.is_important,
                        "is_spam": email.is_spam,
                        "delivery_status": email.delivery_status,
                        "has_attachments": email.has_attachments,
                        "created_at": email.created_at.isoformat() if email.created_at else None
                    })
                
                self.write_response(emails_list, "Emails retrieved successfully")
    
    @tornado.web.authenticated
    def post(self):
        """Send email"""
        from app.services.email_service import EmailService
        
        try:
            # Parse request body
            data = json.loads(self.request.body)
        except json.JSONDecodeError:
            self.write_error(400, reason="Invalid JSON format")
            return
        
        # Validate required fields
        recipient = data.get("recipient")
        subject = data.get("subject")
        body = data.get("body")
        
        if not all([recipient, subject, body]):
            self.write_error(400, reason="Missing required fields")
            return
        
        # Send email
        try:
            email = EmailService.send_email(
                self.current_user.id,
                recipient,
                subject,
                body,
                attachments=data.get("attachments")
            )
            
            # Return email info
            email_dict = {
                "id": email.id,
                "sender_id": email.sender_id,
                "sender_email": email.sender_email,
                "recipient": email.recipient,
                "subject": email.subject,
                "body": email.body,
                "folder": email.folder,
                "delivery_status": email.delivery_status,
                "has_attachments": email.has_attachments,
                "created_at": email.created_at.isoformat() if email.created_at else None
            }
            
            self.write_response(email_dict, "Email sent successfully", 201)
        except Exception as e:
            logging.error(f"Failed to send email: {e}")
            self.write_error(500, reason=str(e))

class ApiContactHandler(ApiBaseHandler):
    """API handler for contact-related endpoints"""
    
    @tornado.web.authenticated
    def get(self, contact_id=None):
        """Get contact information or list of contacts"""
        from app.services.contact_service import ContactService
        
        if contact_id:
            # Get specific contact
            contact = ContactService.get_contact_by_id(contact_id, self.current_user.id)
            if not contact:
                self.write_error(404, reason="Contact not found")
                return
            
            # Convert contact to dict
            contact_dict = {
                "id": contact.id,
                "name": contact.name,
                "email": contact.email,
                "phone": contact.phone,
                "company": contact.company,
                "job_title": contact.job_title,
                "notes": contact.notes,
                "is_blacklisted": contact.is_blacklisted,
                "created_at": contact.created_at.isoformat() if contact.created_at else None,
                "updated_at": contact.updated_at.isoformat() if contact.updated_at else None
            }
            
            self.write_response(contact_dict, "Contact retrieved successfully")
        else:
            # Get all contacts
            search = self.get_argument("search", None)
            limit = int(self.get_argument("limit", 50))
            offset = int(self.get_argument("offset", 0))
            
            contacts = ContactService.get_contacts(self.current_user.id, limit, offset, search)
            
            # Convert contacts to list of dicts
            contacts_list = []
            for contact in contacts:
                contacts_list.append({
                    "id": contact.id,
                    "name": contact.name,
                    "email": contact.email,
                    "phone": contact.phone,
                    "company": contact.company,
                    "job_title": contact.job_title,
                    "is_blacklisted": contact.is_blacklisted,
                    "created_at": contact.created_at.isoformat() if contact.created_at else None
                })
            
            self.write_response(contacts_list, "Contacts retrieved successfully")
    
    @tornado.web.authenticated
    def post(self):
        """Create new contact"""
        from app.services.contact_service import ContactService
        
        try:
            # Parse request body
            data = json.loads(self.request.body)
        except json.JSONDecodeError:
            self.write_error(400, reason="Invalid JSON format")
            return
        
        # Validate required fields
        name = data.get("name")
        email = data.get("email")
        
        if not all([name, email]):
            self.write_error(400, reason="Missing required fields")
            return
        
        # Create contact
        try:
            contact = ContactService.create_contact(
                self.current_user.id,
                name,
                email,
                phone=data.get("phone"),
                company=data.get("company"),
                job_title=data.get("job_title"),
                notes=data.get("notes")
            )
            
            # Return contact info
            contact_dict = {
                "id": contact.id,
                "name": contact.name,
                "email": contact.email,
                "phone": contact.phone,
                "company": contact.company,
                "job_title": contact.job_title,
                "notes": contact.notes,
                "is_blacklisted": contact.is_blacklisted,
                "created_at": contact.created_at.isoformat() if contact.created_at else None
            }
            
            self.write_response(contact_dict, "Contact created successfully", 201)
        except Exception as e:
            logging.error(f"Failed to create contact: {e}")
            self.write_error(400, reason=str(e))
    
    @tornado.web.authenticated
    def put(self, contact_id):
        """Update contact"""
        from app.services.contact_service import ContactService
        
        try:
            # Parse request body
            data = json.loads(self.request.body)
        except json.JSONDecodeError:
            self.write_error(400, reason="Invalid JSON format")
            return
        
        # Update contact
        try:
            contact = ContactService.update_contact(contact_id, self.current_user.id, **data)
            if not contact:
                self.write_error(404, reason="Contact not found")
                return
            
            # Return updated contact info
            contact_dict = {
                "id": contact.id,
                "name": contact.name,
                "email": contact.email,
                "phone": contact.phone,
                "company": contact.company,
                "job_title": contact.job_title,
                "notes": contact.notes,
                "is_blacklisted": contact.is_blacklisted,
                "updated_at": contact.updated_at.isoformat() if contact.updated_at else None
            }
            
            self.write_response(contact_dict, "Contact updated successfully")
        except Exception as e:
            logging.error(f"Failed to update contact: {e}")
            self.write_error(400, reason=str(e))
    
    @tornado.web.authenticated
    def delete(self, contact_id):
        """Delete contact"""
        from app.services.contact_service import ContactService
        
        success = ContactService.delete_contact(contact_id, self.current_user.id)
        if success:
            self.write_response({}, "Contact deleted successfully")
        else:
            self.write_error(404, reason="Contact not found")