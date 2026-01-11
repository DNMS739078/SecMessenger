import tornado.web
import logging
from app.controllers.user_controller import BaseHandler
from app.models.contact import Contact
from app.utils.db import db

class ContactsHandler(BaseHandler):
    """Contacts list handler"""
    
    @tornado.web.authenticated
    def get(self):
        session = next(db.get_db())
        try:
            # Get search parameter
            q = self.get_argument("q", "")
            
            # Get pagination parameters
            current_page = int(self.get_argument("page", 1))
            per_page = 10  # Number of contacts per page
            
            # Get all contacts for the current user
            query = session.query(Contact).filter(
                Contact.user_id == self.current_user.id,
                Contact.is_blacklisted == False
            )
            
            # Apply search filter if provided
            if q:
                query = query.filter(
                    Contact.name.ilike(f"%{q}%") | 
                    Contact.email.ilike(f"%{q}%") | 
                    Contact.phone.ilike(f"%{q}%")
                )
            
            # Count total contacts
            total_contacts = query.count()
            
            # Calculate total pages
            total_pages = (total_contacts + per_page - 1) // per_page
            
            # Apply pagination
            contacts = query.order_by(Contact.name).offset((current_page - 1) * per_page).limit(per_page).all()
            
            self.render("contacts/list.html", user=self.current_user, contacts=contacts, contact_groups=[], q=q, current_page=current_page, total_pages=total_pages)
        finally:
            session.close()

class AddContactHandler(BaseHandler):
    """Add contact handler"""
    
    @tornado.web.authenticated
    def get(self):
        self.render("contacts/add.html", user=self.current_user, error="", contact_groups=[], success="")
    
    @tornado.web.authenticated
    def post(self):
        name = self.get_argument("name", "")
        email = self.get_argument("email", "")
        phone = self.get_argument("phone", "")
        notes = self.get_argument("notes", "")
        
        # Validate input
        if not name or not email:
            self.render("contacts/add.html", user=self.current_user, error="Please enter name and email")
            return
        
        # Check if contact already exists
        session = next(db.get_db())
        try:
            existing_contact = session.query(Contact).filter(
                Contact.user_id == self.current_user.id,
                Contact.email == email
            ).first()
            
            if existing_contact:
                self.render("contacts/add.html", user=self.current_user, error="Contact with this email already exists", contact_groups=[], success="")
                return
            
            # Create new contact
            contact = Contact(
                user_id=self.current_user.id,
                name=name,
                email=email,
                phone=phone,
                notes=notes,
                is_blacklisted=False
            )
            session.add(contact)
            session.commit()
            
            logging.info(f"Contact {name} added by user {self.current_user.username}")
            self.redirect("/contacts")
        finally:
            session.close()

class EditContactHandler(BaseHandler):
    """Edit contact handler"""
    
    @tornado.web.authenticated
    def get(self, contact_id):
        session = next(db.get_db())
        try:
            contact = session.query(Contact).filter(
                Contact.id == int(contact_id),
                Contact.user_id == self.current_user.id
            ).first()
            
            if not contact:
                raise tornado.web.HTTPError(404, "Contact not found")
            
            self.render("contacts/edit.html", user=self.current_user, contact=contact, error="", contact_groups=[], success="")
        finally:
            session.close()
    
    @tornado.web.authenticated
    def post(self, contact_id):
        name = self.get_argument("name", "")
        email = self.get_argument("email", "")
        phone = self.get_argument("phone", "")
        notes = self.get_argument("notes", "")
        
        # Validate input
        if not name or not email:
            session = next(db.get_db())
            try:
                contact = session.query(Contact).filter(
                    Contact.id == int(contact_id),
                    Contact.user_id == self.current_user.id
                ).first()
                self.render("contacts/edit.html", user=self.current_user, contact=contact, error="Please enter name and email", contact_groups=[], success="")
            finally:
                session.close()
            return
        
        # Update contact
        session = next(db.get_db())
        try:
            contact = session.query(Contact).filter(
                Contact.id == int(contact_id),
                Contact.user_id == self.current_user.id
            ).first()
            
            if not contact:
                raise tornado.web.HTTPError(404, "Contact not found")
            
            # Check if email is already used by another contact
            existing_contact = session.query(Contact).filter(
                Contact.user_id == self.current_user.id,
                Contact.email == email,
                Contact.id != int(contact_id)
            ).first()
            
            if existing_contact:
                self.render("contacts/edit.html", user=self.current_user, contact=contact, error="Contact with this email already exists", contact_groups=[], success="")
                return
            
            # Update contact information
            contact.name = name
            contact.email = email
            contact.phone = phone
            contact.notes = notes
            session.commit()
            
            logging.info(f"Contact {name} updated by user {self.current_user.username}")
            self.redirect("/contacts")
        finally:
            session.close()

class DeleteContactHandler(BaseHandler):
    """Delete contact handler"""
    
    @tornado.web.authenticated
    def post(self, contact_id):
        session = next(db.get_db())
        try:
            contact = session.query(Contact).filter(
                Contact.id == int(contact_id),
                Contact.user_id == self.current_user.id
            ).first()
            
            if not contact:
                raise tornado.web.HTTPError(404, "Contact not found")
            
            session.delete(contact)
            session.commit()
            
            logging.info(f"Contact {contact.name} deleted by user {self.current_user.username}")
            self.redirect("/contacts")
        finally:
            session.close()

class BlacklistHandler(BaseHandler):
    """Blacklist contacts handler"""
    
    @tornado.web.authenticated
    def get(self):
        session = next(db.get_db())
        try:
            # Get search parameter
            q = self.get_argument("q", "")
            
            # Get pagination parameters
            current_page = int(self.get_argument("page", 1))
            per_page = 10  # Number of contacts per page
            
            # Get all blacklisted contacts for the current user
            query = session.query(Contact).filter(
                Contact.user_id == self.current_user.id,
                Contact.is_blacklisted == True
            )
            
            # Apply search filter if provided
            if q:
                query = query.filter(
                    Contact.name.ilike(f"%{q}%") | 
                    Contact.email.ilike(f"%{q}%") | 
                    Contact.phone.ilike(f"%{q}%")
                )
            
            # Count total contacts
            total_contacts = query.count()
            
            # Calculate total pages
            total_pages = (total_contacts + per_page - 1) // per_page
            
            # Apply pagination
            contacts = query.order_by(Contact.name).offset((current_page - 1) * per_page).limit(per_page).all()
            
            self.render("contacts/blacklist.html", user=self.current_user, blacklisted_contacts=contacts, q=q, current_page=current_page, total_pages=total_pages)
        finally:
            session.close()
    
    @tornado.web.authenticated
    def post(self, contact_id=None):
        if contact_id:
            # Add/remove contact from blacklist
            session = next(db.get_db())
            try:
                contact = session.query(Contact).filter(
                    Contact.id == int(contact_id),
                    Contact.user_id == self.current_user.id
                ).first()
                
                if not contact:
                    raise tornado.web.HTTPError(404, "Contact not found")
                
                # Toggle blacklist status
                contact.is_blacklisted = not contact.is_blacklisted
                session.commit()
                
                action = "added to" if contact.is_blacklisted else "removed from"
                logging.info(f"Contact {contact.name} {action} blacklist by user {self.current_user.username}")
                
                self.redirect("/contacts")
            finally:
                session.close()
        else:
            # Handle batch blacklist actions
            contact_ids = self.get_arguments("contact_ids")
            action = self.get_argument("action", "")
            
            session = next(db.get_db())
            try:
                for contact_id in contact_ids:
                    contact = session.query(Contact).filter(
                        Contact.id == int(contact_id),
                        Contact.user_id == self.current_user.id
                    ).first()
                    if contact:
                        contact.is_blacklisted = (action == "add_to_blacklist")
                
                session.commit()
                logging.info(f"Batch blacklist action {action} performed by user {self.current_user.username}")
                self.redirect("/contacts")
            finally:
                session.close()