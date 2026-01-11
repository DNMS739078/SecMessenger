import logging
from datetime import datetime
from app.models.contact import Contact
from app.utils.db import db

class ContactService:
    """Contact service for handling contact-related business logic"""
    
    @staticmethod
    def create_contact(user_id, name, email, phone=None, company=None, job_title=None, notes=None):
        """Create a new contact for a user"""
        session = next(db.get_db())
        try:
            # Check if contact with this email already exists for this user
            existing_contact = session.query(Contact).filter(
                Contact.user_id == user_id,
                Contact.email == email
            ).first()
            
            if existing_contact:
                raise ValueError(f"Contact with email {email} already exists for this user")
            
            # Create new contact
            contact = Contact(
                user_id=user_id,
                name=name,
                email=email,
                phone=phone,
                company=company,
                job_title=job_title,
                notes=notes,
                is_blacklisted=False
            )
            
            session.add(contact)
            session.commit()
            session.refresh(contact)
            
            logging.info(f"Contact created: {name} ({email}) for user {user_id}")
            return contact
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to create contact: {e}")
            raise
        finally:
            session.close()
    
    @staticmethod
    def get_contacts(user_id, limit=50, offset=0, search=None):
        """Get all contacts for a user with optional search"""
        session = next(db.get_db())
        try:
            query = session.query(Contact).filter(Contact.user_id == user_id)
            
            # Apply search filter if provided
            if search:
                search_term = f"%{search}%"
                query = query.filter(
                    (Contact.name.ilike(search_term)) |
                    (Contact.email.ilike(search_term)) |
                    (Contact.company.ilike(search_term))
                )
            
            # Apply pagination
            contacts = query.order_by(Contact.name).limit(limit).offset(offset).all()
            
            return contacts
        finally:
            session.close()
    
    @staticmethod
    def get_contact_by_id(contact_id, user_id):
        """Get a specific contact by ID"""
        session = next(db.get_db())
        try:
            contact = session.query(Contact).filter(
                Contact.id == contact_id,
                Contact.user_id == user_id
            ).first()
            
            return contact
        finally:
            session.close()
    
    @staticmethod
    def update_contact(contact_id, user_id, **kwargs):
        """Update an existing contact"""
        session = next(db.get_db())
        try:
            contact = session.query(Contact).filter(
                Contact.id == contact_id,
                Contact.user_id == user_id
            ).first()
            
            if not contact:
                return None
            
            # Update contact fields
            for key, value in kwargs.items():
                if hasattr(contact, key):
                    setattr(contact, key, value)
            
            session.commit()
            session.refresh(contact)
            
            logging.info(f"Contact updated: {contact.name} ({contact.email})")
            return contact
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to update contact {contact_id}: {e}")
            raise
        finally:
            session.close()
    
    @staticmethod
    def delete_contact(contact_id, user_id):
        """Delete a contact"""
        session = next(db.get_db())
        try:
            contact = session.query(Contact).filter(
                Contact.id == contact_id,
                Contact.user_id == user_id
            ).first()
            
            if not contact:
                return False
            
            session.delete(contact)
            session.commit()
            
            logging.info(f"Contact deleted: {contact.name} ({contact.email})")
            return True
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to delete contact {contact_id}: {e}")
            raise
        finally:
            session.close()
    
    @staticmethod
    def blacklist_contact(contact_id, user_id):
        """Blacklist a contact"""
        return ContactService.update_contact(contact_id, user_id, is_blacklisted=True)
    
    @staticmethod
    def unblacklist_contact(contact_id, user_id):
        """Remove a contact from blacklist"""
        return ContactService.update_contact(contact_id, user_id, is_blacklisted=False)
    
    @staticmethod
    def get_blacklisted_contacts(user_id):
        """Get all blacklisted contacts for a user"""
        session = next(db.get_db())
        try:
            contacts = session.query(Contact).filter(
                Contact.user_id == user_id,
                Contact.is_blacklisted == True
            ).order_by(Contact.name).all()
            
            return contacts
        finally:
            session.close()
    
    @staticmethod
    def is_email_blacklisted(email):
        """Check if an email address is blacklisted by any user"""
        session = next(db.get_db())
        try:
            # Check if any user has blacklisted this email
            contact = session.query(Contact).filter(
                Contact.email == email,
                Contact.is_blacklisted == True
            ).first()
            
            return contact is not None
        finally:
            session.close()
    
    @staticmethod
    def import_contacts(user_id, contacts):
        """Import multiple contacts for a user"""
        session = next(db.get_db())
        try:
            imported_contacts = []
            skipped_contacts = 0
            
            for contact_data in contacts:
                try:
                    # Check if contact already exists
                    existing_contact = session.query(Contact).filter(
                        Contact.user_id == user_id,
                        Contact.email == contact_data['email']
                    ).first()
                    
                    if existing_contact:
                        skipped_contacts += 1
                        continue
                    
                    # Create new contact
                    contact = Contact(
                        user_id=user_id,
                        name=contact_data.get('name', ''),
                        email=contact_data['email'],
                        phone=contact_data.get('phone'),
                        company=contact_data.get('company'),
                        job_title=contact_data.get('job_title'),
                        notes=contact_data.get('notes'),
                        is_blacklisted=False
                    )
                    
                    session.add(contact)
                    imported_contacts.append(contact)
                except Exception as e:
                    skipped_contacts += 1
                    logging.error(f"Failed to import contact: {e}")
            
            session.commit()
            
            # Refresh imported contacts to get their IDs
            for contact in imported_contacts:
                session.refresh(contact)
            
            logging.info(f"Imported {len(imported_contacts)} contacts, skipped {skipped_contacts}")
            return imported_contacts
        except Exception as e:
            session.rollback()
            logging.error(f"Failed to import contacts: {e}")
            raise
        finally:
            session.close()
    
    @staticmethod
    def get_contacts_count(user_id):
        """Get the total number of contacts for a user"""
        session = next(db.get_db())
        try:
            count = session.query(Contact).filter(Contact.user_id == user_id).count()
            return count
        finally:
            session.close()
    
    @staticmethod
    def export_contacts(user_id, format='csv'):
        """Export contacts for a user to a specific format"""
        # Get all contacts for the user
        contacts = ContactService.get_contacts(user_id, limit=10000)  # Export up to 10,000 contacts
        
        if format == 'csv':
            # Generate CSV content
            import csv
            import io
            
            output = io.StringIO()
            fieldnames = ['name', 'email', 'phone', 'company', 'job_title', 'notes', 'is_blacklisted', 'created_at']
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()
            
            for contact in contacts:
                writer.writerow({
                    'name': contact.name,
                    'email': contact.email,
                    'phone': contact.phone or '',
                    'company': contact.company or '',
                    'job_title': contact.job_title or '',
                    'notes': contact.notes or '',
                    'is_blacklisted': contact.is_blacklisted,
                    'created_at': contact.created_at.strftime('%Y-%m-%d %H:%M:%S')
                })
            
            return output.getvalue(), 'text/csv'
        elif format == 'vcard':
            # Generate VCard content
            vcard_content = ''
            for contact in contacts:
                vcard_content += f"BEGIN:VCARD\n"
                vcard_content += f"VERSION:3.0\n"
                vcard_content += f"FN:{contact.name}\n"
                vcard_content += f"EMAIL:{contact.email}\n"
                if contact.phone:
                    vcard_content += f"TEL:{contact.phone}\n"
                if contact.company:
                    vcard_content += f"ORG:{contact.company}\n"
                if contact.job_title:
                    vcard_content += f"TITLE:{contact.job_title}\n"
                if contact.notes:
                    vcard_content += f"NOTE:{contact.notes}\n"
                vcard_content += f"REV:{contact.updated_at.strftime('%Y-%m-%dT%H:%M:%SZ') if contact.updated_at else contact.created_at.strftime('%Y-%m-%dT%H:%M:%SZ')}\n"
                vcard_content += f"END:VCARD\n\n"
            
            return vcard_content, 'text/vcard'
        else:
            raise ValueError(f"Unsupported export format: {format}")