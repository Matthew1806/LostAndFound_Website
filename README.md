
# 🎓 BatStateU Campus Lost & Found Management System

A modern, mobile-first web application for managing lost and found items at Batangas State University. Built with Flask, PostgreSQL, and Tailwind CSS, this system streamlines the process of reporting, tracking, and claiming lost and found items for both students and administrators.

---

## 🚀 Features

- Fast lost/found item reporting and logging
- Gmail-only authentication for security
- Smart matching engine for lost/found items
- Real-time search and filtering
- Email notifications for matches and claims
- Admin dashboard with analytics and bulk actions
- Secure file uploads and user privacy features

## 🛠️ Tech Stack

- **Backend:** Flask 2.3.3, SQLAlchemy 2.0
- **Database:** PostgreSQL 13+
- **Frontend:** HTML5, Tailwind CSS 3
- **Authentication:** Flask-Login
- **Email:** Flask-Mail

## 📦 Installation

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd LostAndFound
   ```
2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # On Windows
   # or
   source venv/bin/activate  # On Mac/Linux
   ```
3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Set up PostgreSQL database:**
   - Create a database and user as described in `schema.sql` or the instructions above.
5. **Configure environment variables:**
   - Copy `.env.example` to `.env` and fill in your credentials.
6. **Initialize the database:**
   ```bash
   python
   >>> from app import create_app, db
   >>> app = create_app()
   >>> with app.app_context():
   ...     db.create_all()
   >>> exit()
   ```
7. **Run the development server:**
   ```bash
   python app.py
   ```
   Visit [http://localhost:5000](http://localhost:5000)

## 📂 Project Structure

```
LostAndFound/
├── app.py
├── config.py
├── models.py
├── utils.py
├── requirements.txt
├── tailwind.config.js
├── routes/
│   ├── auth.py
│   ├── main.py
│   ├── user.py
│   ├── admin.py
│   └── api.py
├── templates/
│   ├── base/
│   ├── main/
│   ├── auth/
│   ├── user/
│   └── admin/
├── static/
│   └── uploads/
└── .env.example
```

## 🔒 Security

- Password hashing (Werkzeug)
- CSRF protection (Flask-WTF)
- Session cookie security
- SQL injection protection (SQLAlchemy)
- Admin role verification
- Secure file uploads

## 📧 Email Notifications

- Match found alerts
- Claim approval notifications
- Password reset links

## 📝 License

This project is intended for educational and internal use at Batangas State University.

## 👤 Contributor

- **Errol Matthew Cudala**

---

**"Your BatStateU data is protected."** 🛡️
