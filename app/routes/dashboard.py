"""Dashboard routes"""
from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models import Campaign, EmailTracking, User
from app.utils.auth import trainer_or_admin_required, role_required
from sqlalchemy import func

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
@login_required
def index():
    """Main dashboard"""
    if current_user.role == User.ROLE_EMPLOYEE:
        # Show employee training results
        stats = get_employee_stats(current_user)
        return render_template('dashboard/employee.html', stats=stats)
    else:
        # Show admin/trainer dashboard
        stats = get_admin_stats()
        return render_template('dashboard/admin.html', stats=stats)

def get_admin_stats():
    """Get admin dashboard statistics"""
    total_campaigns = Campaign.query.filter_by(
        organization_id=current_user.organization_id
    ).count()
    
    active_campaigns = Campaign.query.filter_by(
        organization_id=current_user.organization_id,
        status=Campaign.STATUS_ACTIVE
    ).count()
    
    total_employees = User.query.filter_by(
        organization_id=current_user.organization_id,
        role=User.ROLE_EMPLOYEE
    ).count()
    
    total_tracking = EmailTracking.query.filter(
        EmailTracking.campaign_id.in_(
            Campaign.query.filter_by(organization_id=current_user.organization_id).with_entities(Campaign.id)
        )
    ).count()
    
    return {
        'total_campaigns': total_campaigns,
        'active_campaigns': active_campaigns,
        'total_employees': total_employees,
        'total_sent_emails': total_tracking,
    }

def get_employee_stats(user):
    """Get employee training statistics"""
    tracking = EmailTracking.query.filter_by(user_id=user.id).all()
    
    total = len(tracking)
    clicked = sum(1 for t in tracking if t.clicked)
    submitted = sum(1 for t in tracking if t.credentials_submitted)
    
    return {
        'total_emails_received': total,
        'clicked': clicked,
        'submitted': submitted,
        'click_rate': (clicked / total * 100) if total > 0 else 0,
        'submission_rate': (submitted / total * 100) if total > 0 else 0,
    }

@dashboard_bp.route('/analytics')
@trainer_or_admin_required
def analytics():
    """Analytics dashboard"""
    campaigns = Campaign.query.filter_by(
        organization_id=current_user.organization_id
    ).all()
    
    stats = {
        'campaigns': [c.get_stats() for c in campaigns]
    }
    
    return render_template('dashboard/analytics.html', stats=stats)
