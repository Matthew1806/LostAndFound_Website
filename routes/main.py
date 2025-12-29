"""
Main routes - Landing page, search, item details
Public-facing features of the application
"""

from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for, current_app
from flask_login import current_user
from models import db, FoundItem, LostItem, ItemCategory, ItemStatus, User, Notification
from datetime import datetime
from sqlalchemy import or_, and_

main_bp = Blueprint('main', __name__)

from utils import NotificationService, render_email_html


@main_bp.route('/')
def index():
    """
    Landing page - Interactive homepage
    Displays recently found items with live search
    """
    page = request.args.get('page', 1, type=int)
    
    # Get recently found items (last 24 hours)
    found_items = FoundItem.query.filter(
        FoundItem.status.in_([ItemStatus.FOUND, ItemStatus.MATCHED]),
        FoundItem.expires_at > datetime.utcnow()
    ).order_by(FoundItem.date_found.desc()).limit(6).all()

    # Get recently reported lost items (last 24 hours)
    lost_items = LostItem.query.filter(
        LostItem.status == ItemStatus.REPORTED,
        LostItem.expires_at > datetime.utcnow()
    ).order_by(LostItem.reported_at.desc()).limit(6).all()

    # Get statistics for status ticker
    returned_24h = db.session.query(db.func.count(FoundItem.id)).filter(
        FoundItem.status == ItemStatus.RETURNED,
        FoundItem.updated_at >= datetime.utcnow().replace(hour=0, minute=0, second=0)
    ).scalar()

    # Get category options for filters
    categories = ItemCategory.CHOICES

    return render_template(
        'main/index.html',
        found_items=found_items,
        lost_items=lost_items,
        returned_24h=returned_24h,
        categories=categories
    )


@main_bp.route('/search')
def search():
    """
    Search endpoint for filtering items
    Displays search results or returns JSON for AJAX
    """
    query = request.args.get('q', '').strip()
    category = request.args.get('category', '').strip()
    location = request.args.get('location', '').strip()
    page = request.args.get('page', 1, type=int)
    
    # Start with active found items
    items_query = FoundItem.query.filter(
        FoundItem.status.in_([ItemStatus.FOUND, ItemStatus.MATCHED]),
        FoundItem.expires_at > datetime.utcnow()
    )
    
    # Filter by search query (category, color, description)
    if query:
        items_query = items_query.filter(
            or_(
                FoundItem.category.ilike(f'%{query}%'),
                FoundItem.color.ilike(f'%{query}%'),
                FoundItem.description.ilike(f'%{query}%')
            )
        )
    
    # Filter by category
    if category:
        items_query = items_query.filter(FoundItem.category == category)
    
    # Filter by location
    if location:
        items_query = items_query.filter(FoundItem.location_found.ilike(f'%{location}%'))
    
    # Check if this is an AJAX request
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        # Return JSON for AJAX
        items = items_query.order_by(FoundItem.date_found.desc()).limit(50).all()
        
        return jsonify({
            'success': True,
            'count': len(items),
            'items': [
                {
                    'id': item.id,
                    'category': item.category,
                    'color': item.color or 'Not specified',
                    'location': item.location_found,
                    'description': item.description or '',
                    'image': f"/{item.image_filename}" if item.image_filename else None,
                    'date_found': item.date_found.strftime('%Y-%m-%d'),
                    'url': f'/item/{item.id}'
                }
                for item in items
            ]
        })
    else:
        # Return paginated HTML results
        items = items_query.order_by(FoundItem.date_found.desc()).paginate(page=page, per_page=12)
        categories = ItemCategory.CHOICES
        
        return render_template(
            'main/search_results.html',
            items=items,
            query=query,
            category=category,
            location=location,
            categories=categories
        )


@main_bp.route('/item/<item_id>')
def item_detail(item_id):
    """
    Item detail page
    Shows full item information and claim option
    """
    from flask_login import current_user
    # Try to get found item first
    item = FoundItem.query.get(item_id)
    is_owner = False
    if not item:
        # Try lost item
        item = LostItem.query.get(item_id)
        if not item:
            return render_template('errors/404.html'), 404
        if current_user.is_authenticated and item.user_id == str(current_user.id):
            is_owner = True
        return render_template('main/lost_item_detail.html', item=item, is_owner=is_owner)
    if current_user.is_authenticated and item.user_id == str(current_user.id):
        is_owner = True
    return render_template('main/item_detail.html', item=item, is_owner=is_owner)


@main_bp.route('/campus-map')
def campus_map():
    """
    Interactive campus map for location selection
    Used in report lost item form
    """
    return render_template('main/campus_map.html')


@main_bp.route('/about')
def about():
    """About page - Information about the system"""
    return render_template('main/about.html')


@main_bp.route('/id-express-lane')
def id_express_lane():
    """
    ID Express Lane - Fast search for lost BatStateU IDs
    High-visibility for students who lost their ID
    """
    page = request.args.get('page', 1, type=int)
    
    # Get found IDs only
    found_ids = FoundItem.query.filter(
        FoundItem.category == ItemCategory.IDENTIFICATION,
        FoundItem.status.in_([ItemStatus.FOUND, ItemStatus.MATCHED]),
        FoundItem.expires_at > datetime.utcnow()
    ).order_by(FoundItem.date_found.desc()).paginate(page=page, per_page=12)
    
    return render_template('main/id_express_lane.html', items=found_ids)


@main_bp.route('/faq')
def faq():
    """FAQ page - Frequently asked questions"""
    return render_template('main/faq.html')


@main_bp.route('/privacy')
def privacy():
    """Privacy policy page"""
    return render_template('main/privacy.html')


@main_bp.route('/contact', methods=['GET', 'POST'])
def contact():
    """Contact form — sends messages to the Lost & Found admin email"""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        subject = request.form.get('subject', '').strip() or 'Website Contact'
        message = request.form.get('message', '').strip()

        # If user is logged in, override submitted name/email with their account values
        if current_user.is_authenticated:
            try:
                name = current_user.get_full_name() or name
            except Exception:
                name = getattr(current_user, 'name', name)
            email = getattr(current_user, 'email', email)

        if not email or not message:
            flash('Please provide your email and a message.', 'danger')
            return render_template('main/contact.html', name=name, email=email, subject=subject, message=message)

        # Ensure mail is initialized
        if NotificationService.mail is None:
            current_app.logger.error('Mail service not initialized')
            flash('Mail service is not available right now. Try again later.', 'danger')
            return render_template('main/contact.html')

        try:
            from flask_mail import Message
            admin_email = current_app.config.get('MAIL_USERNAME', 'i.am.matthewcudala@gmail.com')

            safe_message = (message or '').replace('\n', '<br/>')
            body = f"<p><strong>From:</strong> {name or 'Anonymous'} &lt;{email}&gt;</p>"
            body += f"<p><strong>Subject:</strong> {subject}</p>"
            body += f"<div style='background:#F3F4F6;padding:12px;border-radius:6px;margin-top:10px;'>{safe_message}</div>"
            reply_link = current_app.config.get('SERVER_URL', '') + f"/admin/contact/{current_user.id if current_user.is_authenticated else ''}"
            html_body = render_email_html(title='New Contact Message', body_html=body, preheader=f'Contact form: {subject}', cta_text='Open Admin Reply', cta_url=reply_link)

            msg = Message(subject=f"{subject} — Contact Form", recipients=[admin_email], html=html_body)

            NotificationService.mail.send(msg)

            # Log notification for admin (recipient)
            admin_user = None
            if admin_email:
                admin_user = User.query.filter_by(email=admin_email).first()
            if not admin_user:
                admin_user = User.query.filter_by(role='admin').first()

            if admin_user:
                note = Notification(
                    user_id=admin_user.id,
                    notification_type='contact_message',
                    subject=f"{subject} — Contact Form",
                    message=f"From: {name or 'Anonymous'} <{email}>\n\n{message}",
                    delivery_status='sent'
                )
                db.session.add(note)
                db.session.commit()

            flash('Your message has been sent. Thank you!', 'success')
            return redirect(url_for('main.index'))
        except Exception as e:
            current_app.logger.error(f"Failed to send contact message: {str(e)}")
            flash('Failed to send your message. Please try again later.', 'danger')

    return render_template('main/contact.html')
