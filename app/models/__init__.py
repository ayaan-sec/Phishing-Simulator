from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import pyotp
import os
from cryptography.fernet import Fernet

db = SQLAlchemy()

# Encryption helper
def get_cipher():
    """Get encryption cipher from environment or generate new key"""
    key = os.environ.get('ENCRYPTION_KEY')
    if not key:
        key = Fernet.generate_key().decode()
    return Fernet(key.encode() if isinstance(key, str) else key)

def encrypt_data(data):
    """Encrypt sensitive data"""
    cipher = get_cipher()
    return cipher.encrypt(data.encode()).decode()

def decrypt_data(encrypted_data):
    """Decrypt sensitive data"""
    cipher = get_cipher()
    return cipher.decrypt(encrypted_data.encode()).decode()


class User(UserMixin, db.Model):
    """User model with support for multiple roles"""
    __tablename__ = 'users'
    
    ROLE_ADMIN = 'admin'
    ROLE_TRAINER = 'trainer'
    ROLE_EMPLOYEE = 'employee'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    first_name = db.Column(db.String(120))
    last_name = db.Column(db.String(120))
    role = db.Column(db.String(20), default=ROLE_EMPLOYEE, nullable=False)
    organization_id = db.Column(db.Integer, db.ForeignKey('organization.id'), nullable=False)
    department = db.Column(db.String(120))
    
    # MFA
    mfa_enabled = db.Column(db.Boolean, default=False)
    mfa_secret = db.Column(db.String(255))  # Base32 encoded
    
    # Security
    failed_login_attempts = db.Column(db.Integer, default=0)
    locked_until = db.Column(db.DateTime)
    last_login = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organization = db.relationship('Organization', back_populates='users')
    campaigns_created = db.relationship('Campaign', back_populates='creator', foreign_keys='Campaign.creator_id')
    email_tracking = db.relationship('EmailTracking', back_populates='user')
    audit_logs = db.relationship('AuditLog', back_populates='user')
    credentials_captured = db.relationship('CredentialCapture', back_populates='user')
    
    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verify password hash"""
        return check_password_hash(self.password_hash, password)
    
    def setup_mfa(self):
        """Generate MFA secret"""
        secret = pyotp.random_base32()
        self.mfa_secret = secret
        self.mfa_enabled = False  # Not confirmed until verified
        return secret
    
    def get_mfa_qr_uri(self):
        """Get QR code URI for MFA setup"""
        totp = pyotp.TOTP(self.mfa_secret)
        return totp.provisioning_uri(name=self.email, issuer_name='Phishing Simulator')
    
    def verify_mfa_token(self, token):
        """Verify TOTP token"""
        if not self.mfa_secret:
            return False
        totp = pyotp.TOTP(self.mfa_secret)
        return totp.verify(token, valid_window=1)
    
    def is_account_locked(self):
        """Check if account is locked"""
        if self.locked_until and datetime.utcnow() < self.locked_until:
            return True
        return False
    
    def record_failed_login(self):
        """Record failed login attempt"""
        self.failed_login_attempts += 1
        if self.failed_login_attempts >= 5:
            from datetime import timedelta
            self.locked_until = datetime.utcnow() + timedelta(minutes=15)
        db.session.commit()
    
    def reset_login_attempts(self):
        """Reset login attempts after successful login"""
        self.failed_login_attempts = 0
        self.locked_until = None
        self.last_login = datetime.utcnow()
        db.session.commit()
    
    def __repr__(self):
        return f'<User {self.username}>'


class Organization(db.Model):
    """Organization model"""
    __tablename__ = 'organization'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False, unique=True)
    description = db.Column(db.Text)
    domain = db.Column(db.String(255), unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    users = db.relationship('User', back_populates='organization', cascade='all, delete-orphan')
    campaigns = db.relationship('Campaign', back_populates='organization', cascade='all, delete-orphan')
    templates = db.relationship('Template', back_populates='organization', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Organization {self.name}>'


class Campaign(db.Model):
    """Phishing campaign model"""
    __tablename__ = 'campaign'
    
    STATUS_DRAFT = 'draft'
    STATUS_ACTIVE = 'active'
    STATUS_COMPLETED = 'completed'
    STATUS_PAUSED = 'paused'
    
    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organization.id'), nullable=False)
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    template_id = db.Column(db.Integer, db.ForeignKey('template.id'), nullable=False)
    
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default=STATUS_DRAFT, nullable=False)
    
    # Target groups (comma-separated departments or user IDs)
    target_departments = db.Column(db.Text)  # JSON array
    target_user_ids = db.Column(db.Text)  # JSON array
    
    # Landing page
    landing_page_id = db.Column(db.Integer, db.ForeignKey('landing_page.id'))
    
    # Scheduling
    scheduled_at = db.Column(db.DateTime)
    started_at = db.Column(db.DateTime)
    ended_at = db.Column(db.DateTime)
    
    # Statistics (denormalized for quick access)
    total_sent = db.Column(db.Integer, default=0)
    total_opened = db.Column(db.Integer, default=0)
    total_clicked = db.Column(db.Integer, default=0)
    total_submitted = db.Column(db.Integer, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organization = db.relationship('Organization', back_populates='campaigns')
    creator = db.relationship('User', back_populates='campaigns_created', foreign_keys=[creator_id])
    template = db.relationship('Template', back_populates='campaigns')
    email_tracking = db.relationship('EmailTracking', back_populates='campaign', cascade='all, delete-orphan')
    landing_page = db.relationship('LandingPage', back_populates='campaigns', foreign_keys=[landing_page_id])
    
    def get_stats(self):
        """Calculate campaign statistics"""
        total = self.email_tracking.count() or 1
        opened = sum(1 for e in self.email_tracking if e.opened)
        clicked = sum(1 for e in self.email_tracking if e.clicked)
        submitted = sum(1 for e in self.email_tracking if e.credentials_submitted)
        
        return {
            'total_sent': total,
            'total_opened': opened,
            'total_clicked': clicked,
            'total_submitted': submitted,
            'open_rate': (opened / total * 100) if total > 0 else 0,
            'click_rate': (clicked / total * 100) if total > 0 else 0,
            'submission_rate': (submitted / total * 100) if total > 0 else 0,
            'success_rate': (submitted / total * 100) if total > 0 else 0,
        }
    
    def __repr__(self):
        return f'<Campaign {self.name}>'


class Template(db.Model):
    """Email template model"""
    __tablename__ = 'template'
    
    TEMPLATE_TYPE_BANK = 'bank'
    TEMPLATE_TYPE_HR = 'hr'
    TEMPLATE_TYPE_IT = 'it'
    TEMPLATE_TYPE_CUSTOM = 'custom'
    
    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organization.id'), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(50), default=TEMPLATE_TYPE_CUSTOM)
    
    subject = db.Column(db.String(255), nullable=False)
    body = db.Column(db.Text, nullable=False)
    
    # Template variables: {{first_name}}, {{company}}, etc.
    sender_name = db.Column(db.String(255))
    sender_email = db.Column(db.String(255))
    
    is_public = db.Column(db.Boolean, default=False)  # Built-in templates
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organization = db.relationship('Organization', back_populates='templates')
    campaigns = db.relationship('Campaign', back_populates='template')
    
    def __repr__(self):
        return f'<Template {self.name}>'


class LandingPage(db.Model):
    """Fake landing page model"""
    __tablename__ = 'landing_page'
    
    PAGE_TYPE_BANK_LOGIN = 'bank_login'
    PAGE_TYPE_OFFICE365 = 'office365'
    PAGE_TYPE_GENERIC_LOGIN = 'generic_login'
    PAGE_TYPE_CUSTOM = 'custom'
    
    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organization.id'), nullable=False)
    
    name = db.Column(db.String(255), nullable=False)
    page_type = db.Column(db.String(50), default=PAGE_TYPE_GENERIC_LOGIN)
    
    # HTML content
    html_content = db.Column(db.Text, nullable=False)
    
    # Unique URL slug for this page
    slug = db.Column(db.String(255), unique=True, index=True)
    
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    organization = db.relationship('Organization', foreign_keys=[organization_id])
    campaigns = db.relationship('Campaign', back_populates='landing_page', foreign_keys='Campaign.landing_page_id')
    credential_captures = db.relationship('CredentialCapture', back_populates='landing_page')
    
    def __repr__(self):
        return f'<LandingPage {self.name}>'


class EmailTracking(db.Model):
    """Track email open/click events"""
    __tablename__ = 'email_tracking'
    
    id = db.Column(db.Integer, primary_key=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey('campaign.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    email_address = db.Column(db.String(255), nullable=False)
    
    # Tracking
    opened = db.Column(db.Boolean, default=False)
    opened_at = db.Column(db.DateTime)
    
    clicked = db.Column(db.Boolean, default=False)
    clicked_at = db.Column(db.DateTime)
    click_count = db.Column(db.Integer, default=0)
    
    credentials_submitted = db.Column(db.Boolean, default=False)
    submitted_at = db.Column(db.DateTime)
    
    # Device/browser info
    user_agent = db.Column(db.String(512))
    ip_address = db.Column(db.String(50))
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    campaign = db.relationship('Campaign', back_populates='email_tracking')
    user = db.relationship('User', back_populates='email_tracking')
    
    def __repr__(self):
        return f'<EmailTracking {self.email_address}>'


class CredentialCapture(db.Model):
    """Captured credentials from fake login page"""
    __tablename__ = 'credential_capture'
    
    id = db.Column(db.Integer, primary_key=True)
    email_tracking_id = db.Column(db.Integer, db.ForeignKey('email_tracking.id'), nullable=False)
    landing_page_id = db.Column(db.Integer, db.ForeignKey('landing_page.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    campaign_id = db.Column(db.Integer, db.ForeignKey('campaign.id'), nullable=False)
    
    # Encrypted credentials
    username_encrypted = db.Column(db.Text, nullable=False)
    password_encrypted = db.Column(db.Text, nullable=False)
    
    # Additional info
    user_agent = db.Column(db.String(512))
    ip_address = db.Column(db.String(50))
    submission_time = db.Column(db.Integer)  # Time taken to submit (seconds)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    landing_page = db.relationship('LandingPage', back_populates='credential_captures')
    user = db.relationship('User', back_populates='credentials_captured')
    
    def get_username(self):
        """Decrypt and get username"""
        return decrypt_data(self.username_encrypted)
    
    def set_username(self, username):
        """Encrypt and set username"""
        self.username_encrypted = encrypt_data(username)
    
    def get_password(self):
        """Decrypt and get password"""
        return decrypt_data(self.password_encrypted)
    
    def set_password(self, password):
        """Encrypt and set password"""
        self.password_encrypted = encrypt_data(password)
    
    def __repr__(self):
        return f'<CredentialCapture {self.id}>'


class AuditLog(db.Model):
    """Audit trail for security events"""
    __tablename__ = 'audit_log'
    
    EVENT_USER_LOGIN = 'user_login'
    EVENT_USER_LOGOUT = 'user_logout'
    EVENT_MFA_SETUP = 'mfa_setup'
    EVENT_CAMPAIGN_CREATED = 'campaign_created'
    EVENT_CAMPAIGN_SENT = 'campaign_sent'
    EVENT_CREDENTIALS_VIEWED = 'credentials_viewed'
    EVENT_TEMPLATE_CREATED = 'template_created'
    EVENT_FAILED_LOGIN = 'failed_login'
    EVENT_ACCOUNT_LOCKED = 'account_locked'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organization.id'), nullable=False)
    
    event_type = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text)
    ip_address = db.Column(db.String(50))
    user_agent = db.Column(db.String(512))
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    user = db.relationship('User', back_populates='audit_logs')
    organization = db.relationship('Organization')
    
    def __repr__(self):
        return f'<AuditLog {self.event_type}>'
