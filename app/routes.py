# =============================================================================
# app/routes.py
# Main Application Routes
# -----------------------------------------------------------------------------
# Changes in this version:
#   - History now has pagination (10 items per page)
#   - Timestamps stored and displayed in East Africa Time (UTC+3)
#   - Similar recent scans now filters by same predicted class
#   - Delete scan record endpoint added
#   - Impact points removed from all responses
# =============================================================================

import os
from math import asin, cos, radians, sin, sqrt
from datetime import datetime, timezone, timedelta
from flask import (
    Blueprint, request, render_template, redirect, flash,
    jsonify, current_app, url_for
)
from .auth import login_required, get_current_user
from .utils import allowed_file, save_user_image, cleanup_file
from .model import predict
from .recommendations import get_recommendation, get_history_tag
from . import db
from .models import (Classification, DisposalGuidance, RecyclingCentre,
                     WasteListing, ListingInterest)

main = Blueprint('main', __name__)

# East Africa Time — UTC+3, no daylight saving
EAT = timezone(timedelta(hours=3))

# Number of history items shown per page
ITEMS_PER_PAGE = 10
WASTE_CATEGORIES = ('plastic', 'glass', 'metal', 'paper', 'organic', 'ewaste', 'other')


def distance_in_km(latitude_a, longitude_a, latitude_b, longitude_b):
    """Great-circle distance using the Haversine formula; no maps API needed."""
    earth_radius_km = 6371
    latitude_delta = radians(latitude_b - latitude_a)
    longitude_delta = radians(longitude_b - longitude_a)
    value = (sin(latitude_delta / 2) ** 2 + cos(radians(latitude_a))
             * cos(radians(latitude_b)) * sin(longitude_delta / 2) ** 2)
    return earth_radius_km * 2 * asin(sqrt(value))


def now_eat():
    """Returns the current datetime in East Africa Time."""
    return datetime.now(EAT)


def format_eat(dt):
    """
    Formats a UTC datetime object as a human-readable EAT string.
    Input dt is assumed to be naive UTC (as stored by SQLite).
    Output example: Mar 30, 2026 · 05:17 PM
    """
    if dt is None:
        return '—'
    # Attach UTC timezone then convert to EAT
    utc_dt = dt.replace(tzinfo=timezone.utc)
    eat_dt  = utc_dt.astimezone(EAT)
    return eat_dt.strftime("%b %d, %Y · %I:%M %p")


# ── Helpers ────────────────────────────────────────────────────────────────────

def get_impact_stats(user_id: int) -> dict:
    """
    Computes sustainability impact stats from the database for the dashboard.
    """
    scans = Classification.query.filter_by(user_id=user_id) \
                             .order_by(Classification.timestamp.desc()).all()

    if not scans:
        return {
            'total':       0,
            'most_common': '—',
            'last_found':  '—',
        }

    class_counts = {}
    for scan in scans:
        class_counts[scan.predicted_category] = \
            class_counts.get(scan.predicted_category, 0) + 1

    most_common = max(class_counts, key=class_counts.get)

    return {
        'total':       len(scans),
        'most_common': most_common.capitalize(),
        'last_found':  scans[0].predicted_category.capitalize(),
    }


def classification_to_dict(classification):
    """
    Converts a ScanHistory row to a dict with EAT-formatted timestamp
    and image URL. Used everywhere history data is passed to templates or JSON.
    """
    image_url = None
    if classification.image_path:
        try:
            image_url = url_for('static', filename=classification.image_path)
        except Exception:
            image_url = None

    return {
        'id':              classification.classification_id,
        'predicted_class': classification.predicted_category,
        'confidence':      classification.confidence_score,
        'recyclable':      classification.guidance.waste_category != 'organic' and classification.guidance.waste_category != 'ewaste',
        'category_label':  get_recommendation(classification.predicted_category)['category_label'],
        'timestamp':       format_eat(classification.timestamp),
        'image_url':       image_url,
        'history_tag': {
            'label':      get_history_tag(classification.predicted_category)['label'],
            'recyclable': get_history_tag(classification.predicted_category)['recyclable'],
        }
    }


# ── Route: Dashboard ──────────────────────────────────────────────────────────

@main.route('/')
@login_required
def dashboard():
    user   = get_current_user()
    stats  = get_impact_stats(user.user_id)
    recent = Classification.query.filter_by(user_id=user.user_id) \
                              .order_by(Classification.timestamp.desc()) \
                              .limit(3).all()

    return render_template('dashboard.html',
                           user=user,
                           stats=stats,
                           recent=[classification_to_dict(s) for s in recent],
                           active_page='dashboard')


# ── Route: Scan Page ──────────────────────────────────────────────────────────

@main.route('/scan')
@login_required
def scan():
    user   = get_current_user()
    recent = Classification.query.filter_by(user_id=user.user_id) \
                              .order_by(Classification.timestamp.desc()) \
                              .limit(3).all()

    return render_template('scan.html',
                           user=user,
                           recent_scans=[classification_to_dict(s) for s in recent],
                           active_page='scan')


@main.route('/recycling-centers')
@login_required
def recycling_centers():
    """Show centres and let the browser supply a user's precise location."""
    user = get_current_user()
    category = request.args.get('category', '').strip().lower()
    return render_template('recycling_centers.html', user=user, category=category,
                           active_page='centers')


@main.route('/api/recycling-centers')
@login_required
def recycling_centers_api():
    """Returns centres sorted by straight-line distance when location is supplied."""
    category = request.args.get('category', '').strip().lower()
    latitude = request.args.get('latitude', type=float)
    longitude = request.args.get('longitude', type=float)

    if latitude is not None and not -90 <= latitude <= 90:
        return jsonify({'error': 'Invalid latitude.'}), 400
    if longitude is not None and not -180 <= longitude <= 180:
        return jsonify({'error': 'Invalid longitude.'}), 400

    centers = RecyclingCentre.query.order_by(RecyclingCentre.name.asc()).all()
    results = []
    for center in centers:
        if not center.accepts(category):
            continue
        distance = None
        if latitude is not None and longitude is not None:
            distance = distance_in_km(latitude, longitude, center.latitude, center.longitude)
        results.append(center.to_dict(distance))

    if latitude is not None and longitude is not None:
        results.sort(key=lambda center: center['distance_km'])

    return jsonify({'category': category, 'location_used': latitude is not None and longitude is not None,
                    'centers': results})


@main.route('/marketplace')
@login_required
def marketplace():
    """Browse waste currently available from community members."""
    user = get_current_user()
    category = request.args.get('category', '').strip().lower()
    search = request.args.get('q', '').strip()
    query = WasteListing.query.filter_by(status='available')
    if category in WASTE_CATEGORIES:
        query = query.filter_by(waste_category=category)
    if search:
        term = f'%{search}%'
        query = query.filter(
            db.or_(WasteListing.title.ilike(term), WasteListing.description.ilike(term),
                   WasteListing.location.ilike(term))
        )
    listings = query.order_by(WasteListing.created_at.desc()).all()
    return render_template('marketplace.html', user=user, listings=listings,
                           categories=WASTE_CATEGORIES, selected_category=category,
                           search_query=search, active_page='marketplace')


@main.route('/marketplace/new', methods=['GET', 'POST'])
@login_required
def create_listing():
    user = get_current_user()
    prefilled_category = request.args.get('category', '').strip().lower()
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        category = request.form.get('waste_category', '').strip().lower()
        quantity = request.form.get('quantity', '').strip()
        description = request.form.get('description', '').strip()
        location = request.form.get('location', '').strip()
        price_text = request.form.get('price', '').strip()
        if not all((title, category, quantity, description, location)) or category not in WASTE_CATEGORIES:
            flash('Please complete all required listing details.', 'error')
            return render_template('listing_form.html', categories=WASTE_CATEGORIES,
                                   prefilled_category=category,
                                   active_page='marketplace')
        try:
            price = float(price_text) if price_text else None
            if price is not None and price < 0:
                raise ValueError
        except ValueError:
            flash('Price must be a positive number or left blank for offers.', 'error')
            return render_template('listing_form.html', categories=WASTE_CATEGORIES,
                                   prefilled_category=category,
                                   active_page='marketplace')

        image_path = None
        image = request.files.get('image')
        if image and image.filename:
            if not allowed_file(image.filename, current_app.config['ALLOWED_EXTENSIONS']):
                flash('Listing image must be JPG, PNG, or WEBP.', 'error')
                return render_template('listing_form.html', categories=WASTE_CATEGORIES,
                                       prefilled_category=category,
                                       active_page='marketplace')
            image_path = save_user_image(image, user.user_id, current_app.config['UPLOAD_FOLDER'])

        db.session.add(WasteListing(
            seller_id=user.user_id, title=title, waste_category=category, quantity=quantity,
            price=price, description=description, location=location, image_path=image_path
        ))
        db.session.commit()
        flash('Your waste listing is now live.', 'success')
        return redirect(url_for('main.marketplace'))
    return render_template('listing_form.html', categories=WASTE_CATEGORIES,
                           prefilled_category=prefilled_category,
                           active_page='marketplace')


@main.route('/marketplace/<int:listing_id>', methods=['GET', 'POST'])
@login_required
def listing_detail(listing_id):
    user = get_current_user()
    listing = db.session.get(WasteListing, listing_id)
    if listing is None:
        return render_template('404.html'), 404
    if request.method == 'POST':
        if listing.status != 'available' or listing.seller_id == user.user_id:
            flash('You cannot send an interest request for this listing.', 'error')
        else:
            message = request.form.get('message', '').strip()
            offer_text = request.form.get('offer_amount', '').strip()
            if not message:
                flash('Please include a short message for the seller.', 'error')
            else:
                try:
                    offer = float(offer_text) if offer_text else None
                    if offer is not None and offer < 0:
                        raise ValueError
                except ValueError:
                    flash('Offer amount must be a positive number.', 'error')
                    return render_template('listing_detail.html', listing=listing, user=user,
                                           active_page='marketplace')
                db.session.add(ListingInterest(listing_id=listing.listing_id, buyer_id=user.user_id,
                                                message=message, offer_amount=offer))
                db.session.commit()
                flash('Your interest was sent to the seller.', 'success')
                return redirect(url_for('main.listing_detail', listing_id=listing.listing_id))
    return render_template('listing_detail.html', listing=listing, user=user,
                           active_page='marketplace')


@main.route('/marketplace/mine')
@login_required
def my_listings():
    user = get_current_user()
    listings = WasteListing.query.filter_by(seller_id=user.user_id) \
        .order_by(WasteListing.created_at.desc()).all()
    return render_template('my_listings.html', listings=listings, user=user,
                           active_page='marketplace')


@main.route('/marketplace/<int:listing_id>/status', methods=['POST'])
@login_required
def update_listing_status(listing_id):
    user = get_current_user()
    listing = db.session.get(WasteListing, listing_id)
    status = request.form.get('status', '')
    if listing is None or listing.seller_id != user.user_id or status not in ('available', 'sold', 'withdrawn'):
        return render_template('404.html'), 404
    listing.status = status
    db.session.commit()
    flash(f'Listing marked as {status}.', 'success')
    return redirect(url_for('main.my_listings'))


@main.route('/marketplace/interests/<int:interest_id>/accept', methods=['POST'])
@login_required
def accept_interest(interest_id):
    user = get_current_user()
    interest = db.session.get(ListingInterest, interest_id)
    if interest is None:
        return render_template('404.html'), 404
    if interest.listing.seller_id != user.user_id:
        flash('You are not authorised to accept this request.', 'error')
        return redirect(url_for('main.marketplace'))
    interest.status = 'accepted'
    interest.listing.status = 'sold'
    db.session.commit()
    flash('Offer accepted. Listing marked as sold.', 'success')
    return redirect(url_for('main.listing_detail', listing_id=interest.listing_id))


@main.route('/marketplace/interests/<int:interest_id>/decline', methods=['POST'])
@login_required
def decline_interest(interest_id):
    user = get_current_user()
    interest = db.session.get(ListingInterest, interest_id)
    if interest is None:
        return render_template('404.html'), 404
    if interest.listing.seller_id != user.user_id:
        flash('You are not authorised to decline this request.', 'error')
        return redirect(url_for('main.marketplace'))
    interest.status = 'declined'
    db.session.commit()
    flash('Offer declined.', 'success')
    return redirect(url_for('main.listing_detail', listing_id=interest.listing_id))


# ── Route: Predict (POST) ─────────────────────────────────────────────────────

@main.route('/predict', methods=['POST'])
@login_required
def predict_route():
    """
    Accepts image, runs model, saves image + result to database.
    Returns JSON with prediction, recommendation, similar scans by same class.
    Impact points removed from response.
    """
    if 'image' not in request.files:
        return jsonify({'error': 'No image file included.'}), 400

    file = request.files['image']

    if file.filename == '':
        return jsonify({'error': 'No file selected.'}), 400

    if not allowed_file(file.filename, current_app.config['ALLOWED_EXTENSIONS']):
        return jsonify({'error': 'Invalid file type. Use JPG, PNG, or WEBP.'}), 400

    user = get_current_user()

    # Save image to user's permanent folder
    image_filename = save_user_image(
        file          = file,
        user_id       = user.user_id,
        upload_folder = current_app.config['UPLOAD_FOLDER']
    )
    image_full_path = os.path.join(
        current_app.static_folder, image_filename.replace('/', os.sep)
    )

    try:
        # Run AI prediction
        result = predict(
            model       = current_app.config['MODEL'],
            image_path  = image_full_path,
            class_names = current_app.config['CLASS_NAMES'],
            image_size  = current_app.config['IMAGE_SIZE']
        )

        recommendation = get_recommendation(result['predicted_class'])
        history_tag    = get_history_tag(result['predicted_class'])

        guidance = DisposalGuidance.query.filter_by(
            waste_category=result['predicted_class']
        ).first()
        if guidance is None:
            return jsonify({'error': 'Disposal guidance is unavailable for this category.'}), 500

        classification = Classification(
            user_id=user.user_id,
            guidance_id=guidance.guidance_id,
            image_path=image_filename,
            predicted_category=result['predicted_class'],
            confidence_score=result['confidence'],
        )
        db.session.add(classification)
        db.session.commit()

        # ── Similar recent scans — same class, excluding this scan ────────────
        # Fetches the 3 most recent scans by this user with the same class
        similar = Classification.query \
            .filter_by(user_id=user.user_id, predicted_category=result['predicted_class']) \
            .filter(Classification.classification_id != classification.classification_id) \
            .order_by(Classification.timestamp.desc()) \
            .limit(3).all()

        image_url = url_for('static', filename=image_filename)

        return jsonify({
            **result,
            'recommendation':  recommendation,
            'history_tag':     history_tag,
            'timestamp':       format_eat(classification.timestamp),
            'image_url':       image_url,
            'similar_scans':   [classification_to_dict(s) for s in similar],
            'recycling_centers_url': url_for('main.recycling_centers',
                                              category=result['predicted_class']),
        }), 200

    except Exception as e:
        cleanup_file(image_full_path)
        return jsonify({'error': f'Prediction failed: {str(e)}'}), 500


# ── Route: History ────────────────────────────────────────────────────────────

@main.route('/history')
@login_required
def history():
    """
    Paginated, filterable, searchable classification history.
    Page size is controlled by ITEMS_PER_PAGE constant above.
    """
    user         = get_current_user()
    filter_type  = request.args.get('filter', 'all').lower()
    search_query = request.args.get('q', '').lower().strip()
    page         = request.args.get('page', 1, type=int)

    # Base query
    query = Classification.query.filter_by(user_id=user.user_id) \
                                  .order_by(Classification.timestamp.desc())

    # Apply category filter
    if filter_type == 'recyclable':
        query = query.join(DisposalGuidance).filter(
            DisposalGuidance.waste_category.notin_(['organic', 'ewaste'])
        )
    elif filter_type == 'non-recyclable':
        query = query.join(DisposalGuidance).filter(
            DisposalGuidance.waste_category.in_(['organic', 'ewaste'])
        )

    scans = query.all()

    # Apply text search in Python
    if search_query:
        scans = [s for s in scans
                 if search_query in s.predicted_category.lower()]

    # ── Pagination ────────────────────────────────────────────────────────────
    total_items  = len(scans)
    total_pages  = max(1, -(-total_items // ITEMS_PER_PAGE))  # ceiling division
    page         = max(1, min(page, total_pages))             # clamp to valid range
    start        = (page - 1) * ITEMS_PER_PAGE
    end          = start + ITEMS_PER_PAGE
    paged_scans  = scans[start:end]

    return render_template('history.html',
                           user=user,
                           history=[classification_to_dict(s) for s in paged_scans],
                           active_filter=filter_type,
                           search_query=search_query,
                           active_page='history',
                           current_page=page,
                           total_pages=total_pages,
                           total_items=total_items)


# ── Route: Delete Scan Record ─────────────────────────────────────────────────

@main.route('/history/delete/<int:scan_id>', methods=['POST'])
@login_required
def delete_scan(scan_id):
    """
    Deletes a single scan record and its associated image file.
    Only the owner of the record can delete it — the user_id check
    prevents one user from deleting another user's records.
    Returns JSON so the history page can remove the row without reloading.
    """
    user = get_current_user()
    scan = db.session.get(Classification, scan_id)

    # Security check — ensure this scan belongs to the current user
    if not scan or scan.user_id != user.user_id:
        return jsonify({'error': 'Record not found.'}), 404

    # Delete the image file from disk if it exists
    if scan.image_path:
        image_path = os.path.join(
            current_app.static_folder,
            scan.image_path.replace('/', os.sep)
        )
        cleanup_file(image_path)

    # Delete the database record
    db.session.delete(scan)
    db.session.commit()

    return jsonify({'success': True, 'deleted_id': scan_id}), 200
