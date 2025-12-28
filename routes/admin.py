"""
Admin routes - Lost & Found office staff dashboard
Fast logging, bulk actions, verification, reporting
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from functools import wraps
from models import db, FoundItem, LostItem, Claim, ItemMatch, Notification, ItemStatus, ItemCategory
from utils import MatchingEngine, FileUploadService, NotificationService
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
    
    query = FoundItem.query
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    if category_filter:
        query = query.filter_by(category=category_filter)
    
    items = query.order_by(FoundItem.date_found.desc())\
        .paginate(page=page, per_page=20)
    
    categories = ItemCategory.CHOICES
    statuses = ItemStatus.CHOICES
    
    return render_template('admin/items_list.html',
                          items=items,
                          categories=categories,
                          statuses=statuses)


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
