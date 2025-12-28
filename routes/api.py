"""
API routes - JSON endpoints for frontend interactions
AJAX calls for live search, matching, notifications
"""

from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from models import db, FoundItem, LostItem, ItemMatch, ItemStatus
from utils import MatchingEngine
from datetime import datetime

api_bp = Blueprint('api', __name__, url_prefix='/api')


@api_bp.route('/search/items', methods=['GET'])
def search_items():
    """
    API endpoint for live item search
    Returns JSON with search results
    """
    query = request.args.get('q', '').strip()
    category = request.args.get('category', '')
    location = request.args.get('location', '')
    limit = request.args.get('limit', 20, type=int)
    
    items_query = FoundItem.query.filter(
        FoundItem.status.in_([ItemStatus.FOUND, ItemStatus.MATCHED]),
        FoundItem.expires_at > datetime.utcnow()
    )
    
    if query:
        items_query = items_query.filter(
            db.or_(
                FoundItem.category.ilike(f'%{query}%'),
                FoundItem.color.ilike(f'%{query}%'),
                FoundItem.description.ilike(f'%{query}%')
            )
        )
    
    if category:
        items_query = items_query.filter(FoundItem.category == category)
    
    if location:
        items_query = items_query.filter(FoundItem.location_found.ilike(f'%{location}%'))
    
    items = items_query.limit(limit).all()
    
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
                'date_found': item.date_found.strftime('%Y-%m-%d'),
                'image': f"/static/uploads/{item.image_filename}" if item.image_filename else None,
                'url': f'/item/{item.id}'
            }
            for item in items
        ]
    })


@api_bp.route('/matches/<item_id>', methods=['GET'])
def get_matches(item_id):
    """
    Get potential matches for an item
    Used in admin verification interface
    """
    min_score = request.args.get('min_score', 50, type=int)
    
    # Get the item
    item = FoundItem.query.get(item_id)
    if not item:
        item = LostItem.query.get(item_id)
    
    if not item:
        return jsonify({'success': False, 'error': 'Item not found'}), 404
    
    # Find matches
    matches = MatchingEngine.find_matches(item, min_score=min_score)
    
    return jsonify({
        'success': True,
        'item_id': item_id,
        'matches': [
            {
                'id': match['item'].id,
                'category': match['item'].category,
                'color': match['item'].color or 'Not specified',
                'location': getattr(match['item'], 'location', None) or getattr(match['item'], 'location_found', None),
                'description': match['item'].description or '',
                'score': match['score'],
                'reasons': match['reasons'],
                'date': (match['item'].date_lost if isinstance(match['item'], LostItem) else match['item'].date_found).strftime('%Y-%m-%d'),
                'type': 'lost' if isinstance(match['item'], LostItem) else 'found'
            }
            for match in matches
        ]
    })


@api_bp.route('/match/<match_id>/verify', methods=['POST'])
@login_required
def verify_match(match_id):
    """Admin verification of a match"""
    if not current_user.is_admin():
        return jsonify({'success': False, 'error': 'Admin required'}), 403
    
    item_match = ItemMatch.query.get_or_404(match_id)
    
    item_match.admin_verified = True
    item_match.verified_by = current_user.id
    item_match.verified_at = datetime.utcnow()
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Match verified'
    })


@api_bp.route('/categories', methods=['GET'])
def get_categories():
    """Get list of item categories"""
    from models import ItemCategory
    
    return jsonify({
        'success': True,
        'categories': [
            {'id': cat[0], 'name': cat[1]}
            for cat in ItemCategory.CHOICES
        ]
    })


@api_bp.route('/locations', methods=['GET'])
def get_locations():
    """
    Get list of common campus locations
    For location autocomplete
    """
    locations = [
        'Administration Building',
        'Science Building',
        'Gymnasium',
        'Library',
        'Cafeteria',
        'Auditorium',
        'Student Center',
        'Parking Area',
        'Sports Complex',
        'Main Gate',
    ]
    
    return jsonify({
        'success': True,
        'locations': locations
    })


@api_bp.route('/stats/dashboard', methods=['GET'])
@login_required
def dashboard_stats():
    """Get dashboard statistics for current user"""
    user_lost_count = LostItem.query.filter_by(user_id=current_user.id).count()
    user_claims_count = db.session.query(db.func.count(db.distinct(
        FoundItem.id
    ))).join(
        db.select(Claim).filter(Claim.user_id == current_user.id),
        FoundItem.id == db.select(Claim.found_item_id)
    ).scalar() or 0
    
    return jsonify({
        'success': True,
        'reported_items': user_lost_count,
        'active_claims': user_claims_count,
    })


@api_bp.route('/stats/admin', methods=['GET'])
@login_required
def admin_stats():
    """Get admin dashboard statistics"""
    if not current_user.is_admin():
        return jsonify({'success': False, 'error': 'Admin required'}), 403
    
    today = datetime.utcnow().replace(hour=0, minute=0, second=0)
    
    return jsonify({
        'success': True,
        'found_today': FoundItem.query.filter(FoundItem.date_found >= today).count(),
        'pending_claims': db.session.query(db.func.count(Claim.id)).filter(Claim.status == 'pending').scalar(),
        'returned_today': FoundItem.query.filter(
            FoundItem.status == ItemStatus.RETURNED,
            FoundItem.updated_at >= today
        ).count(),
    })
