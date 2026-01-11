import tornado.web
import logging
from app.controllers.user_controller import BaseHandler
from app.models.message import Message
from app.utils.db import db

class MessagesHandler(BaseHandler):
    """Messages list handler"""
    
    @tornado.web.authenticated
    def get(self):
        session = next(db.get_db())
        try:
            # Get all messages for current user
            messages = session.query(Message).filter(
                Message.user_id == self.current_user.id
            ).order_by(Message.created_at.desc()).all()
            
            self.render("messages/list.html", user=self.current_user, messages=messages)
        finally:
            session.close()

class MarkAsReadHandler(BaseHandler):
    """Mark message as read handler"""
    
    @tornado.web.authenticated
    def post(self, message_id):
        session = next(db.get_db())
        try:
            message = session.query(Message).filter(
                Message.id == int(message_id),
                Message.user_id == self.current_user.id
            ).first()
            
            if not message:
                raise tornado.web.HTTPError(404, "Message not found")
            
            message.is_read = True
            session.commit()
            
            logging.info(f"Message {message_id} marked as read by user {self.current_user.username}")
            self.redirect("/messages")
        finally:
            session.close()

class DeleteMessageHandler(BaseHandler):
    """Delete message handler"""
    
    @tornado.web.authenticated
    def post(self, message_id):
        session = next(db.get_db())
        try:
            message = session.query(Message).filter(
                Message.id == int(message_id),
                Message.user_id == self.current_user.id
            ).first()
            
            if not message:
                raise tornado.web.HTTPError(404, "Message not found")
            
            session.delete(message)
            session.commit()
            
            logging.info(f"Message {message_id} deleted by user {self.current_user.username}")
            self.redirect("/messages")
        finally:
            session.close()

class BatchActionHandler(BaseHandler):
    """Batch message actions handler"""
    
    @tornado.web.authenticated
    def post(self):
        message_ids = self.get_arguments("message_ids")
        action = self.get_argument("action", "")
        
        if not message_ids or not action:
            self.redirect("/messages")
            return
        
        session = next(db.get_db())
        try:
            for message_id in message_ids:
                message = session.query(Message).filter(
                    Message.id == int(message_id),
                    Message.user_id == self.current_user.id
                ).first()
                
                if message:
                    if action == "mark_as_read":
                        message.is_read = True
                    elif action == "mark_as_unread":
                        message.is_read = False
                    elif action == "delete":
                        session.delete(message)
            
            session.commit()
            logging.info(f"Batch message action {action} performed by user {self.current_user.username}")
            self.redirect("/messages")
        finally:
            session.close()