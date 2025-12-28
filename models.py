"""
Database models for BatStateU Lost & Found Management System
SQLAlchemy ORM models with relationships and validation
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import uuid

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """
    User model for Students and Staff
    Inherits from UserMixin to integrate with Flask-Login
    """
    __tablename__ = 'users'

    def mask_email(self):
        """Mask the user's email for privacy (e.g., j***@g***.com)"""
        if not self.email or '@' not in self.email:
            return self.email or ''
        name, domain = self.email.split('@', 1)
        masked_name = name[0] + '***' if len(name) > 1 else name + '***'
        domain_parts = domain.split('.')
        masked_domain = domain_parts[0][0] + '***'
        if len(domain_parts) > 1:
            masked_domain += '.' + domain_parts[1]
        return f"{masked_name}@{masked_domain}"
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    student_id = db.Column(db.String(50), nullable=True)  # BatStateU ID - optional, not unique
    role = db.Column(db.String(20), default='student', nullable=False)  # student, admin
    is_verified = db.Column(db.Boolean, default=False)
    verification_code = db.Column(db.String(6), nullable=True)  # 6-digit code
    verification_code_expires = db.Column(db.DateTime, nullable=True)  # Code expiry time
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    lost_items = db.relationship('LostItem', backref='reporter', lazy=True, cascade='all, delete-orphan')
    claims = db.relationship('Claim', backref='claimer', lazy=True, cascade='all, delete-orphan')
    notifications = db.relationship('Notification', backref='recipient', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verify password against hash"""
        return check_password_hash(self.password_hash, password)
    
    def generate_verification_code(self):
        """Generate a 6-digit verification code"""
        import random
        code = str(random.randint(100000, 999999))
        self.verification_code = code
        self.verification_code_expires = datetime.utcnow() + timedelta(hours=24)
        return code
    
    def verify_email(self, code):
        """Verify email with code"""
        if not self.verification_code or self.verification_code != code:
            return False
        if self.verification_code_expires < datetime.utcnow():
            return False
        self.is_verified = True
        self.verification_code = None
        self.verification_code_expires = None
        return True
    
    def is_verification_code_valid(self):
        """Check if verification code is still valid"""
        return self.verification_code and self.verification_code_expires > datetime.utcnow()
    
    def is_admin(self):
        """Check if user is admin"""
        return self.role == 'admin'
    
    def get_full_name(self):
        """Get user's full name"""
        return f"{self.first_name} {self.last_name}"
    
    def mask_student_id(self):
        """Mask student ID - show only last 3 digits"""
        if self.student_id:
            return f"***{self.student_id[-3:]}"
        return None
    
    def __repr__(self):
        return f'<User {self.email}>'


class ItemCategory:
    """Constants for item categories"""
    IDENTIFICATION = 'identification'
    PHONE = 'phone'
    BAG = 'bag'
    LAPTOP = 'laptop'
    KEYS = 'keys'
    ACCESSORIES = 'accessories'
    CLOTHING = 'clothing'
    ELECTRONICS = 'electronics'
    DOCUMENTS = 'documents'
    OTHER = 'other'
    
    CHOICES = [
        (IDENTIFICATION, 'BatStateU ID / Student ID'),
        (PHONE, 'Mobile Phone'),
        (BAG, 'Bag / Backpack'),
        (LAPTOP, 'Laptop / Computer'),
        (KEYS, 'Keys / Keychains'),
        (ACCESSORIES, 'Accessories'),
        (CLOTHING, 'Clothing'),
        (ELECTRONICS, 'Electronics'),
        (DOCUMENTS, 'Documents'),
        (OTHER, 'Other'),
    ]


class ItemStatus:
    """Constants for item status"""
    REPORTED = 'reported'
    FOUND = 'found'
    MATCHED = 'matched'
    APPROVED = 'approved'
    READY_FOR_PICKUP = 'ready_for_pickup'
    RETURNED = 'returned'
    DONATED = 'donated'
    ARCHIVED = 'archived'
    EXPIRED = 'expired'
    
    CHOICES = [
        (REPORTED, 'Reported'),
        (FOUND, 'Found'),
        (MATCHED, 'Matched'),
        (APPROVED, 'Approved'),
        (READY_FOR_PICKUP, 'Ready for Pickup'),
        (RETURNED, 'Returned'),
        (DONATED, 'Donated'),
        (ARCHIVED, 'Archived'),
        (EXPIRED, 'Expired'),
    ]


class LostItem(db.Model):
    """
    Model for items reported as lost by users
    Tracks lost item details and status
    """
    __tablename__ = 'lost_items'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False, index=True)
    category = db.Column(db.String(50), nullable=False, index=True)
    color = db.Column(db.String(100), nullable=True)
    description = db.Column(db.Text, nullable=True)
    location = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(20), default=ItemStatus.REPORTED, index=True)
    image_filename = db.Column(db.String(255), nullable=True)
    date_lost = db.Column(db.DateTime, nullable=False)
    reported_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    expires_at = db.Column(db.DateTime, nullable=False)  # Auto-expire after 30 days
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    claims = db.relationship('Claim', backref='lost_item', lazy=True, cascade='all, delete-orphan')
    matches = db.relationship('ItemMatch', foreign_keys='ItemMatch.lost_item_id', 
                             backref='lost_item_ref', lazy=True, cascade='all, delete-orphan')
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Set expiration date to 30 days from now
        if not self.expires_at:
            self.expires_at = datetime.utcnow() + timedelta(days=30)
    
    def is_expired(self):
        """Check if item report has expired"""
        return datetime.utcnow() > self.expires_at
    
    def get_category_icon(self):
        """Get icon name for category"""
        icon_map = {
            ItemCategory.IDENTIFICATION: 'id-card',
            ItemCategory.PHONE: 'smartphone',
            ItemCategory.BAG: 'backpack',
            ItemCategory.LAPTOP: 'laptop',
            ItemCategory.KEYS: 'key',
            ItemCategory.ACCESSORIES: 'gift',
            ItemCategory.CLOTHING: 'shirt',
            ItemCategory.ELECTRONICS: 'zap',
            ItemCategory.DOCUMENTS: 'file-text',
            ItemCategory.OTHER: 'help-circle',
        }
        return icon_map.get(self.category, 'help-circle')
    
    def __repr__(self):
        return f'<LostItem {self.id} - {self.category}>'


class FoundItem(db.Model):
    """
    Model for items logged as found (by admins or users)
    Tracks found items for matching with lost item reports
    """
    __tablename__ = 'found_items'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=True, index=True)  # Optional: user who found it
    category = db.Column(db.String(50), nullable=False, index=True)
    color = db.Column(db.String(100), nullable=True)
    description = db.Column(db.Text, nullable=True)
    location_found = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(20), default=ItemStatus.FOUND, index=True)
    image_filename = db.Column(db.String(255), nullable=True)
    date_found = db.Column(db.DateTime, nullable=False)
    logged_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    item_tag_number = db.Column(db.String(50), unique=True, nullable=True)  # For printing tags
    storage_location = db.Column(db.String(200), nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    matches = db.relationship('ItemMatch', foreign_keys='ItemMatch.found_item_id',
                             backref='found_item_ref', lazy=True, cascade='all, delete-orphan')
    finder = db.relationship('User', backref='found_items', lazy=True)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.expires_at:
            self.expires_at = datetime.utcnow() + timedelta(days=30)
        if not self.item_tag_number:
            self.item_tag_number = f"BSU-{datetime.utcnow().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
    
    def is_expired(self):
        """Check if item has expired"""
        return datetime.utcnow() > self.expires_at
    
    @property
    def matched_count(self):
        """Get the count of matches for this item"""
        return len(self.matches)
    
    def get_category_icon(self):
        """Get icon name for category"""
        icon_map = {
            ItemCategory.IDENTIFICATION: 'id-card',
            ItemCategory.PHONE: 'smartphone',
            ItemCategory.BAG: 'backpack',
            ItemCategory.LAPTOP: 'laptop',
            ItemCategory.KEYS: 'key',
            ItemCategory.ACCESSORIES: 'gift',
            ItemCategory.CLOTHING: 'shirt',
            ItemCategory.ELECTRONICS: 'zap',
            ItemCategory.DOCUMENTS: 'file-text',
            ItemCategory.OTHER: 'help-circle',
        }
        return icon_map.get(self.category, 'help-circle')
    
    def __repr__(self):
        return f'<FoundItem {self.id} - {self.category}>'


class ItemMatch(db.Model):
    """
    Model for matches between lost and found items
    Tracks matching score and admin verification
    """
    __tablename__ = 'item_matches'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    lost_item_id = db.Column(db.String(36), db.ForeignKey('lost_items.id'), nullable=False, index=True)
    found_item_id = db.Column(db.String(36), db.ForeignKey('found_items.id'), nullable=False, index=True)
    confidence_score = db.Column(db.Integer, default=0)  # 0-100
    match_reason = db.Column(db.Text, nullable=True)  # Why they matched
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    admin_verified = db.Column(db.Boolean, default=False)
    verified_by = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=True)
    verified_at = db.Column(db.DateTime, nullable=True)
    
    def get_match_percentage(self):
        """Get formatted confidence score"""
        return f"{self.confidence_score}%"
    
    def __repr__(self):
        return f'<ItemMatch {self.id} - Score: {self.confidence_score}%>'


class Claim(db.Model):
    """
    Model for user claims on found items
    Tracks claim status and pickup information
    """
    __tablename__ = 'claims'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False, index=True)
    lost_item_id = db.Column(db.String(36), db.ForeignKey('lost_items.id'), nullable=False, index=True)
    found_item_id = db.Column(db.String(36), db.ForeignKey('found_items.id'), nullable=True, index=True)
    status = db.Column(db.String(20), default='pending', index=True)  # pending, approved, rejected, completed
    description = db.Column(db.Text, nullable=True)
    claimed_at = db.Column(db.DateTime, default=datetime.utcnow)
    verified_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    pickup_instructions = db.Column(db.Text, nullable=True)
    rejection_reason = db.Column(db.Text, nullable=True)
    
    found_item = db.relationship('FoundItem', backref='claims')
    
    def __repr__(self):
        return f'<Claim {self.id} - Status: {self.status}>'


class Notification(db.Model):
    """
    Model for email notifications to users
    Tracks notification history and delivery status
    """
    __tablename__ = 'notifications'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False, index=True)
    notification_type = db.Column(db.String(50), nullable=False)  # match_found, claim_approved, ready_for_pickup, etc.
    subject = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False)
    related_item_id = db.Column(db.String(36), nullable=True)  # Lost or Found item ID
    sent_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    read_at = db.Column(db.DateTime, nullable=True)
    delivery_status = db.Column(db.String(20), default='sent')  # sent, failed, pending
    
    def is_read(self):
        """Check if notification has been read"""
        return self.read_at is not None
    
    def mark_as_read(self):
        """Mark notification as read"""
        if not self.read_at:
            self.read_at = datetime.utcnow()
    
    def __repr__(self):
        return f'<Notification {self.id} - {self.notification_type}>'
