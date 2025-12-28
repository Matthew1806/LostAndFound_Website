# 🎓 BatStateU Campus Lost & Found Management System

A modern, mobile-first web application for managing lost and found items on the Batangas State University campus. Built with Flask, PostgreSQL, and Tailwind CSS with BatStateU branding.

## ⚠️ Gmail-Only Authentication

**This system requires Gmail accounts (@gmail.com) for all registrations and logins.**
- Students and staff must use their actual Gmail accounts
- Only valid Gmail addresses are accepted
- Non-Gmail accounts (corporate email, etc.) will be rejected

## 🎯 Features

### 🏫 User Features
- **30-Second Lost Item Reporting** - Quick wizard form with progress indicator
- **Live Search & Filtering** - Real-time item search by category, color, location
- **Smart Matching System** - AI-powered automatic matching of lost/found items
- **Email Notifications** - Instant alerts when matches are found
- **Dashboard** - Track reported items and claims
- **ID Express Lane** - Fast track for lost BatStateU IDs

### 👨‍💼 Admin Features
- **Fast Found Item Logging** - Log items in under 10 seconds
- **Verification Interface** - Side-by-side claim verification
- **Bulk Actions** - Move, mark returned, or donate multiple items
- **Printable Tags** - Generate item identification tags
- **Analytics Dashboard** - Daily statistics and reporting
- **Match Management** - Review and verify automatic matches

## 🛠 Tech Stack

- **Backend**: Flask 2.3.3
- **Database**: PostgreSQL 13+
- **ORM**: SQLAlchemy 2.0
- **Authentication**: Flask-Login
- **Email**: Flask-Mail
- **Frontend**: HTML5 + Tailwind CSS 3
- **File Upload**: Pillow for image optimization

## 📋 Requirements

- Python 3.8+
- PostgreSQL 13+
- pip or conda

## 🚀 Installation

### 1. Clone/Setup Project
```bash
cd /path/to/LostAndFound
git clone <repo-url> .
```

### 2. Create Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Setup PostgreSQL Database

```sql
-- Create database
CREATE DATABASE lost_and_found_dev;

-- Create user (optional, for security)
CREATE USER lost_found_user WITH PASSWORD 'your_secure_password';
ALTER ROLE lost_found_user SET client_encoding TO 'utf8';
ALTER ROLE lost_found_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE lost_found_user SET default_transaction_deferrable TO on;
ALTER ROLE lost_found_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE lost_and_found_dev TO lost_found_user;
```

### 5. Configure Environment Variables

Create `.env` file in project root:
```bash
# Flask Configuration
FLASK_ENV=development
FLASK_APP=app.py
SECRET_KEY=your-very-secret-key-change-in-production

# Database
DEV_DATABASE_URL=postgresql://lost_found_user:your_secure_password@localhost:5432/lost_and_found_dev
DATABASE_URL=postgresql://user:password@hostname:5432/lost_and_found_prod

# Mail Configuration
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
MAIL_DEFAULT_SENDER=noreply@batstateulostfound.edu

# Server
SERVER_URL=http://localhost:5000
```

### 6. Initialize Database

```bash
python
>>> from app import create_app, db
>>> app = create_app()
>>> with app.app_context():
...     db.create_all()
>>> exit()
```

### 7. Run Development Server

```bash
python app.py
```

Visit: `http://localhost:5000`

## 📊 Database Schema

### Users Table
```sql
CREATE TABLE users (
    id VARCHAR(36) PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    student_id VARCHAR(50) UNIQUE,
    role VARCHAR(20) DEFAULT 'student',
    is_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Lost Items Table
```sql
CREATE TABLE lost_items (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id),
    category VARCHAR(50) NOT NULL,
    color VARCHAR(100),
    description TEXT,
    location VARCHAR(200) NOT NULL,
    status VARCHAR(20) DEFAULT 'reported',
    image_filename VARCHAR(255),
    date_lost TIMESTAMP NOT NULL,
    reported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Found Items Table
```sql
CREATE TABLE found_items (
    id VARCHAR(36) PRIMARY KEY,
    category VARCHAR(50) NOT NULL,
    color VARCHAR(100),
    description TEXT,
    location_found VARCHAR(200) NOT NULL,
    status VARCHAR(20) DEFAULT 'found',
    image_filename VARCHAR(255),
    date_found TIMESTAMP NOT NULL,
    logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL,
    item_tag_number VARCHAR(50) UNIQUE,
    storage_location VARCHAR(200),
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Item Matches Table
```sql
CREATE TABLE item_matches (
    id VARCHAR(36) PRIMARY KEY,
    lost_item_id VARCHAR(36) NOT NULL REFERENCES lost_items(id),
    found_item_id VARCHAR(36) NOT NULL REFERENCES found_items(id),
    confidence_score INTEGER DEFAULT 0,
    match_reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    admin_verified BOOLEAN DEFAULT FALSE,
    verified_by VARCHAR(36) REFERENCES users(id),
    verified_at TIMESTAMP
);
```

### Claims Table
```sql
CREATE TABLE claims (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id),
    lost_item_id VARCHAR(36) NOT NULL REFERENCES lost_items(id),
    found_item_id VARCHAR(36) REFERENCES found_items(id),
    status VARCHAR(20) DEFAULT 'pending',
    description TEXT,
    claimed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    verified_at TIMESTAMP,
    completed_at TIMESTAMP,
    pickup_instructions TEXT,
    rejection_reason TEXT
);
```

### Notifications Table
```sql
CREATE TABLE notifications (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id),
    notification_type VARCHAR(50) NOT NULL,
    subject VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    related_item_id VARCHAR(36),
    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    read_at TIMESTAMP,
    delivery_status VARCHAR(20) DEFAULT 'sent'
);
```

## 🎨 BatStateU Color Scheme

- **Primary Red**: `#ED1B2F` - Main CTAs, headers
- **Dark Red**: `#BD081C` - Hover states, alerts
- **Blue**: `#0088CB` - Secondary actions, links
- **Light Gray**: `#F3F4F6` - Cards, sections
- **Dark Gray**: `#374151` - Text content

## 📂 Project Structure

```
LostAndFound/
├── app.py                 # Flask app factory
├── config.py             # Configuration management
├── models.py             # SQLAlchemy models
├── utils.py              # Business logic (matching, email, file upload)
├── requirements.txt      # Python dependencies
├── tailwind.config.js    # Tailwind CSS configuration
├── .env                  # Environment variables (not in git)
├── routes/
│   ├── auth.py          # Authentication routes
│   ├── main.py          # Public routes
│   ├── user.py          # User dashboard routes
│   ├── admin.py         # Admin routes
│   └── api.py           # API endpoints
├── templates/
│   ├── base/
│   │   └── layout.html  # Base template with navigation
│   ├── main/
│   │   ├── index.html   # Landing page
│   │   └── item_detail.html
│   ├── auth/
│   │   ├── login.html
│   │   └── register.html
│   ├── user/
│   │   ├── dashboard.html
│   │   └── report_lost.html
│   └── admin/
│       ├── dashboard.html
│       ├── log_found.html
│       └── pending_claims.html
├── static/
│   ├── css/             # Custom CSS
│   ├── js/              # JavaScript
│   └── uploads/         # User uploaded images
```

## 🔐 Security Features

- ✅ Password hashing with Werkzeug
- ✅ CSRF protection with Flask-WTF
- ✅ Session cookie security (HttpOnly, Secure, SameSite)
- ✅ ID masking (show last 3 digits only)
- ✅ Email masking for privacy
- ✅ Secure file uploads with validation
- ✅ Login required for sensitive operations
- ✅ Admin role verification
- ✅ SQL injection protection (SQLAlchemy)

## 📧 Email Notifications

The system sends automated emails for:
- ✉️ Match found alerts
- ✉️ Claim approval notifications
- ✉️ Pickup ready messages
- ✉️ Password reset links

### Gmail Setup (for development)
1. Enable 2-Factor Authentication
2. Generate App Password at: myaccount.google.com/apppasswords
3. Use generated password in `.env` as `MAIL_PASSWORD`

## 🧪 Testing

Create test admin account:
```python
from app import create_app, db
from models import User

app = create_app()
with app.app_context():
    admin = User(
        email='admin@batstateU.edu',
        first_name='Admin',
        last_name='User',
        role='admin'
    )
    admin.set_password('admin123')
    db.session.add(admin)
    db.session.commit()
    print("Admin user created!")
```

## 📝 API Endpoints

### Search
- `GET /api/search/items?q=&category=&location=` - Search found items

### Matching
- `GET /api/matches/<item_id>` - Get matches for an item
- `POST /api/match/<match_id>/verify` - Admin verify match

### User
- `GET /user/dashboard` - User dashboard
- `POST /user/report-lost` - Report lost item
- `POST /user/claim/<found_item_id>` - Claim found item

### Admin
- `GET /admin/dashboard` - Admin dashboard
- `POST /admin/log-found` - Log found item (fast form)
- `GET /admin/claims/pending` - View pending claims
- `POST /admin/claim/<claim_id>/approve` - Approve claim
- `POST /admin/item/<item_id>/mark-returned` - Mark as returned

## 🚢 Deployment

### Production Checklist
- [ ] Set `FLASK_ENV=production`
- [ ] Use strong `SECRET_KEY`
- [ ] Enable `SESSION_COOKIE_SECURE=True`
- [ ] Use production database
- [ ] Configure proper email service
- [ ] Set up HTTPS/SSL
- [ ] Use gunicorn/uwsgi server
- [ ] Set up reverse proxy (Nginx)
- [ ] Configure backups
- [ ] Monitor logs and errors
- [ ] Set up rate limiting
- [ ] Enable admin authentication

### Production Deployment with Gunicorn

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

## 🐛 Troubleshooting

### Database Connection Error
```bash
# Check PostgreSQL is running
psql -U postgres -d postgres -c "SELECT 1;"

# Test connection string in Python
python -c "from sqlalchemy import create_engine; engine = create_engine('your_connection_string'); print(engine.execute('SELECT 1'))"
```

### Email Not Sending
- Check `.env` configuration
- Verify Gmail app password (not regular password)
- Check firewall/network access to SMTP server
- Review Flask-Mail logs

### Upload Issues
- Ensure `static/uploads/` directory exists and is writable
- Check file size limits (max 16MB)
- Verify allowed file types in config

## 📄 License

This project is for Batangas State University.

## 👨‍💻 Contributors

Developed for BatStateU Lost & Found Management System.

---

**"Your BatStateU data is protected."** 🛡️
