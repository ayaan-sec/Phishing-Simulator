"""Main application entry point"""
import os
from dotenv import load_dotenv
from app import create_app, db
from app.models import User, Organization, Template, Campaign, LandingPage

# Load environment variables
load_dotenv()

# Create Flask app
app = create_app(os.environ.get('FLASK_ENV', 'development'))

@app.shell_context_processor
def make_shell_context():
    """Register models for flask shell"""
    return {
        'db': db,
        'User': User,
        'Organization': Organization,
        'Template': Template,
        'Campaign': Campaign,
        'LandingPage': LandingPage,
    }

@app.cli.command()
def init_db():
    """Initialize database with sample data"""
    db.create_all()
    
    # Create default organization
    if Organization.query.count() == 0:
        org = Organization(name='Demo Organization', description='Default organization for testing')
        db.session.add(org)
        db.session.flush()
        
        # Create admin user
        admin = User(
            username='admin',
            email='admin@example.com',
            organization_id=org.id,
            role=User.ROLE_ADMIN,
            first_name='Admin',
            last_name='User'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        
        # Create trainer user
        trainer = User(
            username='trainer',
            email='trainer@example.com',
            organization_id=org.id,
            role=User.ROLE_TRAINER,
            first_name='Trainer',
            last_name='User',
            department='HR'
        )
        trainer.set_password('trainer123')
        db.session.add(trainer)
        
        # Create sample employees
        for i in range(5):
            emp = User(
                username=f'employee{i+1}',
                email=f'employee{i+1}@example.com',
                organization_id=org.id,
                role=User.ROLE_EMPLOYEE,
                first_name=f'Employee',
                last_name=f'User {i+1}',
                department='Sales' if i % 2 == 0 else 'IT'
            )
            emp.set_password('emp123')
            db.session.add(emp)
        
        # Create sample templates
        templates = [
            {
                'name': 'Bank Account Update',
                'category': Template.TEMPLATE_TYPE_BANK,
                'subject': 'Urgent: Verify Your Bank Account',
                'body': 'Dear {{first_name}}, we need you to verify your account immediately.',
                'sender_name': 'Bank Security Team',
                'sender_email': 'security@bank.com'
            },
            {
                'name': 'HR Document Review',
                'category': Template.TEMPLATE_TYPE_HR,
                'subject': 'HR: Important Employee Document',
                'body': 'Please review the attached HR document and confirm receipt.',
                'sender_name': 'HR Department',
                'sender_email': 'hr@company.com'
            },
            {
                'name': 'IT System Update',
                'category': Template.TEMPLATE_TYPE_IT,
                'subject': 'System Maintenance Required',
                'body': 'Your system needs an immediate update. Please follow the link below.',
                'sender_name': 'IT Support',
                'sender_email': 'support@company.com'
            }
        ]
        
        for t in templates:
            template = Template(
                organization_id=org.id,
                **t
            )
            db.session.add(template)
        
        db.session.commit()
        print('Database initialized with sample data!')
    else:
        print('Database already initialized.')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
