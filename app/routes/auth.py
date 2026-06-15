"""Authentication routes"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, current_user, login_required
from werkzeug.security import generate_password_hash
from app.models import db, User, Organization, AuditLog
from app.utils.auth import log_audit_event, get_client_ip, get_user_agent
from datetime import datetime

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Register new user"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        password_confirm = request.form.get('password_confirm')
        org_name = request.form.get('organization')
        
        # Validation
        if not username or not email or not password:
            flash('All fields are required.', 'danger')
            return redirect(url_for('auth.register'))
        
        if password != password_confirm:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('auth.register'))
        
        if len(password) < 8:
            flash('Password must be at least 8 characters long.', 'danger')
            return redirect(url_for('auth.register'))
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'danger')
            return redirect(url_for('auth.register'))
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return redirect(url_for('auth.register'))
        
        # Create organization if new
        if org_name:
            org = Organization.query.filter_by(name=org_name).first()
            if not org:
                org = Organization(name=org_name)
                db.session.add(org)
                db.session.flush()
        else:
            org = Organization.query.first()
            if not org:
                org = Organization(name='Default Organization')
                db.session.add(org)
                db.session.flush()
        
        # Create user
        user = User(
            username=username,
            email=email,
            organization_id=org.id,
            role=User.ROLE_ADMIN if User.query.count() == 0 else User.ROLE_EMPLOYEE
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        log_audit_event(
            AuditLog.EVENT_USER_LOGIN,
            f'New user registered: {username}',
            get_client_ip(request),
            get_user_agent(request)
        )
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Login user"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.is_account_locked():
            flash(f'Account is locked. Try again later.', 'danger')
            log_audit_event(
                AuditLog.EVENT_ACCOUNT_LOCKED,
                f'Account locked: {username}',
                get_client_ip(request),
                get_user_agent(request)
            )
            return redirect(url_for('auth.login'))
        
        if user and user.check_password(password):
            user.reset_login_attempts()
            
            # Check if MFA is enabled
            if user.mfa_enabled:
                session['user_id_for_mfa'] = user.id
                return redirect(url_for('auth.mfa_verify'))
            
            login_user(user, remember=request.form.get('remember') is not None)
            log_audit_event(
                AuditLog.EVENT_USER_LOGIN,
                f'User logged in',
                get_client_ip(request),
                get_user_agent(request)
            )
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard.index'))
        else:
            if user:
                user.record_failed_login()
            flash('Invalid username or password.', 'danger')
            log_audit_event(
                AuditLog.EVENT_FAILED_LOGIN,
                f'Failed login attempt: {username}',
                get_client_ip(request),
                get_user_agent(request)
            )
            return redirect(url_for('auth.login'))
    
    return render_template('auth/login.html')

@auth_bp.route('/mfa-verify', methods=['GET', 'POST'])
def mfa_verify():
    """Verify MFA token"""
    from flask import session as flask_session
    
    user_id = flask_session.get('user_id_for_mfa')
    if not user_id:
        return redirect(url_for('auth.login'))
    
    user = User.query.get(user_id)
    if not user:
        return redirect(url_for('auth.login'))
    
    if request.method == 'POST':
        token = request.form.get('token')
        if user.verify_mfa_token(token):
            login_user(user)
            flask_session.pop('user_id_for_mfa', None)
            flash('MFA verification successful!', 'success')
            return redirect(url_for('dashboard.index'))
        else:
            flash('Invalid MFA token.', 'danger')
    
    return render_template('auth/mfa_verify.html')

@auth_bp.route('/mfa-setup', methods=['GET', 'POST'])
@login_required
def mfa_setup():
    """Setup MFA for user"""
    if request.method == 'POST':
        token = request.form.get('token')
        if current_user.verify_mfa_token(token):
            current_user.mfa_enabled = True
            db.session.commit()
            log_audit_event(
                AuditLog.EVENT_MFA_SETUP,
                'MFA enabled',
                get_client_ip(request),
                get_user_agent(request)
            )
            flash('MFA setup successful!', 'success')
            return redirect(url_for('dashboard.index'))
        else:
            flash('Invalid MFA token.', 'danger')
    
    secret = current_user.setup_mfa()
    qr_uri = current_user.get_mfa_qr_uri()
    db.session.commit()
    
    return render_template('auth/mfa_setup.html', qr_uri=qr_uri, secret=secret)

@auth_bp.route('/logout')
@login_required
def logout():
    """Logout user"""
    log_audit_event(
        AuditLog.EVENT_USER_LOGOUT,
        'User logged out',
        get_client_ip(request),
        get_user_agent(request)
    )
    logout_user()
    flash('You have been logged out.', 'success')
    return redirect(url_for('auth.login'))
