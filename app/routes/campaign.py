"""Campaign management routes"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.models import db, Campaign, Template, LandingPage, EmailTracking, User
from app.utils.auth import trainer_or_admin_required
import json
from datetime import datetime

campaign_bp = Blueprint('campaign', __name__, url_prefix='/campaigns')

@campaign_bp.route('/')
@trainer_or_admin_required
def list_campaigns():
    """List all campaigns"""
    campaigns = Campaign.query.filter_by(
        organization_id=current_user.organization_id
    ).all()
    
    return render_template('campaign/list.html', campaigns=campaigns)

@campaign_bp.route('/create', methods=['GET', 'POST'])
@trainer_or_admin_required
def create_campaign():
    """Create new campaign"""
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        template_id = request.form.get('template_id')
        target_departments = request.form.getlist('target_departments')
        
        if not name or not template_id:
            flash('Campaign name and template are required.', 'danger')
            return redirect(url_for('campaign.create_campaign'))
        
        template = Template.query.get(template_id)
        if not template or template.organization_id != current_user.organization_id:
            flash('Invalid template selected.', 'danger')
            return redirect(url_for('campaign.create_campaign'))
        
        campaign = Campaign(
            organization_id=current_user.organization_id,
            creator_id=current_user.id,
            template_id=template_id,
            name=name,
            description=description,
            target_departments=json.dumps(target_departments),
            status=Campaign.STATUS_DRAFT
        )
        
        db.session.add(campaign)
        db.session.commit()
        
        flash('Campaign created successfully!', 'success')
        return redirect(url_for('campaign.edit_campaign', campaign_id=campaign.id))
    
    templates = Template.query.filter_by(
        organization_id=current_user.organization_id
    ).all()
    
    return render_template('campaign/create.html', templates=templates)

@campaign_bp.route('/<int:campaign_id>/edit', methods=['GET', 'POST'])
@trainer_or_admin_required
def edit_campaign(campaign_id):
    """Edit campaign"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    if campaign.organization_id != current_user.organization_id:
        flash('You do not have permission to edit this campaign.', 'danger')
        return redirect(url_for('campaign.list_campaigns'))
    
    if request.method == 'POST':
        campaign.name = request.form.get('name')
        campaign.description = request.form.get('description')
        
        landing_page_id = request.form.get('landing_page_id')
        if landing_page_id:
            campaign.landing_page_id = landing_page_id
        
        db.session.commit()
        flash('Campaign updated!', 'success')
        return redirect(url_for('campaign.view_campaign', campaign_id=campaign.id))
    
    landing_pages = LandingPage.query.filter_by(
        organization_id=current_user.organization_id
    ).all()
    
    return render_template('campaign/edit.html', campaign=campaign, landing_pages=landing_pages)

@campaign_bp.route('/<int:campaign_id>')
@trainer_or_admin_required
def view_campaign(campaign_id):
    """View campaign details and statistics"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    if campaign.organization_id != current_user.organization_id:
        flash('You do not have permission to view this campaign.', 'danger')
        return redirect(url_for('campaign.list_campaigns'))
    
    stats = campaign.get_stats()
    email_tracking = EmailTracking.query.filter_by(campaign_id=campaign_id).all()
    
    return render_template('campaign/view.html', campaign=campaign, stats=stats, tracking=email_tracking)

@campaign_bp.route('/<int:campaign_id>/send', methods=['POST'])
@trainer_or_admin_required
def send_campaign(campaign_id):
    """Send/activate campaign"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    if campaign.organization_id != current_user.organization_id:
        return jsonify({'error': 'Permission denied'}), 403
    
    if campaign.status != Campaign.STATUS_DRAFT:
        return jsonify({'error': 'Campaign can only be sent from draft status'}), 400
    
    if not campaign.landing_page_id:
        return jsonify({'error': 'Campaign must have a landing page'}), 400
    
    # Get target users
    target_departments = json.loads(campaign.target_departments or '[]')
    
    if target_departments:
        users = User.query.filter(
            User.organization_id == current_user.organization_id,
            User.department.in_(target_departments),
            User.role == User.ROLE_EMPLOYEE
        ).all()
    else:
        users = User.query.filter_by(
            organization_id=current_user.organization_id,
            role=User.ROLE_EMPLOYEE
        ).all()
    
    # Create email tracking records
    for user in users:
        tracking = EmailTracking(
            campaign_id=campaign_id,
            user_id=user.id,
            email_address=user.email
        )
        db.session.add(tracking)
    
    campaign.status = Campaign.STATUS_ACTIVE
    campaign.started_at = datetime.utcnow()
    campaign.total_sent = len(users)
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': f'Campaign sent to {len(users)} employees',
        'total_sent': len(users)
    })

@campaign_bp.route('/<int:campaign_id>/pause', methods=['POST'])
@trainer_or_admin_required
def pause_campaign(campaign_id):
    """Pause campaign"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    if campaign.organization_id != current_user.organization_id:
        return jsonify({'error': 'Permission denied'}), 403
    
    campaign.status = Campaign.STATUS_PAUSED
    db.session.commit()
    
    return jsonify({'success': True})

@campaign_bp.route('/<int:campaign_id>/delete', methods=['POST'])
@trainer_or_admin_required
def delete_campaign(campaign_id):
    """Delete campaign"""
    campaign = Campaign.query.get_or_404(campaign_id)
    
    if campaign.organization_id != current_user.organization_id:
        return jsonify({'error': 'Permission denied'}), 403
    
    db.session.delete(campaign)
    db.session.commit()
    
    flash('Campaign deleted.', 'success')
    return redirect(url_for('campaign.list_campaigns'))
