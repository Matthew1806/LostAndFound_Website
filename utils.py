"""
Utility functions for matching, notifications, and security
Core business logic for the Lost & Found system
"""

from models import db, LostItem, FoundItem, ItemMatch, Notification, ItemCategory
from flask_mail import Mail, Message
from flask import current_app
from datetime import datetime
import os
from werkzeug.utils import secure_filename
from PIL import Image
import io


class MatchingEngine:
    """
    Smart matching system for lost and found items
    Uses rule-based matching with confidence scoring
    """
    
    @staticmethod
    def calculate_match_score(lost_item, found_item):
        """
        Strict match: category, location, and date must all match exactly.
        Returns score 100 if all match, 0 otherwise, and reasons.
        """
        reasons = []
        if (
            lost_item.category == found_item.category and
            lost_item.location.strip().lower() == found_item.location_found.strip().lower() and
            lost_item.date_lost.date() == found_item.date_found.date()
        ):
            reasons.append(f"Category, location, and date all match.")
            return {
                'score': 100,
                'reasons': reasons,
                'description': 'Category, location, and date all match.'
            }
        else:
            if lost_item.category != found_item.category:
                reasons.append(f"Category mismatch: {lost_item.category} vs {found_item.category}")
            if lost_item.location.strip().lower() != found_item.location_found.strip().lower():
                reasons.append(f"Location mismatch: {lost_item.location} vs {found_item.location_found}")
            if lost_item.date_lost.date() != found_item.date_found.date():
                reasons.append(f"Date mismatch: {lost_item.date_lost.date()} vs {found_item.date_found.date()}")
            return {
                'score': 0,
                'reasons': reasons,
                'description': ' | '.join(reasons) if reasons else 'No match.'
            }
    
    @staticmethod
    def _colors_similar(color1, color2):
        """Check if two colors are similar (same hue family)"""
        color_families = {
            'red': ['red', 'crimson', 'maroon', 'cardinal'],
            'blue': ['blue', 'navy', 'cyan', 'azure'],
            'black': ['black', 'dark', 'grey', 'gray'],
            'white': ['white', 'cream', 'off-white'],
            'brown': ['brown', 'tan', 'beige'],
            'green': ['green', 'olive', 'emerald'],
        }
        
        color1_lower = color1.lower()
        color2_lower = color2.lower()
        
        for family, colors in color_families.items():
            if any(c in color1_lower for c in colors) and any(c in color2_lower for c in colors):
                return True
        
        return False
    
    @staticmethod
    def _locations_nearby(location1, location2):
        """Check if two locations are in the same campus area"""
        # Simplified location grouping for BatStateU campus
        location_groups = {
            'administration': ['admin', 'adminblock', 'president', 'registrar'],
            'library': ['library', 'lib', 'learning resource'],
            'science': ['science', 'chemistry', 'biology', 'physics'],
            'gym': ['gym', 'gymnasium', 'sports', 'athletic'],
            'cafeteria': ['cafeteria', 'cafe', 'food court', 'dining'],
        }
        
        loc1 = location1.lower()
        loc2 = location2.lower()
        
        for group, locations in location_groups.items():
            if any(l in loc1 for l in locations) and any(l in loc2 for l in locations):
                return True
        
        return False
    
    @staticmethod
    def find_matches(item, min_score=50):
        """
        Find potential matches for an item.
        Only strict matches (category, location, and date) are returned.
        """
        matches = []
        if isinstance(item, LostItem):
            found_items = FoundItem.query.filter(
                FoundItem.status.in_(['found', 'matched']),
                FoundItem.expires_at > datetime.utcnow()
            ).all()
            for found_item in found_items:
                result = MatchingEngine.calculate_match_score(item, found_item)
                if result['score'] == 100:
                    matches.append({
                        'item': found_item,
                        'score': result['score'],
                        'reasons': result['reasons'],
                        'description': result['description']
                    })
        else:  # FoundItem
            lost_items = LostItem.query.filter(
                LostItem.status.in_(['reported', 'matched']),
                LostItem.expires_at > datetime.utcnow()
            ).all()
            for lost_item in lost_items:
                result = MatchingEngine.calculate_match_score(lost_item, item)
                if result['score'] == 100:
                    matches.append({
                        'item': lost_item,
                        'score': result['score'],
                        'reasons': result['reasons'],
                        'description': result['description']
                    })
        return matches
    
    @staticmethod
    def find_matches_found_item(found_item, min_score=50):
        """
        Find potential matches for a found item (user reported)
        Alias for find_matches to explicitly handle FoundItem
        """
        return MatchingEngine.find_matches(found_item, min_score)


class NotificationService:
    """
    Service for sending email notifications to users
    Handles match alerts, approval notifications, pickup information
    """
    
    mail = None
    
    @staticmethod
    def init_mail(app):
        """Initialize Flask-Mail with app context"""
        NotificationService.mail = Mail(app)
    
    @staticmethod
    def send_match_found_email(user, found_item, match_score):
        """
        Send email when a potential match is found
        High-priority notification with pickup details
        """
        if NotificationService.mail is None:
            return False
        
        subject = "🔍 BatStateU Lost & Found: Possible Match Found!"
        
        html_body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; color: #374151;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <div style="background-color: #0088CB; color: white; padding: 20px; border-radius: 8px; margin-bottom: 20px;">
                        <h2 style="margin: 0;">🎉 We Found a Match!</h2>
                    </div>
                    
                    <p>Hi {user.get_full_name()},</p>
                    
                    <p>Great news! We found a possible match for your lost <strong>{found_item.get_category_icon()}</strong>.</p>
                    
                    <div style="background-color: #F3F4F6; padding: 15px; border-radius: 8px; margin: 20px 0;">
                        <p><strong>Match Details:</strong></p>
                        <ul>
                            <li><strong>Item:</strong> {found_item.description or found_item.category.title()}</li>
                            <li><strong>Color:</strong> {found_item.color or 'Not specified'}</li>
                            <li><strong>Found Location:</strong> {found_item.location_found}</li>
                            <li><strong>Confidence Score:</strong> {match_score}%</li>
                        </ul>
                    </div>
                    
                    <p>Please visit your dashboard to review and claim this item.</p>
                    
                    <div style="text-align: center; margin: 20px 0;">
                        <a href="http://localhost:5000/dashboard" style="background-color: #0088CB; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block;">View Match</a>
                    </div>
                    
                    <hr style="border: none; border-top: 1px solid #E5E7EB; margin: 20px 0;">
                    
                    <div style="background-color: #0088CB; color: white; padding: 15px; border-radius: 8px;">
                        <p style="margin: 0; font-size: 12px;"><strong>Your BatStateU data is protected.</strong> This is a secure notification from our Lost & Found Management System.</p>
                    </div>
                </div>
            </body>
        </html>
        """
        
        msg = Message(
            subject=subject,
            recipients=[user.email],
            html=html_body
        )
        
        try:
            NotificationService.mail.send(msg)
            
            # Log notification to database
            notification = Notification(
                user_id=user.id,
                notification_type='match_found',
                subject=subject,
                message=f"Possible match found for {found_item.category}",
                related_item_id=found_item.id,
                delivery_status='sent'
            )
            db.session.add(notification)
            db.session.commit()
            
            return True
        except Exception as e:
            current_app.logger.error(f"Failed to send match notification: {str(e)}")
            
            # Log failed notification
            notification = Notification(
                user_id=user.id,
                notification_type='match_found',
                subject=subject,
                message=f"Possible match found for {found_item.category}",
                related_item_id=found_item.id,
                delivery_status='failed'
            )
            db.session.add(notification)
            db.session.commit()
            
            return False
    
    @staticmethod
    def send_claim_approved_email(user, claim):
        """Send email when claim is approved"""
        subject = "✅ BatStateU Lost & Found: Your Item Claim Approved!"
        
        html_body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; color: #374151;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <div style="background-color: #22c55e; color: white; padding: 20px; border-radius: 8px; margin-bottom: 20px;">
                        <h2 style="margin: 0;">Claim Approved!</h2>
                    </div>
                    
                    <p>Hi {user.get_full_name()},</p>
                    
                    <p>Your claim has been verified and approved. Your item is ready for pickup!</p>
                    
                    <div style="background-color: #F3F4F6; padding: 15px; border-radius: 8px; margin: 20px 0;">
                        <p><strong>Pickup Instructions:</strong></p>
                        <p>{claim.pickup_instructions or 'Please visit the Lost & Found Office at the Administration Building.'}</p>
                    </div>
                    
                    <div style="text-align: center; margin: 20px 0;">
                        <a href="{current_app.config['SERVER_URL']}/dashboard" style="background-color: #ED1B2F; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block;">View Details</a>
                    </div>
                    
                    <hr style="border: none; border-top: 1px solid #E5E7EB; margin: 20px 0;">
                    
                    <div style="background-color: #0088CB; color: white; padding: 15px; border-radius: 8px;">
                        <p style="margin: 0; font-size: 12px;"><strong>Your BatStateU data is protected.</strong> This is a secure notification from our Lost & Found Management System.</p>
                    </div>
                </div>
            </body>
        </html>
        """
        
        msg = Message(
            subject=subject,
            recipients=[user.email],
            html=html_body
        )
        
        try:
            NotificationService.mail.send(msg)
            notification = Notification(
                user_id=user.id,
                notification_type='claim_approved',
                subject=subject,
                message='Your claim has been approved',
                delivery_status='sent'
            )
            db.session.add(notification)
            db.session.commit()
            return True
        except Exception as e:
            current_app.logger.error(f"Failed to send approval email: {str(e)}")
            return False


class FileUploadService:
    """
    Service for handling secure image uploads
    Validates file types and compresses images
    """
    
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
    MAX_WIDTH = 1200
    MAX_HEIGHT = 1200
    
    @staticmethod
    def allowed_file(filename):
        """Check if file extension is allowed"""
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in FileUploadService.ALLOWED_EXTENSIONS
    
    @staticmethod
    def save_upload(file, upload_folder='static/uploads'):
        """
        Save and optimize uploaded image
        Returns filename or None if failed
        """
        if not file or file.filename == '':
            return None
        
        if not FileUploadService.allowed_file(file.filename):
            return None
        
        try:
            # Create upload folder if it doesn't exist
            os.makedirs(upload_folder, exist_ok=True)
            
            # Generate secure filename
            original_filename = secure_filename(file.filename)
            filename = f"{datetime.utcnow().timestamp()}_{original_filename}"
            filepath = os.path.join(upload_folder, filename)
            
            # Open and optimize image
            img = Image.open(file.stream)
            
            # Convert RGBA to RGB if necessary
            if img.mode in ('RGBA', 'LA', 'P'):
                rgb_img = Image.new('RGB', img.size, (255, 255, 255))
                rgb_img.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                img = rgb_img
            
            # Resize if necessary
            if img.width > FileUploadService.MAX_WIDTH or img.height > FileUploadService.MAX_HEIGHT:
                img.thumbnail((FileUploadService.MAX_WIDTH, FileUploadService.MAX_HEIGHT), Image.Resampling.LANCZOS)
            
            # Save optimized image
            img.save(filepath, 'JPEG', quality=85, optimize=True)
            
            return filename
        
        except Exception as e:
            current_app.logger.error(f"File upload error: {str(e)}")
            return None
    
    @staticmethod
    def delete_file(filename, upload_folder='static/uploads'):
        """Delete uploaded file"""
        try:
            filepath = os.path.join(upload_folder, filename)
            if os.path.exists(filepath):
                os.remove(filepath)
                return True
        except Exception as e:
            current_app.logger.error(f"File deletion error: {str(e)}")
        
        return False


class SecurityService:
    """
    Security utilities for the application
    Handles ID masking, session management, and data protection
    """
    
    @staticmethod
    def mask_student_id(student_id):
        """Mask student ID - show only last 3 digits"""
        if not student_id:
            return None
        return f"***{student_id[-3:]}"
    
    @staticmethod
    def mask_phone(phone):
        """Mask phone number - show only last 4 digits"""
        if not phone:
            return None
        return f"***-***-{phone[-4:]}"
    
    @staticmethod
    def mask_email(email):
        """Mask email - show first letter and domain"""
        if not email or '@' not in email:
            return None
        local, domain = email.split('@')
        return f"{local[0]}***@{domain}"
    
    @staticmethod
    def generate_pickup_code():
        """Generate a random pickup verification code"""
        import secrets
        return secrets.token_hex(4).upper()
