"""
Admin routes - Lost & Found office staff dashboard
Fast logging, bulk actions, verification, reporting
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from functools import wraps
from models import db, FoundItem, LostItem, Claim, ItemMatch, Notification, ItemStatus, ItemCategory, User
from utils import MatchingEngine, FileUploadService, NotificationService, render_email_html
from flask import current_app
from datetime import datetime, timedelta

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def admin_required(f):
    """Decorator to require admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('Admin access required', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function


@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    """
    Admin dashboard - Quick overview and fast actions
    Optimized for speed and efficiency
    """
    # Statistics
    # Matching reports count and recent matches
    # Only count strict matches (category, location, date)
    all_matches = ItemMatch.query.order_by(ItemMatch.created_at.desc()).all()
    strict_matches = []
    for match in all_matches:
        lost_item = LostItem.query.get(match.lost_item_id)
        found_item = FoundItem.query.get(match.found_item_id)
        if lost_item and found_item and \
           lost_item.category == found_item.category and \
           lost_item.location.strip().lower() == found_item.location_found.strip().lower() and \
           lost_item.date_lost.date() == found_item.date_found.date():
            strict_matches.append(match)
    matching_reports_count = len(strict_matches)
    # Only show matches where category, location, and date still match exactly
    recent_matches = strict_matches[:5]

    stats = {
        'matching_reports': matching_reports_count,
        'pending_claims': Claim.query.filter_by(status='pending').count(),
        'total_lost': LostItem.query.filter_by(status=ItemStatus.REPORTED).count(),
        'total_found': FoundItem.query.filter_by(status=ItemStatus.FOUND).count(),
        'returned_today': FoundItem.query.filter(
            FoundItem.status == ItemStatus.RETURNED,
            FoundItem.updated_at >= datetime.utcnow().replace(hour=0, minute=0, second=0)
        ).count(),
    }

    # Recent activity
    recent_found = FoundItem.query.order_by(FoundItem.logged_at.desc()).limit(5).all()
    recent_claims = Claim.query.filter_by(status='pending')\
        .order_by(Claim.claimed_at.desc()).limit(5).all()

    return render_template('admin/dashboard.html',
                          stats=stats,
                          recent_found=recent_found,
                          recent_claims=recent_claims,
                          recent_matches=recent_matches)

@admin_bp.route('/match/<match_id>')
@login_required
@admin_required
def view_match(match_id):
    """View details of a matching report (lost/found pair)"""
    match = ItemMatch.query.get_or_404(match_id)
    lost_item = LostItem.query.get_or_404(match.lost_item_id)
    found_item = FoundItem.query.get_or_404(match.found_item_id)
    return render_template('admin/view_match.html', match=match, lost_item=lost_item, found_item=found_item)

# Route to notify user for a matching report
@admin_bp.route('/notify-match/<lost_item_id>/<found_item_id>', methods=['POST'])
@login_required
@admin_required
def notify_match(lost_item_id, found_item_id):
    lost_item = LostItem.query.get_or_404(lost_item_id)
    found_item = FoundItem.query.get_or_404(found_item_id)
    user = lost_item.reporter
    NotificationService.send_match_found_email(user, found_item, 100)  # You can adjust score logic
    flash('User notified about the match!', 'success')
    return redirect(request.referrer or url_for('admin.dashboard'))

@admin_bp.route('/log-found', methods=['GET', 'POST'])
@login_required
@admin_required
def log_found():
    """
    Fast logging of found items - ≤10 seconds per item
    Streamlined one-click form
    """
    if request.method == 'POST':
        category = request.form.get('category')
        color = request.form.get('color')
        location = request.form.get('location_found')
        description = request.form.get('description')
        date_found = request.form.get('date_found')
        storage_location = request.form.get('storage_location')
        
        # Validate required fields
        if not all([category, location, date_found]):
            return jsonify({'success': False, 'error': 'Missing required fields'}), 400
        
        # Parse date
        try:
            date_found_dt = datetime.strptime(date_found, '%Y-%m-%d')
        except ValueError:
            return jsonify({'success': False, 'error': 'Invalid date format'}), 400
        
        # Handle file upload
        image_filename = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename:
                image_filename = FileUploadService.save_upload(file)
        
        # Create found item
        found_item = FoundItem(
            category=category,
            color=color,
            description=description,
            location_found=location,
            date_found=date_found_dt,
            image_filename=image_filename,
            storage_location=storage_location,
            status=ItemStatus.FOUND
        )
        
        db.session.add(found_item)
        db.session.flush()
        
        # Find and create automatic matches
        matches = MatchingEngine.find_matches(found_item, min_score=60)
        
        for match in matches:
            item_match = ItemMatch(
                lost_item_id=match['item'].id,
                found_item_id=found_item.id,
                confidence_score=match['score'],
                match_reason=match['description']
            )
            db.session.add(item_match)
            
            # Notify user of match
            user = match['item'].reporter
            NotificationService.send_match_found_email(user, found_item, match['score'])
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'item_id': found_item.id,
            'matches_found': len(matches),
            'message': f'Item logged successfully! Found {len(matches)} potential matches.'
        })
    
    categories = ItemCategory.CHOICES
    return render_template('admin/log_found.html', categories=categories)


@admin_bp.route('/items')
@login_required
@admin_required
def items_list():
    """List all found items with filters"""
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', '')
    category_filter = request.args.get('category', '')
    
    # By default, do not include returned items in the regular Found Items inventory.
    # If an explicit status=returned filter is provided, show only returned items.
    if status_filter == ItemStatus.RETURNED:
        query = FoundItem.query.filter_by(status=ItemStatus.RETURNED)
    else:
        query = FoundItem.query.filter(FoundItem.status != ItemStatus.RETURNED)

    if status_filter and status_filter != ItemStatus.RETURNED:
        query = query.filter_by(status=status_filter)

    if category_filter:
        query = query.filter_by(category=category_filter)

    items = query.order_by(FoundItem.date_found.desc())\
        .paginate(page=page, per_page=20)
    
    categories = ItemCategory.CHOICES
    statuses = ItemStatus.CHOICES
    
    if status_filter == ItemStatus.RETURNED:
        # Use a dedicated returned-items template
        return render_template('admin/returned_items.html', items=items)

    return render_template('admin/items_list.html',
                          items=items,
                          categories=categories,
                          statuses=statuses)


@admin_bp.route('/items/<item_id>/possible-matches')
@login_required
@admin_required
def possible_matches_for_found(item_id):
    """Show possible lost-item matches for a found item (manual review)"""
    item = FoundItem.query.get_or_404(item_id)
    # For manual review, show ALL lost reports so admin can visually compare
    candidates = LostItem.query.order_by(LostItem.reported_at.desc()).all()
    matches = []
    for cand in candidates:
        score = MatchingEngine.calculate_match_score(cand, item)['score']
        matches.append({'item': cand, 'score': score})
    return render_template('admin/possible_matches.html', base_item=item, matches=matches, base_type='found')


@admin_bp.route('/reports/<lost_item_id>/possible-matches')
@login_required
@admin_required
def possible_matches_for_lost(lost_item_id):
    """Show possible found-item matches for a lost item (manual review)"""
    item = LostItem.query.get_or_404(lost_item_id)
    # For manual review, show ALL found items so admin can visually compare
    candidates = FoundItem.query.order_by(FoundItem.date_found.desc()).all()
    matches = []
    for cand in candidates:
        score = MatchingEngine.calculate_match_score(item, cand)['score']
        matches.append({'item': cand, 'score': score})
    return render_template('admin/possible_matches.html', base_item=item, matches=matches, base_type='lost')


@admin_bp.route('/reports/<lost_item_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_lost_item(lost_item_id):
    """Edit lost item report details"""
    item = LostItem.query.get_or_404(lost_item_id)
    if request.method == 'POST':
        item.category = request.form.get('category', item.category)
        item.color = request.form.get('color', item.color)
        item.description = request.form.get('description', item.description)
        item.location = request.form.get('location', item.location)
        # parse date_lost if provided
        date_lost = request.form.get('date_lost')
        if date_lost:
            try:
                item.date_lost = datetime.strptime(date_lost, '%Y-%m-%d')
            except ValueError:
                pass
        db.session.commit()
        flash('Lost report updated', 'success')
        return redirect(url_for('admin.reports'))

    categories = ItemCategory.CHOICES
    return render_template('admin/edit_lost_item.html', item=item, categories=categories)


@admin_bp.route('/items/<item_id>')
@login_required
@admin_required
def view_found_item(item_id):
    """View details of a found item"""
    item = FoundItem.query.get_or_404(item_id)
    return render_template('admin/view_found_item.html', item=item)


@admin_bp.route('/claims/pending')
@login_required
@admin_required
def pending_claims():
    """
    View pending claims for verification
    Side-by-side comparison: User description vs actual item
    """
    page = request.args.get('page', 1, type=int)
    
    claims = Claim.query.filter_by(status='pending')\
        .order_by(Claim.claimed_at.desc())\
        .paginate(page=page, per_page=10)
    
    return render_template('admin/pending_claims.html', claims=claims)


@admin_bp.route('/claim/<claim_id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_claim(claim_id):
    """Approve a claim"""
    claim = Claim.query.get_or_404(claim_id)
    
    claim.status = 'approved'
    claim.verified_at = datetime.utcnow()
    
    if claim.found_item:
        claim.found_item.status = ItemStatus.READY_FOR_PICKUP
    
    # Set pickup instructions
    claim.pickup_instructions = f"""
    Your item is ready for pickup at the Lost & Found Office.
    
    📍 Location: Lost & Found Office, Administration Building
    ⏰ Hours: Monday-Friday, 9:00 AM - 5:00 PM
    
    Please bring your BatStateU ID for verification.
    Item ID: {claim.found_item.item_tag_number if claim.found_item else 'N/A'}
    """
    
    db.session.add(claim)
    db.session.commit()
    
    # Send approval email
    NotificationService.send_claim_approved_email(claim.claimer, claim)
    
    flash('Claim approved!', 'success')
    return redirect(request.referrer or url_for('admin.pending_claims'))


@admin_bp.route('/claim/<claim_id>/reject', methods=['POST'])
@login_required
@admin_required
def reject_claim(claim_id):
    """Reject a claim"""
    claim = Claim.query.get_or_404(claim_id)
    rejection_reason = request.form.get('reason', 'Description did not match')
    
    claim.status = 'rejected'
    claim.rejection_reason = rejection_reason
    claim.verified_at = datetime.utcnow()
    
    db.session.commit()
    
    flash('Claim rejected', 'info')
    return redirect(request.referrer or url_for('admin.pending_claims'))


@admin_bp.route('/reports/<lost_item_id>')
@login_required
@admin_required
def view_lost_item(lost_item_id):
    """View details of a lost item report"""
    item = LostItem.query.get_or_404(lost_item_id)
    return render_template('admin/view_lost_item.html', item=item)


@admin_bp.route('/items/<item_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_found_item(item_id):
    """Edit found item details"""
    item = FoundItem.query.get_or_404(item_id)
    
    if request.method == 'POST':
        item.category = request.form.get('category', item.category)
        item.color = request.form.get('color', item.color)
        item.description = request.form.get('description', item.description)
        item.location_found = request.form.get('location_found', item.location_found)
        item.storage_location = request.form.get('storage_location', item.storage_location)
        
        db.session.commit()
        flash('Item updated', 'success')
        return redirect(url_for('admin.items_list'))
    
    categories = ItemCategory.CHOICES
    return render_template('admin/edit_item.html', item=item, categories=categories)


@admin_bp.route('/item/<item_id>/mark-returned', methods=['POST'])
@login_required
@admin_required
def mark_returned(item_id):
    """Mark item as returned to user"""
    item = FoundItem.query.get_or_404(item_id)
    item.status = ItemStatus.RETURNED
    item.updated_at = datetime.utcnow()
    
    db.session.commit()
    flash('Item marked as returned', 'success')
    return redirect(request.referrer or url_for('admin.items_list'))


@admin_bp.route('/item/<item_id>/mark-donated', methods=['POST'])
@login_required
@admin_required
def mark_donated(item_id):
    """Mark item as donated"""
    item = FoundItem.query.get_or_404(item_id)
    item.status = ItemStatus.DONATED
    item.updated_at = datetime.utcnow()
    
    db.session.commit()
    flash('Item marked as donated', 'success')
    return redirect(request.referrer or url_for('admin.items_list'))


@admin_bp.route('/item/<item_id>/move-storage', methods=['POST'])
@login_required
@admin_required
def move_storage(item_id):
    """Move item to different storage location"""
    item = FoundItem.query.get_or_404(item_id)
    new_location = request.form.get('storage_location')
    
    item.storage_location = new_location
    db.session.commit()
    
    flash('Item moved to storage', 'success')
    return redirect(request.referrer or url_for('admin.items_list'))


@admin_bp.route('/bulk-action', methods=['POST'])
@login_required
@admin_required
def bulk_action():
    """Perform bulk actions on multiple items"""
    action = request.form.get('action')
    item_ids = request.form.getlist('item_ids')
    
    if not item_ids or not action:
        flash('No items selected', 'warning')
        return redirect(request.referrer or url_for('admin.items_list'))
    
    items = FoundItem.query.filter(FoundItem.id.in_(item_ids)).all()
    
    if action == 'mark_returned':
        for item in items:
            item.status = ItemStatus.RETURNED
            item.updated_at = datetime.utcnow()
    
    elif action == 'mark_donated':
        for item in items:
            item.status = ItemStatus.DONATED
            item.updated_at = datetime.utcnow()
    
    elif action == 'move_storage':
        storage_location = request.form.get('storage_location')
        for item in items:
            item.storage_location = storage_location
    
    db.session.commit()
    flash(f'{len(items)} items updated', 'success')
    return redirect(request.referrer or url_for('admin.items_list'))


@admin_bp.route('/item/<item_id>/print-tag')
@login_required
@admin_required
def print_tag(item_id):
    """
    Generate printable item tag
    Auto-generated with Item ID, Date, Building
    """
    item = FoundItem.query.get_or_404(item_id)
    return render_template('admin/print_tag.html', item=item)


@admin_bp.route('/reports')
@login_required
@admin_required
def reports():
    """Admin reports and analytics, including lost item reports"""
    today = datetime.utcnow().replace(hour=0, minute=0, second=0)
    week_ago = today - timedelta(days=7)

    stats = {
        'items_found_today': FoundItem.query.filter(FoundItem.date_found >= today).count(),
        'items_found_week': FoundItem.query.filter(FoundItem.date_found >= week_ago).count(),
        'claims_approved_today': Claim.query.filter(
            Claim.status == 'approved',
            Claim.verified_at >= today
        ).count(),
        'avg_match_score': db.session.query(db.func.avg(ItemMatch.confidence_score)).scalar() or 0,
        'total_reports': LostItem.query.count(),
        'pending': LostItem.query.filter_by(status=ItemStatus.REPORTED).count(),
        'resolved': LostItem.query.filter_by(status=ItemStatus.RETURNED).count(),
        'matched': LostItem.query.filter_by(status=ItemStatus.MATCHED).count(),
    }

    # Fetch all lost item reports for the table
    reports = LostItem.query.order_by(LostItem.reported_at.desc()).all()

    return render_template('admin/reports.html', stats=stats, reports=reports)


@admin_bp.route('/manage-items')
@login_required
@admin_required
def manage_items():
    """Aggregated Manage Items page showing summaries and quick views"""
    # Counts
    total_lost = LostItem.query.count()
    total_found = FoundItem.query.count()
    total_matches = ItemMatch.query.count()
    total_pending = Claim.query.filter_by(status='pending').count()
    total_returned = FoundItem.query.filter_by(status=ItemStatus.RETURNED).count()

    return render_template('admin/manage_items.html',
                          total_lost=total_lost,
                          total_found=total_found,
                          total_matches=total_matches,
                          total_pending=total_pending,
                          total_returned=total_returned)


@admin_bp.route('/match')
@login_required
@admin_required
def match_reports():
    matches = ItemMatch.query.order_by(ItemMatch.created_at.desc()).all()
    return render_template('admin/match_reports.html', matches=matches)


@admin_bp.route('/users')
@login_required
@admin_required
def users_list():
    page = request.args.get('page', 1, type=int)
    users = User.query.order_by(User.created_at.desc()).paginate(page=page, per_page=20)
    return render_template('admin/users_list.html', users=users)


@admin_bp.route('/users/<user_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    user = User.query.get_or_404(user_id)
    if request.method == 'POST':
        user.first_name = request.form.get('first_name', user.first_name)
        user.last_name = request.form.get('last_name', user.last_name)
        user.email = request.form.get('email', user.email)
        user.role = request.form.get('role', user.role)
        user.is_verified = True if request.form.get('is_verified') == 'on' else False
        db.session.commit()
        flash('User updated', 'success')
        return redirect(url_for('admin.users_list'))
    return render_template('admin/user_edit.html', user=user)


@admin_bp.route('/users/<user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    flash('User deleted', 'info')
    return redirect(url_for('admin.users_list'))


@admin_bp.route('/notifications')
@login_required
@admin_required
def notifications_list():
    page = request.args.get('page', 1, type=int)
    notes = Notification.query.order_by(Notification.sent_at.desc()).paginate(page=page, per_page=20)
    return render_template('admin/notifications.html', notes=notes)


@admin_bp.route('/notifications/<note_id>')
@login_required
@admin_required
def view_notification(note_id):
    note = Notification.query.get_or_404(note_id)
    if not note.read_at:
        note.read_at = datetime.utcnow()
        db.session.commit()
    return render_template('admin/notification_view.html', note=note)


@admin_bp.route('/contact/<user_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def contact_user(user_id):
    """Admin reply form — send email from admin Gmail to a user"""
    user = User.query.get_or_404(user_id)

    if request.method == 'POST':
        subject = request.form.get('subject', '').strip() or f'Reply from Lost & Found'
        message_body = request.form.get('message', '').strip()

        if not message_body:
            flash('Please enter a message before sending.', 'danger')
            return render_template('admin/contact_user.html', user=user, subject=subject, message=message_body)

        try:
            from flask_mail import Message
            # Use configured mail username as sender (Gmail account)
            admin_sender = current_app.config.get('MAIL_USERNAME', 'i.am.matthewcudala@gmail.com')

            # Try to find original contact message for context
            orig_note = Notification.query.filter_by(notification_type='contact_message').filter(Notification.message.ilike(f"%{user.email}%")).order_by(Notification.sent_at.desc()).first()
            orig_html = ''
            if orig_note:
                # simple quote
                quoted = orig_note.message.replace('\n', '<br/>')
                orig_html = f"<hr/><p><strong>Original message:</strong></p><div style='background:#F3F4F6;padding:10px;border-radius:6px'>{quoted}</div>"

            safe_message = message_body.replace('\n', '<br/>')
            body = f"<p><strong>TO:</strong> {user.get_full_name()} &lt;{user.email}&gt;</p>"
            body += f"<p><strong>From (Admin):</strong> {current_user.get_full_name()} &lt;{admin_sender}&gt;</p>"
            body += f"<h3 style='background:#0088CB;color:#fff;padding:10px;border-radius:6px'>{subject}</h3>"
            body += f"<div style='margin-top:10px'>{safe_message}</div>"
            body += orig_html

            html_body = render_email_html(title=subject, body_html=body, preheader=f'Message from {current_user.get_full_name()}')

            msg = Message(subject=subject, recipients=[user.email], html=html_body, sender=admin_sender)
            NotificationService.mail.send(msg)

            # Log notification for the user
            note = Notification(
                user_id=user.id,
                notification_type='admin_reply',
                subject=subject,
                message=message_body,
                delivery_status='sent'
            )
            db.session.add(note)
            db.session.commit()

            flash('Reply sent to user successfully.', 'success')
            return redirect(request.referrer or url_for('admin.reports'))
        except Exception as e:
            current_app.logger.error(f'Failed to send admin reply: {str(e)}')
            flash('Failed to send reply. Check mail configuration.', 'danger')

    return render_template('admin/contact_user.html', user=user)
