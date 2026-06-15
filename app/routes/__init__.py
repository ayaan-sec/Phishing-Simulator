"""Routes blueprint initialization"""
from app.routes.auth import auth_bp
from app.routes.dashboard import dashboard_bp
from app.routes.campaign import campaign_bp
from app.routes.template import template_bp
from app.routes.phishing import phishing_bp
from app.routes.api import api_bp

__all__ = ['auth_bp', 'dashboard_bp', 'campaign_bp', 'template_bp', 'phishing_bp', 'api_bp']
