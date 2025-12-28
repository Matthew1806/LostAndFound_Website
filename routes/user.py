"""
User routes - Student/Staff dashboard, report lost items, view claims
User-facing features for reporting and claiming items
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, session
from flask_login import login_required, current_user
from models import db, LostItem, FoundItem, Claim, ItemCategory, ItemStatus
from utils import MatchingEngine, FileUploadService, NotificationService
from datetime import datetime

user_bp = Blueprint('user', __name__, url_prefix='/user')


@user_bp.route('/dashboard')
@login_required
def dashboard():
    """
    User dashboard - Shows reported lost items, found items, and claims
    Central hub for student's lost & found activity
    """
    page = request.args.get('page', 1, type=int)
    
    # Get user's reported lost items
    lost_items = LostItem.query.filter_by(user_id=current_user.id)\
        .order_by(LostItem.reported_at.desc())\
        .paginate(page=page, per_page=10)
    
    # Get user's reported found items
    found_items = FoundItem.query.filter_by(user_id=current_user.id)\
        .order_by(FoundItem.logged_at.desc())\
        .all()
    
    # Get user's claims
    claims = Claim.query.filter_by(user_id=current_user.id)\
        .order_by(Claim.claimed_at.desc())\
        .all()
    
    # Summary stats
    stats = {
        'total_reported': LostItem.query.filter_by(user_id=current_user.id).count(),
        'total_found': FoundItem.query.filter_by(user_id=current_user.id).count(),
        'total_claims': Claim.query.filter_by(user_id=current_user.id).count(),
        'pending_claims': Claim.query.filter_by(user_id=current_user.id, status='pending').count(),
        'approved_claims': Claim.query.filter_by(user_id=current_user.id, status='approved').count(),
    }
    
    return render_template('user/dashboard.html', 
                         lost_items=lost_items,
                         found_items=found_items,
                         claims=claims,
                         stats=stats)


@user_bp.route('/report-lost', methods=['GET', 'POST'])
@login_required
def report_lost():
    """
    Report lost item - Wizard form with progress indicator
    30-second form for quick reporting
    """
    step = request.args.get('step', 1, type=int)
    
    if request.method == 'POST':
        current_step = int(request.form.get('step', 1))
        
        # Store form data in session
        if 'form_data' not in session:
            session['form_data'] = {}
        
        form_data = session['form_data']
        
        # Step-specific validation
        if current_step == 1:
            category = request.form.get('category', '').strip()
            form_data['category'] = category
            
            if not category:
                flash('Please select a category', 'danger')
                session.modified = True
                return redirect(url_for('user.report_lost', step=1))
        
        elif current_step == 2:
            date_lost = request.form.get('date_lost', '').strip()
            location = request.form.get('location', '').strip()
            color = request.form.get('color', '').strip()
            
            form_data['date_lost'] = date_lost
            form_data['location'] = location
            form_data['color'] = color
            
            if not date_lost or not location:
                flash('Please fill in Date Lost and Location fields', 'danger')
                session.modified = True
                return redirect(url_for('user.report_lost', step=2))
        
        elif current_step == 3:
            description = request.form.get('description', '').strip()
            form_data['description'] = description
            # No validation needed for step 3
        
        elif current_step == 4:
            # Final submission - validate all required fields
            category = form_data.get('category', '').strip()
            date_lost = form_data.get('date_lost', '').strip()
            location = form_data.get('location', '').strip()
            
            if not category or not date_lost or not location:
                flash('Missing required information. Please go back and fill in all required fields.', 'danger')
                session.modified = True
                return redirect(url_for('user.report_lost', step=2))
            
            # Parse date
            try:
                date_lost_dt = datetime.strptime(date_lost, '%Y-%m-%d')
            except ValueError:
                flash('Invalid date format', 'danger')
                return redirect(url_for('user.report_lost', step=2))
            
            # Handle file upload
            image_filename = None
            if 'image' in request.files:
                file = request.files['image']
                if file and file.filename:
                    image_filename = FileUploadService.save_upload(file)
            
            # Create lost item
            lost_item = LostItem(
                user_id=current_user.id,
                category=form_data['category'],
                color=form_data.get('color', ''),
                description=form_data.get('description', ''),
                location=form_data['location'],
                date_lost=date_lost_dt,
                image_filename=image_filename,
                status=ItemStatus.REPORTED
            )
            
            db.session.add(lost_item)
            db.session.flush()  # Get the ID before commit
            
            # Check for automatic matches
            matches = MatchingEngine.find_matches(lost_item, min_score=70)
            
            # Create automatic matches and send notifications
            for match in matches:
                item_match = ItemMatch(
                    lost_item_id=lost_item.id,
                    found_item_id=match['item'].id,
                    confidence_score=match['score'],
                    match_reason=match['description']
                )
                db.session.add(item_match)
                
                # Send notification to user
                NotificationService.send_match_found_email(
                    current_user,
                    match['item'],
                    match['score']
                )
            
            db.session.commit()
            
            # Clear form data from session
            session.pop('form_data', None)
            session.modified = True
            
            flash('Item reported successfully! We\'ll notify you if we find a match.', 'success')
            return redirect(url_for('user.dashboard'))
        
        session.modified = True
        
        # Move to next step
        next_step = request.form.get('next_step')
        if next_step:
            next_step = int(next_step)
        else:
            next_step = current_step + 1
        
        return redirect(url_for('user.report_lost', step=next_step))
    
    categories = ItemCategory.CHOICES
    form_data = session.get('form_data', {})
    
    return render_template('user/report_lost.html', 
                          step=step,
                          categories=categories,
                          category_name=next((cat[1] for cat in categories if cat[0] == form_data.get('category')), ''),
                          color=form_data.get('color', ''),
                          date_lost=form_data.get('date_lost', ''),
                          location=form_data.get('location', ''))


@user_bp.route('/report-found', methods=['GET', 'POST'])
@login_required
def report_found():
    """
    Report found item - Help return items to owners
    Users can report items they found
    """
    step = request.args.get('step', 1, type=int)
    
    if request.method == 'POST':
        current_step = int(request.form.get('step', 1))
        
        # Store form data in session
        if 'form_data' not in session:
            session['form_data'] = {}
        
        form_data = session['form_data']
        
        # Save current step data BEFORE validation
        if current_step == 1:
            category = request.form.get('category', '').strip()
            form_data['category'] = category
            
            if not category:
                flash('Please select a category', 'danger')
                session.modified = True
                return redirect(url_for('user.report_found', step=1))
        
        elif current_step == 2:
            date_found = request.form.get('date_found', '').strip()
            location = request.form.get('location', '').strip()
            color = request.form.get('color', '').strip()
            
            form_data['date_found'] = date_found
            form_data['location'] = location
            form_data['color'] = color
            
            if not date_found or not location:
                flash('Please fill in Date Found and Location fields', 'danger')
                session.modified = True
                return redirect(url_for('user.report_found', step=2))
        
        elif current_step == 3:
            description = request.form.get('description', '').strip()
            form_data['description'] = description
            # No validation needed for step 3
        
        elif current_step == 4:
            # Final submission - validate all required fields
            category = form_data.get('category', '').strip()
            date_found = form_data.get('date_found', '').strip()
            location = form_data.get('location', '').strip()
            
            if not category or not date_found or not location:
                flash('Missing required information. Please go back and fill in all required fields.', 'danger')
                session.modified = True
                return redirect(url_for('user.report_found', step=2))
            
            # Parse date
            try:
                date_found_dt = datetime.strptime(form_data['date_found'], '%Y-%m-%d')
            except ValueError:
                flash('Invalid date format', 'danger')
                return redirect(url_for('user.report_found', step=2))
            
            # Handle file upload
            image_filename = None
            if 'image' in request.files:
                file = request.files['image']
                if file and file.filename:
                    image_filename = FileUploadService.save_upload(file)
            
            # Create found item reported by user
            found_item = FoundItem(
                user_id=current_user.id,
                category=form_data['category'],
                color=form_data.get('color', ''),
                description=form_data.get('description', ''),
                location_found=form_data['location'],
                date_found=date_found_dt,
                image_filename=image_filename,
                status=ItemStatus.FOUND
            )
            
            db.session.add(found_item)
            db.session.flush()
            
            # Check for automatic matches with lost items
            matches = MatchingEngine.find_matches_found_item(found_item, min_score=70)
            
            # Create automatic matches
            for match in matches:
                item_match = ItemMatch(
                    lost_item_id=match['item'].id,
                    found_item_id=found_item.id,
                    confidence_score=match['score'],
                    match_reason=match['description']
                )
                db.session.add(item_match)
                
                # Send notification to user who reported lost item
                NotificationService.send_match_found_email(
                    match['item'].reporter,
                    found_item,
                    match['score']
                )
            
            db.session.commit()
            
            # Clear form data from session
            session.pop('form_data', None)
            session.modified = True
            
            flash('Thank you! Your found item report has been submitted. The Lost & Found office will review it and contact owners if a match is found.', 'success')
            return redirect(url_for('user.dashboard'))
        
        session.modified = True
        
        # Move to next or previous step  
        next_step = request.form.get('next_step')
        if next_step:
            next_step = int(next_step)
        else:
            next_step = current_step + 1  # Default: move to next step
        
        return redirect(url_for('user.report_found', step=next_step))
    
    categories = ItemCategory.CHOICES
    
    # Get stored form data from session
    form_data = session.get('form_data', {})
    
    return render_template('user/report_found.html', 
                          step=step,
                          categories=categories,
                          category_name=next((cat[1] for cat in categories if cat[0] == form_data.get('category')), ''),
                          color=form_data.get('color', ''),
                          date_found=form_data.get('date_found', ''),
                          location=form_data.get('location', ''))


@user_bp.route('/claim/<found_item_id>', methods=['GET', 'POST'])
@login_required
def claim_item(found_item_id):
    """
    Claim a found item
    User describes their lost item to verify ownership
    """
    found_item = FoundItem.query.get_or_404(found_item_id)
    
    if request.method == 'POST':
        # Create claim
        description = request.form.get('description')
        lost_item_id = request.form.get('lost_item_id')
        
        if not description:
            flash('Please describe your item', 'danger')
            return redirect(url_for('user.claim_item', found_item_id=found_item_id))
        
        # Check if already claimed
        existing_claim = Claim.query.filter_by(
            user_id=current_user.id,
            found_item_id=found_item_id
        ).first()
        
        if existing_claim:
            flash('You have already claimed this item', 'info')
            return redirect(url_for('user.dashboard'))
        
        # Create claim
        claim = Claim(
            user_id=current_user.id,
            found_item_id=found_item_id,
            lost_item_id=lost_item_id if lost_item_id else None,
            description=description,
            status='pending'
        )
        
        db.session.add(claim)
        db.session.commit()
        
        flash('Claim submitted! Admin will review it shortly.', 'success')
        return redirect(url_for('user.dashboard'))
    
    # Get user's lost items for matching
    user_lost_items = LostItem.query.filter_by(user_id=current_user.id).all()
    
    return render_template('user/claim_item.html',
                          found_item=found_item,
                          lost_items=user_lost_items)


@user_bp.route('/claim/<claim_id>/view')
@login_required
def view_claim(claim_id):
    """View claim details and pickup information"""
    claim = Claim.query.get_or_404(claim_id)
    
    # Verify ownership
    if claim.user_id != current_user.id:
        flash('Unauthorized access', 'danger')
        return redirect(url_for('user.dashboard'))
    
    return render_template('user/view_claim.html', claim=claim)


@user_bp.route('/notify/<found_item_id>', methods=['POST'])
@login_required
def notify_me(found_item_id):
    """
    Subscribe to notifications for a specific item
    Send email when item status changes
    """
    found_item = FoundItem.query.get_or_404(found_item_id)
    
    # TODO: Implement notification subscription
    # For now, just redirect
    flash('Notification subscribed!', 'success')
    return redirect(request.referrer or url_for('main.index'))


@user_bp.route('/profile')
@login_required
def profile():
    """User profile page"""
    return render_template('user/profile.html', user=current_user)


@user_bp.route('/profile/update', methods=['POST'])
@login_required
def update_profile():
    """Update user profile"""
    current_user.first_name = request.form.get('first_name', current_user.first_name)
    current_user.last_name = request.form.get('last_name', current_user.last_name)
    current_user.phone = request.form.get('phone', current_user.phone)
    
    db.session.commit()
    flash('Profile updated successfully', 'success')
    return redirect(url_for('user.profile'))


@user_bp.route('/view-item/<item_id>')
@login_required
def view_lost_item(item_id):
    """
    View details for a reported lost item (user dashboard)
    """
    item = LostItem.query.filter_by(id=item_id, user_id=current_user.id).first()
    if not item:
        return render_template('errors/404.html'), 404
    return render_template('user/view_lost_item.html', item=item)


@user_bp.route('/reports')
@login_required
def all_reports():
    """
    Paginated list of all lost items reported by the user
    """
    page = request.args.get('page', 1, type=int)
    lost_items = LostItem.query.filter_by(user_id=current_user.id)\
        .order_by(LostItem.reported_at.desc())\
        .paginate(page=page, per_page=10)
    
    found_items = FoundItem.query.filter_by(user_id=current_user.id)\
        .order_by(FoundItem.logged_at.desc())\
        .all()
    return render_template('user/all_reports.html', lost_items=lost_items, found_items=found_items)

# Import ItemMatch here to avoid circular imports
from models import ItemMatch
