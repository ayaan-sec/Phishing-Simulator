"""Email template management routes"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.models import db, Template
from app.utils.auth import trainer_or_admin_required

template_bp = Blueprint('template', __name__, url_prefix='/templates')

@template_bp.route('/')
@trainer_or_admin_required
def list_templates():
    """List templates"""
    templates = Template.query.filter_by(
        organization_id=current_user.organization_id
    ).all()
    
    # Add built-in templates
    builtin_templates = Template.query.filter_by(is_public=True).all()
    
    return render_template('template/list.html', templates=templates, builtin_templates=builtin_templates)

@template_bp.route('/create', methods=['GET', 'POST'])
@trainer_or_admin_required
def create_template():
    """Create new template"""
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        category = request.form.get('category', Template.TEMPLATE_TYPE_CUSTOM)
        subject = request.form.get('subject')
        body = request.form.get('body')
        sender_name = request.form.get('sender_name')
        sender_email = request.form.get('sender_email')
        
        if not name or not subject or not body:
            flash('Name, subject, and body are required.', 'danger')
            return redirect(url_for('template.create_template'))
        
        template = Template(
            organization_id=current_user.organization_id,
            name=name,
            description=description,
            category=category,
            subject=subject,
            body=body,
            sender_name=sender_name,
            sender_email=sender_email
        )
        
        db.session.add(template)
        db.session.commit()
        
        flash('Template created successfully!', 'success')
        return redirect(url_for('template.list_templates'))
    
    return render_template('template/create.html')

@template_bp.route('/<int:template_id>/edit', methods=['GET', 'POST'])
@trainer_or_admin_required
def edit_template(template_id):
    """Edit template"""
    template = Template.query.get_or_404(template_id)
    
    if template.organization_id != current_user.organization_id and not template.is_public:
        flash('You do not have permission to edit this template.', 'danger')
        return redirect(url_for('template.list_templates'))
    
    if request.method == 'POST':
        template.name = request.form.get('name')
        template.description = request.form.get('description')
        template.subject = request.form.get('subject')
        template.body = request.form.get('body')
        template.sender_name = request.form.get('sender_name')
        template.sender_email = request.form.get('sender_email')
        
        db.session.commit()
        flash('Template updated!', 'success')
        return redirect(url_for('template.list_templates'))
    
    return render_template('template/edit.html', template=template)

@template_bp.route('/<int:template_id>/delete', methods=['POST'])
@trainer_or_admin_required
def delete_template(template_id):
    """Delete template"""
    template = Template.query.get_or_404(template_id)
    
    if template.organization_id != current_user.organization_id:
        return jsonify({'error': 'Permission denied'}), 403
    
    db.session.delete(template)
    db.session.commit()
    
    flash('Template deleted.', 'success')
    return redirect(url_for('template.list_templates'))
