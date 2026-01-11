import tornado.ioloop
import tornado.web
import tornado.httpserver
import logging
import os
from tornado.options import define, options

from app.utils.config_loader import config
from app.utils.db import db
from app.controllers import (user_controller, email_controller, 
                           contact_controller, admin_controller, 
                           message_controller, api_controller)

# Define command line options
define("port", default=config.get('app.port', 8080), help="Run on the given port", type=int)
define("debug", default=config.get('app.debug', True), help="Run in debug mode", type=bool)

def setup_logging():
    """Set up logging configuration"""
    log_config = config.get('logging', {})
    log_file = log_config.get('file_path', './app/logs/app.log')
    log_level = getattr(logging, log_config.get('level', 'INFO').upper())
    
    # Ensure log directory exists
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    # Configure logging
    logging.basicConfig(
        level=log_level,
        format=log_config.get('format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s'),
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )

class Application(tornado.web.Application):
    def __init__(self):
        # Define application settings
        settings = {
            "debug": options.debug,
            "cookie_secret": config.get('app.cookie_secret', 'default-secret-key'),
            "xsrf_cookies": config.get('app.xsrf_cookies', True),
            "login_url": config.get('app.login_url', '/login'),
            "static_path": os.path.join(os.path.dirname(__file__), "static"),
            "template_path": os.path.join(os.path.dirname(__file__), "templates"),
        }
        
        # Define URL routes
        handlers = [
            # User Authentication Routes
            (r"/", user_controller.HomeHandler),
            (r"/login", user_controller.LoginHandler),
            (r"/logout", user_controller.LogoutHandler),
            (r"/register", user_controller.RegisterHandler),
            (r"/forgot-password", user_controller.ForgotPasswordHandler),
            (r"/reset-password/([0-9a-zA-Z_\-]+)", user_controller.ResetPasswordHandler),
            (r"/profile", user_controller.ProfileHandler),
            (r"/change-password", user_controller.ChangePasswordHandler),
            
            # Email Routes
            (r"/email/inbox", email_controller.InboxHandler),
            (r"/email/sent", email_controller.SentHandler),
            (r"/email/draft", email_controller.DraftHandler),
            (r"/email/trash", email_controller.TrashHandler),
            (r"/email/spam", email_controller.SpamHandler),
            (r"/email/compose", email_controller.ComposeHandler),
            (r"/email/save-draft", email_controller.ComposeHandler),
            (r"/email/view/([0-9]+)", email_controller.ViewEmailHandler),
            (r"/email/delete/([0-9]+)", email_controller.DeleteEmailHandler),
            (r"/email/mark-as-read/([0-9]+)", email_controller.MarkAsReadHandler),
            (r"/email/mark-as-unread/([0-9]+)", email_controller.MarkAsUnreadHandler),
            (r"/email/mark-as-important/([0-9]+)", email_controller.MarkAsImportantHandler),
            (r"/email/mark-as-not-important/([0-9]+)", email_controller.MarkAsNotImportantHandler),
            (r"/email/mark-all-as-read", email_controller.MarkAllAsReadHandler),
            (r"/email/empty-inbox", email_controller.EmptyInboxHandler),
            (r"/email/restore-selected", email_controller.RestoreSelectedHandler),
            (r"/email/restore/([0-9]+)", email_controller.RestoreEmailHandler),
            (r"/email/permanently-delete-all", email_controller.PermanentlyDeleteAllEmailsHandler),
            (r"/email/remove-attachment/([0-9]+)", email_controller.RemoveAttachmentHandler),
            (r"/email/download-attachment/([0-9]+)", email_controller.DownloadAttachmentHandler),
            
            # Contact Routes
            (r"/contacts", contact_controller.ContactsHandler),
            (r"/contacts/add", contact_controller.AddContactHandler),
            (r"/contacts/edit/([0-9]+)", contact_controller.EditContactHandler),
            (r"/contacts/delete/([0-9]+)", contact_controller.DeleteContactHandler),
            (r"/contacts/blacklist", contact_controller.BlacklistHandler),
            (r"/contacts/toggle-blacklist/([0-9]+)", contact_controller.BlacklistHandler),
            
            # Message Routes
            (r"/messages", message_controller.MessagesHandler),
            (r"/messages/mark-as-read/([0-9]+)", message_controller.MarkAsReadHandler),
            (r"/messages/delete/([0-9]+)", message_controller.DeleteMessageHandler),
            (r"/messages/batch/action", message_controller.BatchActionHandler),
            
            # Admin Routes
            (r"/admin", admin_controller.AdminHomeHandler),
            (r"/admin/users", admin_controller.UserManagementHandler),
            (r"/admin/users/edit/([0-9]+)", admin_controller.EditUserHandler),
            (r"/admin/users/delete/([0-9]+)", admin_controller.DeleteUserHandler),
            (r"/admin/logs", admin_controller.LogsHandler),
            (r"/admin/security", admin_controller.SecurityHandler),
            
            # API Routes
            (r"/api/auth", api_controller.ApiAuthHandler),
            (r"/api/users", api_controller.ApiUserHandler),
            (r"/api/users/([0-9]+)", api_controller.ApiUserHandler),
            (r"/api/emails", api_controller.ApiEmailHandler),
            (r"/api/emails/([0-9]+)", api_controller.ApiEmailHandler),
            (r"/api/contacts", api_controller.ApiContactHandler),
            (r"/api/contacts/([0-9]+)", api_controller.ApiContactHandler),
        ]
        
        # Initialize parent class
        super(Application, self).__init__(handlers, **settings)
        
        # Initialize database connection
        self.db = db
        
        # Create database tables if they don't exist
        try:
            db.create_tables()
            logging.info("Database tables created successfully")
            
            # Load initial configurations from YAML file into database
            from app.services.config_service import ConfigService
            ConfigService.load_initial_configs()
            
            # Start backup scheduler
            from app.services.backup_service import BackupService
            BackupService.start_backup_scheduler()
        except Exception as e:
            logging.error(f"Failed to create database tables: {e}")
            raise

def main():
    """Main function to start the application"""
    # Parse command line options
    tornado.options.parse_command_line()
    
    # Set up logging
    setup_logging()
    
    # Create application instance
    app = Application()
    
    # Create HTTP server
    server = tornado.httpserver.HTTPServer(app)
    
    # Start server
    server.listen(options.port)
    logging.info(f"Starting server on port {options.port}")
    logging.info(f"Application debug mode: {options.debug}")
    
    # Start IOLoop
    tornado.ioloop.IOLoop.current().start()

if __name__ == "__main__":
    main()