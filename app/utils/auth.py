"""Authentication utilities"""
from functools import wraps
from flask import redirect, url_for, flash, current_app
from flask_login import current_user
from app.models import AuditLog, db
from datetime import datetime

def login_required_custom(f):
    """Custom login required decorator"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please log in first.', 'danger')
            return redirect(url_for('auth.login'))
        if not current_user.is_active:
            flash('Your account is inactive.', 'danger')
            return redirect(url_for('auth.logout'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(roles):
    """Decorator to check user role"""
    if isinstance(roles, str):
        roles = [roles]
    
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Please log in first.', 'danger')
                return redirect(url_for('auth.login'))
            
            if current_user.role not in roles:
                flash('You do not have permission to access this page.', 'danger')
                return redirect(url_for('dashboard.index'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def admin_required(f):
    """Decorator to require admin role"""
    return role_required('admin')(f)

def trainer_or_admin_required(f):
    """Decorator to require trainer or admin role"""
    return role_required(['admin', 'trainer'])(f)

def log_audit_event(event_type, description=None, ip_address=None, user_agent=None):
    """Log an audit event"""
    try:
        if current_user and current_user.is_authenticated:
            user_id = current_user.id
            org_id = current_user.organization_id
        else:
            user_id = None
            org_id = None
        
        audit = AuditLog(
            user_id=user_id,
            organization_id=org_id,
            event_type=event_type,
            description=description,
            ip_address=ip_address,
            user_agent=user_agent
        )
        db.session.add(audit)
        db.session.commit()
    except Exception as e:
        current_app.logger.error(f'Error logging audit event: {e}')

def get_client_ip(request):
    """Get client IP from request"""
    if request.environ.get('HTTP_CF_CONNECTING_IP'):
        # Behind Cloudflare
        return request.environ.get('HTTP_CF_CONNECTING_IP')
    elif request.environ.get('HTTP_X_FORWARDED_FOR'):
        # Behind proxy
        return request.environ.get('HTTP_X_FORWARDED_FOR').split(',')[0]
    else:
        return request.remote_addr

def get_user_agent(request):
    """Get user agent from request"""
    return request.headers.get('User-Agent', '')
