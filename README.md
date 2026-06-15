# Phishing Simulator - Security Awareness Training Platform

A comprehensive web-based platform for creating, sending, and tracking simulated phishing campaigns for employee security training.

## Features

### Core Functionality
- **User & Campaign Management**
  - Multi-role support (Admin, Trainer, Employee)
  - Organization-based access control
  - User management with departments

- **Phishing Template Builder**
  - Pre-built templates (Bank, HR, IT Support)
  - Custom template creation
  - Variable substitution support
  - Rich text email composition

- **Campaign Management**
  - Create and schedule campaigns
  - Target specific departments or all employees
  - Send simulated phishing emails (no actual email sending required for MVP)
  - Track campaign status (Draft, Active, Paused, Completed)

- **Fake Landing Pages**
  - Dynamic credential capture pages
  - Realistic UI mimicking popular services
  - Encrypted credential storage
  - Time tracking for submission

- **Analytics Dashboard**
  - Campaign statistics (open rate, click rate, submission rate)
  - Employee vulnerability leaderboard
  - Individual performance reports
  - Real-time tracking updates

### Security Features
- **Authentication & Authorization**
  - User registration and login
  - Role-based access control (RBAC)
  - Multi-Factor Authentication (MFA) with TOTP
  - Account lockout after failed attempts

- **Data Protection**
  - Encrypted credential storage (Fernet encryption)
  - Secure password hashing
  - Audit logging for all activities
  - Rate limiting on sensitive endpoints
  - XSS protection and input validation

- **Compliance & Auditing**
  - Comprehensive audit trail
  - Activity logging per user
  - IP address and user-agent tracking
  - Credentials view access logging

## Tech Stack

- **Backend**: Flask 2.3.3
- **Database**: SQLite (easily upgradeable to PostgreSQL)
- **Frontend**: Bootstrap 5 + Vanilla JavaScript
- **Charts**: Chart.js
- **Security**: 
  - pyotp (TOTP/MFA)
  - cryptography (AES encryption)
  - Werkzeug (password hashing)
- **Authentication**: Flask-Login

## Project Structure

```
phishing-simulator/
├── app/
│   ├── models/          # SQLAlchemy database models
│   ├── routes/          # Flask blueprints for routes
│   │   ├── auth.py      # Authentication routes
│   │   ├── dashboard.py # Dashboard routes
│   │   ├── campaign.py  # Campaign management
│   │   ├── template.py  # Template management
│   │   ├── phishing.py  # Phishing landing pages
│   │   └── api.py       # API endpoints
│   ├── templates/       # Jinja2 HTML templates
│   ├── static/          # CSS, JavaScript
│   ├── utils/           # Helper functions
│   └── __init__.py      # Flask app factory
├── config.py            # Configuration
├── run.py              # Application entry point
├── requirements.txt    # Python dependencies
└── README.md          # This file
```

## Installation & Setup

### 1. Clone and Setup

```bash
cd /home/deeto/Desktop/Work/Tazmeen/phishing-simulator
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Initialize Database

```bash
# Set Flask environment
export FLASK_APP=run.py
export FLASK_ENV=development

# Create database with sample data
flask init-db
```

### 3. Run the Application

```bash
python run.py
```

The application will be available at `http://localhost:5000`

### 4. Demo Credentials

- **Admin**: admin / admin123
- **Trainer**: trainer / trainer123
- **Employee**: employee1 / emp123

## Usage Guide

### For Administrators
1. **Create Templates**: Design phishing email templates
2. **Create Campaigns**: Set up campaigns with target departments
3. **Set Landing Pages**: Configure fake login pages
4. **Send Campaigns**: Activate campaigns to target employees
5. **View Analytics**: Monitor campaign results and employee vulnerability

### For Trainers
1. Create and manage campaigns
2. View detailed analytics
3. Generate vulnerability reports
4. Create training materials based on results

### For Employees
1. View training status
2. See personal click/submission rates
3. Access security awareness materials
4. Participate in training campaigns

## Database Models

### Core Models
- **User**: Authentication and profile management
- **Organization**: Multi-tenant organization support
- **Campaign**: Phishing campaign definition and management
- **Template**: Email template storage
- **LandingPage**: Fake login page configuration

### Tracking Models
- **EmailTracking**: Email open/click events
- **CredentialCapture**: Encrypted captured credentials
- **AuditLog**: Security event logging

## API Endpoints

### Campaign Statistics
```
GET /api/campaigns/stats
GET /api/campaigns/<campaign_id>/stats
```

### Employee Leaderboard
```
GET /api/leaderboard
```

### Credentials (Admin Only)
```
GET /api/credentials/<campaign_id>
```

## Security Implementation Details

### Encryption
- Credentials stored using Fernet symmetric encryption
- Encryption key managed via environment variables
- All sensitive data encrypted at rest

### Authentication
- Password hashing using Werkzeug pbkdf2:sha256
- TOTP-based MFA with QR code provisioning
- Session-based authentication with Flask-Login

### Audit Logging
- All administrative actions logged
- IP address and user-agent captured
- Detailed event descriptions
- Timestamps for all events

### Input Validation
- HTML escaping in templates
- CSRF protection via Flask-WTF
- Rate limiting on login attempts
- XSS prevention

## Development Notes

### Adding New Features

1. **New Route**:
   - Create blueprint in `app/routes/`
   - Register in `app/__init__.py`

2. **New Model**:
   - Add to `app/models/__init__.py`
   - Run `flask db migrate` if using Alembic

3. **New Template**:
   - Create HTML in `app/templates/`
   - Use `base.html` as parent template

### Testing

```bash
# Run with test config
export FLASK_ENV=testing
python -m pytest tests/
```

## Deployment Notes

### Production Setup
1. Change SECRET_KEY in config
2. Use PostgreSQL instead of SQLite
3. Enable HTTPS (set SESSION_COOKIE_SECURE = True)
4. Configure environment variables
5. Use gunicorn or similar WSGI server
6. Set up reverse proxy (nginx/Apache)
7. Regular backups of database

### Environment Variables
```
FLASK_ENV=production
SECRET_KEY=your-secret-key
DATABASE_URL=postgresql://user:pass@host/db
ENCRYPTION_KEY=your-fernet-key
```

## Troubleshooting

### Database Issues
```bash
# Reset database (CAUTION: deletes all data)
rm phishing_simulator.db
flask init-db
```

### MFA Issues
- Ensure time is synchronized on server
- Check TOTP token window tolerance

### Missing Templates
- Ensure `app/templates/` directory exists
- Check template directory names match blueprint names

## Performance Tips

- Add database indexes for frequently queried fields
- Use pagination for large result sets
- Cache analytics calculations
- Consider task queue (Celery) for bulk operations

## Legal & Ethical Notes

⚠️ **IMPORTANT**: This tool is designed for AUTHORIZED security awareness training ONLY.

- Obtain explicit written consent from all participants
- Use only within your own organization or with permission
- Comply with local laws and regulations
- Do not use for unauthorized social engineering
- Respect privacy and data protection regulations (GDPR, CCPA, etc.)

## Contributing

To contribute improvements:
1. Test thoroughly
2. Follow the existing code structure
3. Document changes
4. Submit pull requests

## License

This project is provided for educational and authorized security training purposes only.

## Support & Questions

For questions or issues:
1. Check the troubleshooting section
2. Review database logs
3. Check application logs in development mode

---

**Last Updated**: 2026-05-11
**Version**: 1.0 MVP
