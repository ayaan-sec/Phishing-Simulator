"""API routes"""
from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app.models import Campaign, User, CredentialCapture
from app.utils.auth import trainer_or_admin_required, get_client_ip, get_user_agent

api_bp = Blueprint('api', __name__, url_prefix='/api')

@api_bp.route('/campaigns/stats')
@trainer_or_admin_required
def campaign_stats():
    """Get campaign statistics for API"""
    campaigns = Campaign.query.filter_by(
        organization_id=current_user.organization_id
    ).all()
    
    stats = []
    for campaign in campaigns:
        campaign_stats = campaign.get_stats()
        stats.append({
            'id': campaign.id,
            'name': campaign.name,
            'status': campaign.status,
            **campaign_stats
        })
    
    return jsonify(stats)

@api_bp.route('/campaigns/<int:campaign_id>/stats')
@trainer_or_admin_required
def get_campaign_stats(campaign_id):
    """Get specific campaign statistics"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    if campaign.organization_id != current_user.organization_id:
        return jsonify({'error': 'Permission denied'}), 403
    
    return jsonify(campaign.get_stats())

@api_bp.route('/leaderboard')
@trainer_or_admin_required
def vulnerability_leaderboard():
    """Get employee vulnerability leaderboard"""
    employees = User.query.filter_by(
        organization_id=current_user.organization_id,
        role=User.ROLE_EMPLOYEE
    ).all()
    
    leaderboard = []
    for emp in employees:
        from app.models import EmailTracking
        tracking = EmailTracking.query.filter_by(user_id=emp.id).all()
        
        if tracking:
            clicked = sum(1 for t in tracking if t.clicked)
            submitted = sum(1 for t in tracking if t.credentials_submitted)
            total = len(tracking)
            
            leaderboard.append({
                'id': emp.id,
                'name': f"{emp.first_name} {emp.last_name}",
                'email': emp.email,
                'department': emp.department,
                'total_emails': total,
                'clicked': clicked,
                'submitted': submitted,
                'vulnerability_score': (clicked / total * 100) if total > 0 else 0
            })
    
    # Sort by vulnerability score (highest first)
    leaderboard.sort(key=lambda x: x['vulnerability_score'], reverse=True)
    
    return jsonify(leaderboard)

@api_bp.route('/credentials/<int:campaign_id>')
@trainer_or_admin_required
def get_captured_credentials(campaign_id):
    """Get captured credentials for campaign (admin only)"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    if campaign.organization_id != current_user.organization_id or current_user.role != User.ROLE_ADMIN:
        return jsonify({'error': 'Permission denied'}), 403
    
    captures = CredentialCapture.query.filter_by(campaign_id=campaign_id).all()
    
    credentials = []
    for capture in captures:
        try:
            credentials.append({
                'id': capture.id,
                'email': capture.user.email,
                'username': capture.get_username(),
                'password': capture.get_password(),
                'submitted_at': capture.created_at.isoformat(),
                'submission_time': capture.submission_time,
                'ip_address': capture.ip_address
            })
        except:
            pass
    
    return jsonify(credentials)

@api_bp.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy'})
