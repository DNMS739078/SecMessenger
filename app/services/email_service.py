import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from datetime import datetime
from app.models.email import Email
from app.models.attachment import Attachment
from app.utils.db import db
from app.utils.config_loader import config

class EmailService:
    """Email service for handling email-related business logic"""
    
    @staticmethod
    def send_email(sender_id, recipient, subject, body, attachments=None, save_as_draft=False, draft_id=None, tags=None, scheduled_send_time=None):
        """Send an email to the specified recipient(s)"""
        # Get sender's email address
        from app.services.user_service import UserService
        sender = UserService.get_user_by_id(sender_id)
        if not sender:
            raise ValueError(f"User with id {sender_id} not found")
        
        sender_email = sender.email
        
        # Determine folder based on save_as_draft flag
        folder = 'draft' if save_as_draft else 'sent'
        delivery_status = 'sent' if not save_as_draft else 'draft'
        
        # Create or update email in database
        session = next(db.get_db())
        try:
            if draft_id:
                # Update existing draft
                email = session.query(Email).filter(
                    Email.id == int(draft_id),
                    Email.sender_id == sender_id
                ).first()
                
                if not email:
                    raise ValueError(f"Draft with id {draft_id} not found")
                
                # Update email fields
                email.recipient = recipient
                email.subject = subject
                email.body = body
                email.folder = folder
                email.delivery_status = delivery_status
                email.tags = tags
                email.scheduled_send_time = scheduled_send_time
                email.updated_at = datetime.utcnow()
                
                logging.info(f"Draft updated: {email.id} by user {sender.username}")
            else:
                # Create new email
                email = Email(
                    sender_id=sender_id,
                    sender_email=sender_email,
                    recipient=recipient,
                    subject=subject,
                    body=body,
                    folder=folder,
                    delivery_status=delivery_status,
                    has_attachments=attachments is not None and len(attachments) > 0,
                    tags=tags,
                    scheduled_send_time=scheduled_send_time
                )
                
                session.add(email)
                session.commit()
                session.refresh(email)
                
                logging.info(f"New email created: {email.id} by user {sender.username}")
            
            # Save attachments if any
            if attachments and len(attachments) > 0:
                # Validate attachments before saving
                infected_attachments = EmailService.scan_attachments_for_viruses(attachments)
                if infected_attachments:
                    # Handle invalid attachments
                    raise ValueError(f"Invalid attachments: {'; '.join([att['reason'] for att in infected_attachments])}")
                
                EmailService._save_attachments(session, email.id, attachments)
            
            # For internal email system, we need to create a corresponding email entry for the recipient
            if not save_as_draft:
                # Get recipient user by email
                recipient_user = UserService.get_user_by_email(recipient)
                if recipient_user:
                    # Create email for recipient
                    recipient_email = Email(
                        sender_id=sender_id,
                        sender_email=sender_email,
                        recipient_id=recipient_user.id,
                        recipient=recipient,
                        subject=subject,
                        body=body,
                        folder='inbox',
                        delivery_status='received',
                        is_read=False,
                        has_attachments=attachments is not None and len(attachments) > 0,
                        tags=tags
                    )
                    
                    session.add(recipient_email)
                    session.commit()
                    session.refresh(recipient_email)
                    
                    # Copy attachments to recipient email if any
                    if attachments and len(attachments) > 0:
                        # Get attachments from sender's email
                        sender_attachments = session.query(Attachment).filter(
                            Attachment.email_id == email.id
                        ).all()
                        
                        # Copy each attachment to recipient email
                        for attachment in sender_attachments:
                            # Create a new attachment record for recipient email
                            recipient_attachment = Attachment(
                                email_id=recipient_email.id,
                                filename=attachment.filename,
                                original_filename=attachment.original_filename,
                                file_path=attachment.file_path,
                                file_type=attachment.file_type,
                                file_size=attachment.file_size,
                                is_scanned=attachment.is_scanned
                            )
                            session.add(recipient_attachment)
                        
                        # Update recipient email's has_attachments flag
                        recipient_email.has_attachments = True
                        # Calculate total attachments size
                        total_size = sum(att.file_size for att in sender_attachments)
                        recipient_email.attachments_size = total_size
                        
                        session.commit()
                        
                    logging.info(f"Email delivered to recipient {recipient} with email id {recipient_email.id}")
                else:
                    logging.warning(f"Recipient {recipient} not found in system")
            
            return email
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to send email: {e}")
            # Update email status to failed
            if email and not save_as_draft:
                email.delivery_status = 'failed'
                email.delivery_error = str(e)
                session.commit()
            raise
        finally:
            session.close()
    
    @staticmethod
    def _save_attachments(session, email_id, attachments):
        """Save email attachments to database and file system"""
        import os
        from app.utils.config_loader import config
        
        # Create upload directory if it doesn't exist
        upload_dir = os.path.join(os.path.dirname(__file__), '..', 'static', 'uploads')
        os.makedirs(upload_dir, exist_ok=True)
        
        total_size = 0
        
        for attachment in attachments:
            # Get attachment details
            filename = attachment['filename']
            content_type = attachment['content_type']
            content = attachment['content']
            
            # Generate a unique filename to avoid collisions
            # Unfinished-还未进行文件名冲突、文件命名安全性优化的处理
            import uuid
            unique_filename = f"{uuid.uuid4()}_{filename}"
            file_path = os.path.join(upload_dir, unique_filename)
            
            # Save file to disk
            with open(file_path, 'wb') as f:
                f.write(content)
            
            # Create attachment record in database
            attachment_record = Attachment(
                email_id=email_id,
                filename=unique_filename,
                original_filename=filename,
                file_path=file_path,
                file_type=content_type,
                file_size=len(content),
                is_scanned=0  # Not scanned yet
            )
            
            session.add(attachment_record)
            total_size += len(content)
        
        # Update email's attachments info
        email = session.query(Email).filter(Email.id == email_id).first()
        if email:
            email.has_attachments = True
            email.attachments_size = total_size
        
        logging.info(f"Attachments saved for email {email_id}")

#    已弃用
#    @staticmethod
#    def _send_smtp_email(email, sender_email, recipient, subject, body, attachments=None):
#        """Send email using SMTP protocol"""
#        # Get SMTP configuration from config
#        smtp_config = config.get('smtp', {})
#        
#        # Create MIME message
#        msg = MIMEMultipart()
#        msg['From'] = sender_email
#        msg['To'] = recipient
#        msg['Subject'] = subject
#        
#        # Add body to message
#        msg.attach(MIMEText(body, 'html' if '<html>' in body else 'plain'))
#        
#        # Add attachments if any
#        if attachments and len(attachments) > 0:
#            for attachment in attachments:
#                filename = attachment['filename']
#                content_type = attachment['content_type']
#                content = attachment['content']
#                
#                part = MIMEApplication(content, Name=filename)
#                part['Content-Disposition'] = f'attachment; filename="{filename}"'
#                msg.attach(part)
#        
#        # Send email via SMTP
#        try:
#            if smtp_config.get('ssl', False):
#                # Use SSL connection
#                with smtplib.SMTP_SSL(smtp_config['host'], smtp_config['port'], timeout=smtp_config.get('timeout', 60)) as server:
#                    if smtp_config.get('user') and smtp_config.get('password'):
#                        server.login(smtp_config['user'], smtp_config['password'])
#                    server.send_message(msg)
#            elif smtp_config.get('tls', False):
#                # Use TLS connection
#                with smtplib.SMTP(smtp_config['host'], smtp_config['port'], timeout=smtp_config.get('timeout', 60)) as server:
#                    server.starttls()
#                    if smtp_config.get('user') and smtp_config.get('password'):
#                        server.login(smtp_config['user'], smtp_config['password'])
#                   server.send_message(msg)
#            else:
#                # Use plain text connection
#                with smtplib.SMTP(smtp_config['host'], smtp_config['port'], timeout=smtp_config.get('timeout', 60)) as server:
#                    if smtp_config.get('user') and smtp_config.get('password'):
#                        server.login(smtp_config['user'], smtp_config['password'])
#                   server.send_message(msg)
#            
#            logging.info(f"Email sent successfully from {sender_email} to {recipient}")
#        except Exception as e:
#            logging.error(f"Failed to send email via SMTP: {e}")
#            raise


    @staticmethod
    def get_emails_by_folder(user_id, folder='inbox', limit=50, offset=0):
        """Get emails by folder for a specific user"""
        session = next(db.get_db())
        try:
            from app.models.user import User
            
            # Determine query based on folder type
            if folder == 'inbox':
                # Inbox emails are those sent to the user
                emails = session.query(Email).filter(
                    Email.recipient_id == user_id,
                    Email.folder == folder
                )
            elif folder == 'sent':
                # Sent emails are those sent by the user
                emails = session.query(Email).filter(
                    Email.sender_id == user_id,
                    Email.folder == folder
                )
            elif folder in ['draft', 'trash', 'spam']:
                # These folders can contain both sent and received emails
                emails = session.query(Email).filter(
                    ((Email.sender_id == user_id) | (Email.recipient_id == user_id)),
                    Email.folder == folder
                )
            else:
                # Default to inbox
                emails = session.query(Email).filter(
                    Email.recipient_id == user_id,
                    Email.folder == 'inbox'
                )
            
            # Apply pagination and sorting
            emails = emails.order_by(Email.created_at.desc()).offset(offset).limit(limit).all()
            
            # Add sender_name to each email object
            for email in emails:
                if email.sender_id:
                    # Get sender user
                    sender = session.query(User).filter(User.id == email.sender_id).first()
                    if sender:
                        email.sender_name = sender.username
                    else:
                        email.sender_name = email.sender_email
                else:
                    email.sender_name = email.sender_email
            
            return emails
        finally:
            session.close()
    
    @staticmethod
    def get_email_by_id(email_id, user_id):
        """Get an email by ID for a specific user"""
        session = next(db.get_db())
        try:
            from app.models.user import User
            from app.models.attachment import Attachment
            
            email = session.query(Email).filter(
                Email.id == int(email_id),
                ((Email.sender_id == user_id) | (Email.recipient_id == user_id))
            ).first()
            
            # Add sender_name to email object
            if email:
                if email.sender_id:
                    # Get sender user
                    sender = session.query(User).filter(User.id == email.sender_id).first()
                    if sender:
                        email.sender_name = sender.username
                    else:
                        email.sender_name = email.sender_email
                else:
                    email.sender_name = email.sender_email
                
                # Load attachments if any
                attachments = session.query(Attachment).filter(
                    Attachment.email_id == email.id
                ).all()
                email.attachments = attachments
            
            return email
        finally:
            session.close()
    
    @staticmethod
    def mark_email_as_read(email_id, user_id):
        """Mark an email as read"""
        session = next(db.get_db())
        try:
            email = session.query(Email).filter(
                Email.id == int(email_id),
                Email.recipient_id == user_id
            ).first()
            
            if email:
                email.is_read = True
                email.read_at = datetime.utcnow()
                session.commit()
                return True
            
            return False
        finally:
            session.close()
    
    @staticmethod
    def mark_email_as_unread(email_id, user_id):
        """Mark an email as unread"""
        session = next(db.get_db())
        try:
            email = session.query(Email).filter(
                Email.id == int(email_id),
                Email.recipient_id == user_id
            ).first()
            
            if email:
                email.is_read = False
                session.commit()
                return True
            
            return False
        finally:
            session.close()
    
    @staticmethod
    def mark_email_as_important(email_id, user_id):
        """Mark an email as important"""
        session = next(db.get_db())
        try:
            email = session.query(Email).filter(
                Email.id == int(email_id),
                ((Email.sender_id == user_id) | (Email.recipient_id == user_id))
            ).first()
            
            if email:
                email.is_important = True
                session.commit()
                return True
            
            return False
        finally:
            session.close()
    
    @staticmethod
    def mark_email_as_not_important(email_id, user_id):
        """Mark an email as not important"""
        session = next(db.get_db())
        try:
            email = session.query(Email).filter(
                Email.id == int(email_id),
                ((Email.sender_id == user_id) | (Email.recipient_id == user_id))
            ).first()
            
            if email:
                email.is_important = False
                session.commit()
                return True
            
            return False
        finally:
            session.close()
    
    @staticmethod
    def move_email_to_folder(email_id, user_id, folder):
        """Move an email to a specific folder"""
        session = next(db.get_db())
        try:
            email = session.query(Email).filter(
                Email.id == int(email_id),
                ((Email.sender_id == user_id) | (Email.recipient_id == user_id))
            ).first()
            
            if email:
                email.folder = folder
                session.commit()
                return True
            
            return False
        finally:
            session.close()
    
    @staticmethod
    def delete_email(email_id, user_id):
        """Delete an email by moving it to trash folder"""
        return EmailService.move_email_to_folder(email_id, user_id, 'trash')
    
    @staticmethod
    def permanently_delete_email(email_id, user_id):
        """Permanently delete an email from the system"""
        session = next(db.get_db())
        try:
            email = session.query(Email).filter(
                Email.id == int(email_id),
                ((Email.sender_id == user_id) | (Email.recipient_id == user_id))
            ).first()
            
            if not email:
                return False
            
            # Delete attachments first if any
            from app.models.attachment import Attachment
            attachments = session.query(Attachment).filter(
                Attachment.email_id == email.id
            ).all()
            
            for attachment in attachments:
                # Delete attachment file if it exists
                import os
                if os.path.exists(attachment.file_path):
                    os.remove(attachment.file_path)
                # Delete attachment record
                session.delete(attachment)
            
            # Delete email record
            session.delete(email)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to permanently delete email: {e}")
            return False
        finally:
            session.close()
    
    @staticmethod
    def permanently_delete_all_emails(user_id, folder=None):
        """Permanently delete all emails in specified folder for a user"""
        session = next(db.get_db())
        try:
            # Build query based on folder
            query = session.query(Email).filter(
                ((Email.sender_id == user_id) | (Email.recipient_id == user_id))
            )
            
            if folder:
                # Delete emails in specified folder
                query = query.filter(Email.folder == folder)
            else:
                # Default to trash if no folder specified
                query = query.filter(Email.folder == 'trash')
            
            emails = query.all()
            
            # Delete attachments first
            from app.models.attachment import Attachment
            for email in emails:
                attachments = session.query(Attachment).filter(
                    Attachment.email_id == email.id
                ).all()
                
                for attachment in attachments:
                    # Delete attachment file if it exists
                    import os
                    if os.path.exists(attachment.file_path):
                        os.remove(attachment.file_path)
                    # Delete attachment record
                    session.delete(attachment)
                # Delete email record
                session.delete(email)
            
            session.commit()
            return len(emails)
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to permanently delete all emails: {e}")
            return 0
        finally:
            session.close()
    
    @staticmethod
    def mark_all_emails_as_read(user_id, folder='inbox'):
        """Mark all emails in a folder as read"""
        session = next(db.get_db())
        try:
            from datetime import datetime
            
            # Determine query based on folder type
            if folder == 'inbox':
                # Mark all inbox emails as read for the user
                result = session.query(Email).filter(
                    Email.recipient_id == user_id,
                    Email.folder == folder,
                    Email.is_read == False
                ).update({
                    'is_read': True,
                    'read_at': datetime.utcnow()
                }, synchronize_session=False)
            else:
                # For other folders, mark all emails as read for the user
                result = session.query(Email).filter(
                    ((Email.sender_id == user_id) | (Email.recipient_id == user_id)),
                    Email.folder == folder,
                    Email.is_read == False
                ).update({
                    'is_read': True,
                    'read_at': datetime.utcnow()
                }, synchronize_session=False)
            
            session.commit()
            return result  # Return number of emails marked as read
        finally:
            session.close()
    
    @staticmethod
    def empty_inbox(user_id, folder='inbox'):
        """Empty all emails in a folder by moving them to trash"""
        session = next(db.get_db())
        try:
            # Determine query based on folder type
            if folder == 'inbox':
                # Empty inbox by moving all emails to trash
                result = session.query(Email).filter(
                    Email.recipient_id == user_id,
                    Email.folder == folder
                ).update({
                    'folder': 'trash'
                }, synchronize_session=False)
            else:
                # For other folders, move all emails to trash
                result = session.query(Email).filter(
                    ((Email.sender_id == user_id) | (Email.recipient_id == user_id)),
                    Email.folder == folder
                ).update({
                    'folder': 'trash'
                }, synchronize_session=False)
            
            session.commit()
            return result  # Return number of emails moved to trash
        finally:
            session.close()
    
    @staticmethod
    def get_attachments(email_id):
        """Get attachments for a specific email"""
        session = next(db.get_db())
        try:
            attachments = session.query(Attachment).filter(
                Attachment.email_id == int(email_id)
            ).all()
            
            return attachments
        finally:
            session.close()
    
    @staticmethod
    def scan_email_for_spam(email):
        """Scan an email for spam"""
        # Get spam configuration from config
        email_security_config = config.get('email_security', {})
        if not email_security_config.get('spam_filter_enabled', True):
            return False
        
        # Check if sender is in blacklist
        from app.services.contact_service import ContactService
        if ContactService.is_email_blacklisted(email.sender_email):
            return True
        
        # Define common spam keywords and patterns
        spam_keywords = [
            'free', 'win', 'winner', 'prize', 'cash', 'money', 'loan', 'credit',
            'viagra', 'cialis', 'weight loss', 'lose weight', 'discount', 'offer',
            'deal', 'urgent', 'act now', 'limited time', 'exclusive', 'guaranteed',
            'refund', 'bonus', 'profit', 'investment', 'stock', 'crypto', 'bitcoin',
            'nigeria', 'lottery', 'inheritance', 'bank account', 'account number',
            'credit card', 'password', 'login', 'verify', 'confirm', 'security alert'
        ]
        
        # Convert email content to lowercase for case-insensitive matching
        content = f"{email.subject} {email.body}".lower()
        
        # Check for spam keywords
        spam_score = 0
        for keyword in spam_keywords:
            if keyword in content:
                spam_score += 1
        
        # Check for suspicious links
        import re
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        urls = re.findall(url_pattern, content)
        if len(urls) > 5:  # Too many links could be spam
            spam_score += 3
        
        # Check for excessive punctuation
        if len([c for c in content if c in '!@#$%^&*()_+{}[]|;:,.<>?']) > 10:
            spam_score += 2
        
        # Check for all uppercase subject
        if email.subject.isupper() and len(email.subject) > 10:
            spam_score += 2
        
        # Determine if email is spam based on score
        return spam_score > 5
    
    @staticmethod
    def scan_attachments_for_viruses(attachments):
        """Scan attachments for viruses"""
        # Get virus scanning configuration from config
        email_security_config = config.get('email_security', {})
        if not email_security_config.get('virus_scan_enabled', True):
            return []
        
        # Get allowed attachment types from config
        allowed_types = email_security_config.get('allowed_attachment_types', ['pdf', 'doc', 'docx', 'txt', 'jpg', 'jpeg', 'png'])
        max_size = email_security_config.get('max_attachment_size', 10485760)  # Default 10MB
        
        infected_attachments = []
        
        for attachment in attachments:
            filename = attachment['filename'].lower()
            content_type = attachment['content_type'].lower()
            file_size = len(attachment['content'])
            
            # Check file size
            if file_size > max_size:
                infected_attachments.append({
                    'filename': attachment['filename'],
                    'reason': f'File size ({file_size / 1024 / 1024:.2f}MB) exceeds maximum allowed size ({max_size / 1024 / 1024}MB)'
                })
                continue
            
            # Check file extension
            import os
            file_ext = os.path.splitext(filename)[1].lstrip('.').lower()
            if file_ext not in allowed_types:
                infected_attachments.append({
                    'filename': attachment['filename'],
                    'reason': f'File type ".{file_ext}" is not allowed'
                })
                continue
            
            # Check for suspicious content in file name
            suspicious_patterns = ['virus', 'malware', 'trojan', 'worm', 'ransomware', 'spyware', 'keylogger']
            if any(pattern in filename for pattern in suspicious_patterns):
                infected_attachments.append({
                    'filename': attachment['filename'],
                    'reason': 'Suspicious filename detected'
                })
                continue
            
            # Check for executable files disguised as other types
            executable_extensions = ['exe', 'bat', 'cmd', 'vbs', 'js', 'ps1', 'sh', 'py', 'php', 'asp', 'aspx', 'jsp']
            if file_ext in executable_extensions:
                infected_attachments.append({
                    'filename': attachment['filename'],
                    'reason': 'Executable files are not allowed'
                })
                continue
        
        return infected_attachments
    
    @staticmethod
    def get_email_count_by_folder(user_id, folder='inbox'):
        """Get the count of emails in a specific folder for a user"""
        session = next(db.get_db())
        try:
            # Determine query based on folder type
            if folder == 'inbox':
                # Inbox emails are those sent to the user
                count = session.query(Email).filter(
                    Email.recipient_id == user_id,
                    Email.folder == folder
                ).count()
            elif folder == 'sent':
                # Sent emails are those sent by the user
                count = session.query(Email).filter(
                    Email.sender_id == user_id,
                    Email.folder == folder
                ).count()
            elif folder in ['draft', 'trash', 'spam']:
                # These folders can contain both sent and received emails
                count = session.query(Email).filter(
                    ((Email.sender_id == user_id) | (Email.recipient_id == user_id)),
                    Email.folder == folder
                ).count()
            else:
                # Default to 0 for unknown folders
                count = 0
            
            return count
        finally:
            session.close()
    
    @staticmethod
    def get_recent_emails(user_id, limit=5):
        """Get recent emails for a user"""
        session = next(db.get_db())
        try:
            from app.models.user import User
            
            # Get recent emails from all folders except trash and spam
            recent_emails = session.query(Email).filter(
                ((Email.sender_id == user_id) | (Email.recipient_id == user_id)),
                Email.folder.notin_(['trash', 'spam'])
            ).order_by(Email.created_at.desc()).limit(limit).all()
            
            # Add sender_name to each email object
            for email in recent_emails:
                if email.sender_id:
                    # Get sender user
                    sender = session.query(User).filter(User.id == email.sender_id).first()
                    if sender:
                        email.sender_name = sender.username
                    else:
                        email.sender_name = email.sender_email
                else:
                    email.sender_name = email.sender_email
            
            return recent_emails
        finally:
            session.close()
    
    @staticmethod
    def process_incoming_email(sender, recipient, subject, body, attachments=None):
        """Process an incoming email"""
        from app.services.user_service import UserService
        from app.models.user import User
        
        # Get recipient user by email
        session = next(db.get_db())
        try:
            recipient_user = session.query(User).filter(User.email == recipient).first()
            if not recipient_user:
                logging.error(f"Recipient user not found for email: {recipient}")
                return
            
            # Create email object
            email = Email(
                sender_email=sender,
                recipient_email=recipient,
                recipient_id=recipient_user.id,
                subject=subject,
                body=body,
                folder='inbox',
                delivery_status='received',
                has_attachments=attachments is not None and len(attachments) > 0
            )
            
            # Scan for spam
            is_spam = EmailService.scan_email_for_spam(email)
            if is_spam:
                email.folder = 'spam'
                email.is_spam = True
                logging.info(f"Email from {sender} marked as spam")
            
            # Save email to database
            session.add(email)
            session.commit()
            session.refresh(email)
            
            # Process attachments if any
            infected_attachments = []
            if attachments and len(attachments) > 0:
                # Scan attachments for viruses
                infected_attachments = EmailService.scan_attachments_for_viruses(attachments)
                
                if infected_attachments:
                    # If any attachments are infected, mark email as spam or quarantine it
                    email.folder = 'spam'
                    email.is_spam = True
                    email.delivery_status = 'quarantined'
                    session.commit()
                    
                    logging.warning(f"Email from {sender} quarantined due to infected attachments")
                else:
                    # Save clean attachments
                    EmailService._save_attachments(session, email.id, attachments)
            
            # Send notification to recipient
            # TODO: Implement notification system
            logging.info(f"Incoming email processed from {sender} to {recipient}")
            
            return email
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to process incoming email: {e}")
            raise
        finally:
            session.close()