"""
Authentication routes - Login, Registration, Logout
Handles user authentication with Flask-Login
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User
from email_validator import validate_email, EmailNotValidError
from utils import NotificationService

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Register a new user account"""
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        password_confirm = request.form.get('password_confirm', '')
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        phone = request.form.get('phone', '').strip()
        student_id = request.form.get('student_id', '').strip()
        
        # Validation
        errors = []
        
        # Email validation
        try:
            valid = validate_email(email)
            email = valid.email
        except EmailNotValidError as e:
            errors.append(f"Invalid email: {str(e)}")
        
        # Gmail-only validation
        # Allow admin account to bypass Gmail-only restriction
        if email and not (email.lower().endswith('@gmail.com') or email.lower() == 'admin@batstateu.edu.ph'):
            errors.append("Only Gmail accounts (@gmail.com) are allowed (except admin)")
        
        # Check if user exists
        if User.query.filter_by(email=email).first():
            errors.append("Email already registered")
        
        # Password validation
        if len(password) < 8:
            errors.append("Password must be at least 8 characters")
        
        if password != password_confirm:
            errors.append("Passwords do not match")
        
        # Name validation
        if not first_name or not last_name:
            errors.append("First and last name are required")
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('auth/register.html')
        
        # Create user
        user = User(
            email=email,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            student_id=student_id if student_id else None,
            role='student'
        )
        user.set_password(password)
        
        # Generate verification code
        verification_code = user.generate_verification_code()
        
        db.session.add(user)
        db.session.commit()
        
        # Send verification email using NotificationService
        try:
            from flask_mail import Message
            from flask import current_app
            msg = Message(
                subject='📧 BatStateU Lost & Found - Verify Your Email',
                recipients=[user.email],
                html=f"""
                <html>
                    <body style="font-family: Arial, sans-serif; color: #374151;">
                        <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                            <div style="background-color: #0088CB; color: white; padding: 20px; border-radius: 8px; margin-bottom: 20px;">
                                <h2 style="margin: 0;">📧 Verify Your Email</h2>
                            </div>
                            
                            <p>Hi {user.get_full_name()},</p>
                            
                            <p>Welcome to BatStateU Lost & Found! To complete your registration, please verify your email address using the code below:</p>
                            
                            <div style="background-color: #F3F4F6; padding: 20px; border-radius: 8px; margin: 20px 0; text-align: center;">
                                <p style="margin: 0; font-size: 12px; color: #6B7280;">Your verification code:</p>
                                <p style="margin: 10px 0; font-size: 32px; font-weight: bold; letter-spacing: 4px; color: #0088CB;">{verification_code}</p>
                                <p style="margin: 0; font-size: 12px; color: #6B7280;">This code expires in 24 hours</p>
                            </div>
                            
                            <p>Or click the link below to verify:</p>
                            <div style="text-align: center; margin: 20px 0;">
                                <a href="http://localhost:5000/auth/verify-email?email={user.email}&code={verification_code}" 
                                   style="background-color: #0088CB; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block;">
                                   Verify Email
                                </a>
                            </div>
                            
                            <hr style="border: none; border-top: 1px solid #E5E7EB; margin: 20px 0;">
                            
                            <p style="font-size: 12px; color: #6B7280;">
                                If you didn't create this account, please ignore this email.<br>
                                Your account is secure and no one can use it until you verify your email.
                            </p>
                        </div>
                    </body>
                </html>
                """
            )
            from flask_mail import Mail
            mail = Mail(current_app)
            mail.send(msg)
        except Exception as e:
            current_app.logger.error(f"Failed to send verification email: {str(e)}")
        
        flash('Registration successful! Please check your email to verify your account.', 'success')
        return redirect(url_for('auth.verify_email_page', email=email))
    
    return render_template('auth/register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Login to user account"""
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        remember_me = request.form.get('remember_me') is not None
        
        # Gmail-only validation (allow admin)
        if email and not (email.lower().endswith('@gmail.com') or email.lower() == 'admin@batstateu.edu.ph'):
            flash('Only Gmail accounts (@gmail.com) are allowed (except admin)', 'danger')
            return render_template('auth/login.html')
        
        # Find user
        user = User.query.filter_by(email=email).first()
        
        # Check if email is verified
        if user and not user.is_verified:
            flash('Please verify your email first. Check your inbox for the verification code.', 'warning')
            return redirect(url_for('auth.verify_email_page', email=email))
        
        if user and user.check_password(password):
            login_user(user, remember=remember_me)
            next_page = request.args.get('next')
            
            # Redirect to appropriate dashboard
            if user.is_admin():
                return redirect(next_page) if next_page else redirect(url_for('admin.dashboard'))
            else:
                return redirect(next_page) if next_page else redirect(url_for('user.dashboard'))
        
        else:
            flash('Invalid email or password', 'danger')
    
    return render_template('auth/login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    """Logout current user"""
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.index'))


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    """Password reset request"""
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        user = User.query.filter_by(email=email).first()
        
        if user:
            # TODO: Implement password reset email
            flash('Password reset link sent to your email', 'success')
        else:
            # Don't reveal if email exists (security)
            flash('Password reset link sent to your email', 'success')
        
        return redirect(url_for('auth.login'))
    
    return render_template('auth/forgot_password.html')


@auth_bp.route('/verify-email', methods=['GET', 'POST'])
def verify_email_page():
    """Email verification page"""
    email = request.args.get('email', '').strip()
    
    if request.method == 'POST':
        code = request.form.get('verification_code', '').strip()
        user = User.query.filter_by(email=email).first()
        
        if not user:
            flash('User not found', 'danger')
            return redirect(url_for('auth.register'))
        
        if user.verify_email(code):
            db.session.commit()
            flash('Email verified successfully! You can now log in.', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash('Invalid or expired verification code', 'danger')
            return render_template('auth/verify_email.html', email=email)
    
    return render_template('auth/verify_email.html', email=email)


@auth_bp.route('/resend-verification', methods=['POST'])
def resend_verification():
    """Resend verification code to email"""
    email = request.form.get('email', '').strip()
    user = User.query.filter_by(email=email).first()
    
    if not user:
        flash('Email not found', 'danger')
        return redirect(url_for('auth.register'))
    
    if user.is_verified:
        flash('Your email is already verified', 'info')
        return redirect(url_for('auth.login'))
    
    # Generate new verification code
    verification_code = user.generate_verification_code()
    db.session.commit()
    
    # Send verification email
    try:
        from flask_mail import Message
        from flask import current_app
        msg = Message(
            subject='📧 BatStateU Lost & Found - New Verification Code',
            recipients=[user.email],
            html=f"""
            <html>
                <body style="font-family: Arial, sans-serif; color: #374151;">
                    <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                        <div style="background-color: #0088CB; color: white; padding: 20px; border-radius: 8px; margin-bottom: 20px;">
                            <h2 style="margin: 0;">📧 New Verification Code</h2>
                        </div>
                        
                        <p>Your new verification code is:</p>
                        
                        <div style="background-color: #F3F4F6; padding: 20px; border-radius: 8px; margin: 20px 0; text-align: center;">
                            <p style="margin: 0; font-size: 32px; font-weight: bold; letter-spacing: 4px; color: #0088CB;">{verification_code}</p>
                            <p style="margin: 10px 0; font-size: 12px; color: #6B7280;">This code expires in 24 hours</p>
                        </div>
                    </div>
                </body>
            </html>
            """
        )
        from flask_mail import Mail
        mail = Mail(current_app)
        mail.send(msg)
        flash('Verification code sent to your email', 'success')
    except Exception as e:
        current_app.logger.error(f"Failed to send verification email: {str(e)}")
        flash('Failed to send verification email. Please try again.', 'danger')
    
    return render_template('auth/verify_email.html', email=email)
