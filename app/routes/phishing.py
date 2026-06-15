"""Phishing simulation routes - Landing pages and credential capture"""
from flask import Blueprint, render_template, request, redirect, url_for, jsonify, session as flask_session
from app.models import (db, LandingPage, EmailTracking, CredentialCapture, Campaign)
from app.utils.auth import get_client_ip, get_user_agent
import uuid
from datetime import datetime
import secrets

phishing_bp = Blueprint('phishing', __name__)

# Template for fake Bank login
BANK_LOGIN_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Bank Login</title>
    <style>
        body { font-family: Arial; background: #f5f5f5; margin: 0; padding: 20px; }
        .container { max-width: 400px; margin: 50px auto; background: white; padding: 30px; border-radius: 5px; box-shadow: 0 0 10px rgba(0,0,0,0.1); }
        .logo { text-align: center; margin-bottom: 30px; font-size: 24px; font-weight: bold; color: #003d82; }
        .form-group { margin-bottom: 20px; }
        label { display: block; margin-bottom: 5px; font-weight: bold; }
        input[type="text"], input[type="password"] { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 3px; box-sizing: border-box; }
        button { width: 100%; padding: 10px; background: #003d82; color: white; border: none; border-radius: 3px; cursor: pointer; font-size: 16px; }
        button:hover { background: #002d5a; }
        .error { color: red; font-size: 12px; margin-top: 10px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="logo">🏦 SECURE BANK</div>
        <form id="loginForm">
            <div class="form-group">
                <label>Username</label>
                <input type="text" name="username" required>
            </div>
            <div class="form-group">
                <label>Password</label>
                <input type="password" name="password" required>
            </div>
            <button type="submit">Sign In</button>
            <div class="error" id="error"></div>
        </form>
    </div>
    <script>
        const startTime = Date.now();
        document.getElementById('loginForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            const submissionTime = Math.floor((Date.now() - startTime) / 1000);
            const formData = new FormData(e.target);
            const data = {
                username: formData.get('username'),
                password: formData.get('password'),
                submission_time: submissionTime
            };
            
            try {
                const response = await fetch(window.location.pathname + '/capture', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                const result = await response.json();
                if (result.success) {
                    document.getElementById('error').textContent = 'Login successful! Redirecting...';
                    setTimeout(() => {
                        window.location.href = '/phishing/success';
                    }, 1500);
                }
            } catch(err) {
                console.error(err);
            }
        });
    </script>
</body>
</html>
"""

@phishing_bp.route('/page/<slug>', methods=['GET', 'POST'])
def phishing_page(slug):
    """Serve fake phishing landing page"""
    landing_page = LandingPage.query.filter_by(slug=slug, is_active=True).first_or_404()
    
    # Get tracking token from query parameter
    tracking_token = request.args.get('t')
    if tracking_token:
        tracking = EmailTracking.query.filter_by(id=tracking_token).first()
        if tracking:
            tracking.clicked = True
            tracking.clicked_at = datetime.utcnow()
            tracking.click_count += 1
            tracking.user_agent = get_user_agent(request)
            tracking.ip_address = get_client_ip(request)
            db.session.commit()
            
            # Store tracking ID in session
            flask_session['tracking_id'] = tracking.id
    
    if request.method == 'POST':
        return phishing_capture(landing_page)
    
    return render_template('phishing/landing.html', 
                         page_html=landing_page.html_content,
                         slug=slug)

@phishing_bp.route('/page/<slug>/capture', methods=['POST'])
def phishing_capture(slug=None):
    """Capture credentials from phishing page"""
    if isinstance(slug, LandingPage):
        landing_page = slug
    else:
        landing_page = LandingPage.query.filter_by(slug=slug).first_or_404()
    
    data = request.get_json() if request.is_json else request.form
    username = data.get('username')
    password = data.get('password')
    submission_time = data.get('submission_time')
    
    if not username or not password:
        return jsonify({'success': False, 'error': 'Missing credentials'})
    
    # Get tracking info from session
    tracking_id = flask_session.get('tracking_id')
    tracking = EmailTracking.query.get(tracking_id) if tracking_id else None
    
    if not tracking:
        return jsonify({'success': False, 'error': 'Invalid tracking'})
    
    # Create credential capture record
    capture = CredentialCapture(
        email_tracking_id=tracking.id,
        landing_page_id=landing_page.id,
        user_id=tracking.user_id,
        campaign_id=tracking.campaign_id,
        user_agent=get_user_agent(request),
        ip_address=get_client_ip(request),
        submission_time=submission_time
    )
    
    capture.set_username(username)
    capture.set_password(password)
    
    # Update tracking
    tracking.credentials_submitted = True
    tracking.submitted_at = datetime.utcnow()
    
    db.session.add(capture)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Credentials captured'})

@phishing_bp.route('/success')
def phishing_success():
    """Success page after credential capture"""
    return render_template('phishing/success.html')

@phishing_bp.route('/tracking-pixel.gif')
def tracking_pixel():
    """1x1 GIF for email open tracking"""
    tracking_token = request.args.get('t')
    
    if tracking_token:
        tracking = EmailTracking.query.get(tracking_token)
        if tracking:
            tracking.opened = True
            tracking.opened_at = datetime.utcnow()
            tracking.user_agent = get_user_agent(request)
            tracking.ip_address = get_client_ip(request)
            db.session.commit()
    
    # Return 1x1 transparent GIF
    gif = b'\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff\x21\xf9\x04\x01\x00\x00\x00\x00\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02\x44\x01\x00\x3b'
    
    return gif, 200, {'Content-Type': 'image/gif', 'Cache-Control': 'no-cache, no-store, must-revalidate'}
