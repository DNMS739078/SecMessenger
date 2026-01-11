import tornado.web
import logging
from app.controllers.user_controller import BaseHandler
from app.services.email_service import EmailService
from app.models.email import Email

class InboxHandler(BaseHandler):
    """Inbox email handler"""
    
    @tornado.web.authenticated
    def get(self):
        # Get current page from request arguments, default to 1
        current_page = int(self.get_argument("page", 1))
        # Items per page
        per_page = 20
        
        # Calculate offset
        offset = (current_page - 1) * per_page
        
        # Get inbox emails for current user with pagination
        emails = EmailService.get_emails_by_folder(
            self.current_user.id, 
            folder='inbox',
            limit=per_page,
            offset=offset
        )
        
        # Get total count of emails to calculate total pages
        from app.utils.db import db
        session = next(db.get_db())
        total_emails = session.query(Email).filter(
            Email.recipient_id == self.current_user.id,
            Email.folder == 'inbox'
        ).count()
        
        # Calculate total pages
        total_pages = (total_emails + per_page - 1) // per_page
        
        self.render(
            "email/inbox.html", 
            user=self.current_user, 
            emails=emails,
            current_page=current_page,
            total_pages=total_pages
        )

class SentHandler(BaseHandler):
    """Sent email handler"""
    
    @tornado.web.authenticated
    def get(self):
        # Get current page from request arguments, default to 1
        current_page = int(self.get_argument("page", 1))
        # Items per page
        per_page = 20
        
        # Calculate offset
        offset = (current_page - 1) * per_page
        
        # Get sent emails for current user with pagination
        emails = EmailService.get_emails_by_folder(
            self.current_user.id, 
            folder='sent',
            limit=per_page,
            offset=offset
        )
        
        # Get total count of emails to calculate total pages
        from app.utils.db import db
        session = next(db.get_db())
        total_emails = session.query(Email).filter(
            Email.sender_id == self.current_user.id,
            Email.folder == 'sent'
        ).count()
        
        # Calculate total pages
        total_pages = (total_emails + per_page - 1) // per_page
        
        self.render(
            "email/sent.html", 
            user=self.current_user, 
            emails=emails,
            current_page=current_page,
            total_pages=total_pages
        )

class DraftHandler(BaseHandler):
    """Draft email handler"""
    
    @tornado.web.authenticated
    def get(self):
        # Get current page from request arguments, default to 1
        current_page = int(self.get_argument("page", 1))
        # Items per page
        per_page = 20
        
        # Calculate offset
        offset = (current_page - 1) * per_page
        
        # Get draft emails for current user with pagination
        emails = EmailService.get_emails_by_folder(
            self.current_user.id, 
            folder='draft',
            limit=per_page,
            offset=offset
        )
        
        # Get total count of emails to calculate total pages
        from app.utils.db import db
        session = next(db.get_db())
        total_emails = session.query(Email).filter(
            ((Email.sender_id == self.current_user.id) | (Email.recipient_id == self.current_user.id)),
            Email.folder == 'draft'
        ).count()
        
        # Calculate total pages
        total_pages = (total_emails + per_page - 1) // per_page
        
        self.render(
            "email/draft.html", 
            user=self.current_user, 
            emails=emails,
            current_page=current_page,
            total_pages=total_pages
        )

class TrashHandler(BaseHandler):
    """Trash email handler"""
    
    @tornado.web.authenticated
    def get(self):
        # Get current page from request arguments, default to 1
        current_page = int(self.get_argument("page", 1))
        # Items per page
        per_page = 20
        
        # Calculate offset
        offset = (current_page - 1) * per_page
        
        # Get trash emails for current user with pagination
        emails = EmailService.get_emails_by_folder(
            self.current_user.id, 
            folder='trash',
            limit=per_page,
            offset=offset
        )
        
        # Get total count of emails to calculate total pages
        from app.utils.db import db
        session = next(db.get_db())
        total_emails = session.query(Email).filter(
            ((Email.sender_id == self.current_user.id) | (Email.recipient_id == self.current_user.id)),
            Email.folder == 'trash'
        ).count()
        
        # Calculate total pages
        total_pages = (total_emails + per_page - 1) // per_page
        
        self.render(
            "email/trash.html", 
            user=self.current_user, 
            emails=emails,
            current_page=current_page,
            total_pages=total_pages
        )

class SpamHandler(BaseHandler):
    """Spam email handler"""
    
    @tornado.web.authenticated
    def get(self):
        # Get current page from request arguments, default to 1
        current_page = int(self.get_argument("page", 1))
        # Items per page
        per_page = 20
        
        # Calculate offset
        offset = (current_page - 1) * per_page
        
        # Get spam emails for current user with pagination
        emails = EmailService.get_emails_by_folder(
            self.current_user.id, 
            folder='spam',
            limit=per_page,
            offset=offset
        )
        
        # Get total count of emails to calculate total pages
        from app.utils.db import db
        session = next(db.get_db())
        total_emails = session.query(Email).filter(
            ((Email.sender_id == self.current_user.id) | (Email.recipient_id == self.current_user.id)),
            Email.folder == 'spam'
        ).count()
        
        # Calculate total pages
        total_pages = (total_emails + per_page - 1) // per_page
        
        self.render(
            "email/spam.html", 
            user=self.current_user, 
            emails=emails,
            current_page=current_page,
            total_pages=total_pages
        )

class ComposeHandler(BaseHandler):
    """Compose email handler"""
    
    @tornado.web.authenticated
    def get(self):
        draft_id = self.get_argument("draft_id", None)
        email = None
        
        if draft_id:
            # Get draft email using EmailService
            email = EmailService.get_email_by_id(draft_id, self.current_user.id)
        
        self.render("email/compose.html", user=self.current_user, email=email, error="", success="", draft_id=draft_id)
    
    @tornado.web.authenticated
    def post(self):
        recipient = self.get_argument("recipient", "")
        subject = self.get_argument("subject", "")
        body = self.get_argument("body", "")
        save_as_draft = self.get_argument("save_as_draft", None)
        draft_id = self.get_argument("draft_id", None)
        tags = self.get_argument("tags", None)
        scheduled_send_time = self.get_argument("scheduled_send_time", None)
        
        # Handle attachments
        attachments = []
        if "attachments" in self.request.files:
            for file in self.request.files["attachments"]:
                # Skip empty files
                if not file["body"]:
                    continue
                
                # Convert to EmailService format
                attachments.append({
                    'filename': file["filename"],
                    'content_type': file["content_type"],
                    'content': file["body"]
                })
        
        # Validate input
        if not recipient or not body:
            self.render("email/compose.html", user=self.current_user, email=None, error="Please enter recipient and email body", success="", draft_id=draft_id)
            return
        
        # Parse scheduled send time if provided
        scheduled_datetime = None
        if scheduled_send_time:
            try:
                from datetime import datetime
                scheduled_datetime = datetime.strptime(scheduled_send_time, "%Y-%m-%dT%H:%M")
            except ValueError:
                self.render("email/compose.html", user=self.current_user, email=None, error="Invalid scheduled send time format", success="", draft_id=draft_id)
                return
        
        try:
            # Send email using EmailService
            EmailService.send_email(
                sender_id=self.current_user.id,
                recipient=recipient,
                subject=subject,
                body=body,
                attachments=attachments,
                save_as_draft=save_as_draft is not None,
                draft_id=draft_id,
                tags=tags,
                scheduled_send_time=scheduled_datetime
            )
            
            logging.info(f"Email {'saved as draft' if save_as_draft else 'sent/scheduled'} by user {self.current_user.username}")
            
            if save_as_draft:
                self.redirect("/email/draft")
            else:
                self.redirect("/email/sent")
        except Exception as e:
            logging.error(f"Failed to send email: {e}")
            self.render("email/compose.html", user=self.current_user, email=None, error="Failed to send email. Please try again.", success="", draft_id=draft_id)

class ViewEmailHandler(BaseHandler):
    """View email handler"""
    
    @tornado.web.authenticated
    def get(self, email_id):
        # Get email by ID using EmailService
        email = EmailService.get_email_by_id(email_id, self.current_user.id)
        
        if not email:
            raise tornado.web.HTTPError(404, "Email not found")
        
        # Mark email as read if it's in inbox and not already read
        if email.recipient_id == self.current_user.id and not email.is_read:
            EmailService.mark_email_as_read(email_id, self.current_user.id)
        
        self.render("email/view.html", user=self.current_user, email=email)

class DeleteEmailHandler(BaseHandler):
    """Delete email handler"""
    
    @tornado.web.authenticated
    def post(self, email_id):
        # Get the email first to check its folder
        email = EmailService.get_email_by_id(email_id, self.current_user.id)
        if not email:
            raise tornado.web.HTTPError(404, "Email not found")
        
        # Check if it's a draft - drafts should be permanently deleted
        is_draft = email.folder == 'draft'
        
        # Check if it's a permanent delete request
        permanent = self.get_argument("permanent", "false").lower() == "true" or is_draft
        
        if permanent:
            # Permanently delete email
            if not EmailService.permanently_delete_email(email_id, self.current_user.id):
                raise tornado.web.HTTPError(404, "Email not found")
            
            logging.info(f"Email {email_id} permanently deleted by user {self.current_user.username}")
        else:
            # Delete email (move to trash) using EmailService
            if not EmailService.delete_email(email_id, self.current_user.id):
                raise tornado.web.HTTPError(404, "Email not found")
            
            logging.info(f"Email {email_id} moved to trash by user {self.current_user.username}")
        
        self.redirect(self.request.headers.get("Referer", "/email/inbox"))

class PermanentlyDeleteAllEmailsHandler(BaseHandler):
    """Permanently delete all emails in trash handler"""
    
    @tornado.web.authenticated
    def post(self):
        # Permanently delete all emails in trash
        result = EmailService.permanently_delete_all_emails(self.current_user.id)
        
        logging.info(f"Permanently deleted {result} emails from trash for user {self.current_user.username}")
        self.write({"success": True, "message": f"已永久删除 {result} 封邮件"})

class MarkAsReadHandler(BaseHandler):
    """Mark email as read handler"""
    
    @tornado.web.authenticated
    def post(self, email_id):
        # Mark email as read using EmailService
        if not EmailService.mark_email_as_read(email_id, self.current_user.id):
            raise tornado.web.HTTPError(404, "Email not found")
        
        logging.info(f"Email {email_id} marked as read by user {self.current_user.username}")
        self.redirect(self.request.headers.get("Referer", "/email/inbox"))

class MarkAsUnreadHandler(BaseHandler):
    """Mark email as unread handler"""
    
    @tornado.web.authenticated
    def post(self, email_id):
        # Mark email as unread using EmailService
        if not EmailService.mark_email_as_unread(email_id, self.current_user.id):
            raise tornado.web.HTTPError(404, "Email not found")
        
        logging.info(f"Email {email_id} marked as unread by user {self.current_user.username}")
        # 直接跳回收件箱，避免ViewEmailHandler将其标记回已读
        self.redirect("/email/inbox")

class MarkAsImportantHandler(BaseHandler):
    """Mark email as important handler"""
    
    @tornado.web.authenticated
    def post(self, email_id):
        # Mark email as important using EmailService
        if not EmailService.mark_email_as_important(email_id, self.current_user.id):
            raise tornado.web.HTTPError(404, "Email not found")
        
        logging.info(f"Email {email_id} marked as important by user {self.current_user.username}")
        self.redirect(self.request.headers.get("Referer", "/email/inbox"))

class MarkAsNotImportantHandler(BaseHandler):
    """Mark email as not important handler"""
    
    @tornado.web.authenticated
    def post(self, email_id):
        # Mark email as not important using EmailService
        if not EmailService.mark_email_as_not_important(email_id, self.current_user.id):
            raise tornado.web.HTTPError(404, "Email not found")
        
        logging.info(f"Email {email_id} marked as not important by user {self.current_user.username}")
        self.redirect(self.request.headers.get("Referer", "/email/inbox"))

class RemoveAttachmentHandler(BaseHandler):
    """Handler for removing attachments from emails"""
    
    @tornado.web.authenticated
    def post(self, attachment_id):
        """Remove attachment by ID"""
        from app.models.attachment import Attachment
        from app.utils.db import db
        
        session = next(db.get_db())
        try:
            # Get attachment
            attachment = session.query(Attachment).filter(
                Attachment.id == int(attachment_id)
            ).first()
            
            if not attachment:
                self.write({"success": False, "error": "Attachment not found"})
                return
            
            # Get email
            from app.models.email import Email
            email = session.query(Email).filter(
                Email.id == attachment.email_id,
                Email.sender_id == self.current_user.id
            ).first()
            
            if not email:
                self.write({"success": False, "error": "Email not found or you don't have permission to modify it"})
                return
            
            # Delete attachment file if it exists
            import os
            if os.path.exists(attachment.file_path):
                os.remove(attachment.file_path)
            
            # Delete attachment record from database
            session.delete(attachment)
            
            # Update email has_attachments flag
            attachments = session.query(Attachment).filter(
                Attachment.email_id == email.id
            ).all()
            email.has_attachments = len(attachments) > 0
            
            session.commit()
            
            logging.info(f"Attachment {attachment_id} removed from email {email.id} by user {self.current_user.username}")
            self.write({"success": True, "message": "Attachment removed successfully"})
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to remove attachment {attachment_id}: {e}")
            self.write({"success": False, "error": "Failed to remove attachment"})

class MarkAllAsReadHandler(BaseHandler):
    """Mark all emails as read handler"""
    
    @tornado.web.authenticated
    def post(self):
        """Mark all emails in inbox as read"""
        try:
            folder = self.get_argument("folder", "inbox")
            result = EmailService.mark_all_emails_as_read(self.current_user.id, folder)
            logging.info(f"Marked {result} emails as read for user {self.current_user.username}")
            self.write({"success": True, "message": f"已将 {result} 封邮件标记为已读"})
        except Exception as e:
            logging.error(f"Failed to mark all emails as read: {e}")
            self.write({"success": False, "error": "标记全部为已读失败"})

class EmptyInboxHandler(BaseHandler):
    """Empty inbox handler"""
    
    @tornado.web.authenticated
    def post(self):
        """Empty inbox by moving all emails to trash"""
        try:
            folder = self.get_argument("folder", "inbox")
            
            if folder == 'draft':
                # Permanently delete all draft emails
                result = EmailService.permanently_delete_all_emails(self.current_user.id, folder=folder)
                logging.info(f"Permanently deleted {result} draft emails for user {self.current_user.username}")
                self.write({"success": True, "message": f"已永久删除 {result} 封草稿"})
            else:
                # Move emails to trash for other folders
                result = EmailService.empty_inbox(self.current_user.id, folder)
                logging.info(f"Moved {result} emails to trash for user {self.current_user.username}")
                self.write({"success": True, "message": f"已将 {result} 封邮件移至垃圾箱"})
        except Exception as e:
            logging.error(f"Failed to empty {folder} folder: {e}")
            self.write({"success": False, "error": "清空文件夹失败"})

class RestoreSelectedHandler(BaseHandler):
    """Restore selected emails handler"""
    
    @tornado.web.authenticated
    def post(self):
        """Restore selected emails from trash"""
        try:
            # Get email IDs from request - use get_arguments to handle array format
            email_ids = self.get_arguments("email_ids")
            
            # Log the received email_ids for debugging
            logging.info(f"Received email_ids: {email_ids}")
            
            # Process email_ids to handle comma-separated strings
            processed_ids = []
            for id_item in email_ids:
                id_item = str(id_item).strip()
                if id_item:
                    if ',' in id_item:
                        # Split comma-separated string into individual IDs
                        processed_ids.extend([id.strip() for id in id_item.split(',') if id.strip()])
                    else:
                        processed_ids.append(id_item)
            
            # Check if we have any processed email IDs
            if not processed_ids:
                # Try to get email_ids as a single string and split it
                email_ids_str = self.get_argument("email_ids", "")
                if email_ids_str:
                    if email_ids_str.startswith('[') and email_ids_str.endswith(']'):
                        # JSON array format
                        import json
                        processed_ids = [str(id).strip() for id in json.loads(email_ids_str) if str(id).strip()]
                    elif ',' in email_ids_str:
                        # Comma-separated string
                        processed_ids = [id.strip() for id in email_ids_str.split(',') if id.strip()]
                    else:
                        # Single email ID
                        processed_ids = [email_ids_str.strip()]
                else:
                    self.write({"success": False, "error": "No emails selected"})
                    return
            
            # Restore each email
            restored_count = 0
            for email_id in processed_ids:
                if email_id:
                    if EmailService.move_email_to_folder(email_id, self.current_user.id, 'inbox'):
                        restored_count += 1
            
            logging.info(f"Restored {restored_count} emails from trash for user {self.current_user.username}")
            self.write({"success": True, "message": f"已恢复 {restored_count} 封邮件"})
        except Exception as e:
            logging.error(f"Failed to restore selected emails: {e}")
            self.write({"success": False, "error": str(e)})
        except tornado.web.HTTPError:
            # Re-raise HTTP errors
            raise

class RestoreEmailHandler(BaseHandler):
    """Restore a single email handler"""
    
    @tornado.web.authenticated
    def post(self, email_id):
        """Restore a single email from trash"""
        try:
            if EmailService.move_email_to_folder(email_id, self.current_user.id, 'inbox'):
                logging.info(f"Restored email {email_id} from trash for user {self.current_user.username}")
                self.redirect(self.request.headers.get("Referer", "/email/trash"))
            else:
                raise tornado.web.HTTPError(404, "Email not found")
        except Exception as e:
            logging.error(f"Failed to restore email {email_id}: {e}")
            raise tornado.web.HTTPError(500, "Failed to restore email")

class DownloadAttachmentHandler(BaseHandler):
    """Handler for downloading attachments"""
    
    @tornado.web.authenticated
    def get(self, attachment_id):
        """Download an attachment by ID"""
        from app.models.attachment import Attachment
        from app.utils.db import db
        
        session = next(db.get_db())
        try:
            # Get the attachment
            attachment = session.query(Attachment).filter(
                Attachment.id == int(attachment_id)
            ).first()
            
            if not attachment:
                raise tornado.web.HTTPError(404, "Attachment not found")
            
            # Get the email to verify permissions
            from app.models.email import Email
            email = session.query(Email).filter(
                Email.id == attachment.email_id,
                ((Email.sender_id == self.current_user.id) | (Email.recipient_id == self.current_user.id))
            ).first()
            
            if not email:
                raise tornado.web.HTTPError(403, "You don't have permission to download this attachment")
            
            # Check if file exists
            import os
            if not os.path.exists(attachment.file_path):
                raise tornado.web.HTTPError(404, "Attachment file not found")
            
            # Set the appropriate Content-Type for the download
            self.set_header("Content-Type", attachment.file_type)
            
            # Safely set Content-Disposition header with filename encoding
            filename = attachment.original_filename
            from urllib.parse import quote
            self.set_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(filename)}")
            
            # Read and write the file
            with open(attachment.file_path, "rb") as f:
                self.write(f.read())
        finally:
            session.close()