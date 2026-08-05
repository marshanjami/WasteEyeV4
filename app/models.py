"""Database models for the four WasteEye tables."""

from datetime import datetime
import json

from . import db


class User(db.Model):
    __tablename__ = 'users'

    user_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    classifications = db.relationship(
        'Classification', back_populates='user', lazy=True,
        cascade='all, delete-orphan'
    )
    listings = db.relationship('WasteListing', back_populates='seller', lazy=True,
                               cascade='all, delete-orphan')
    listing_interests = db.relationship('ListingInterest', back_populates='buyer', lazy=True,
                                        cascade='all, delete-orphan')


class RecyclingCentre(db.Model):
    __tablename__ = 'recycling_centres'

    centre_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    contact_info = db.Column(db.String(255), nullable=True)
    accepted_categories = db.Column(db.Text, nullable=False, default='[]')

    def categories(self):
        try:
            value = json.loads(self.accepted_categories)
            return value if isinstance(value, list) else []
        except (TypeError, json.JSONDecodeError):
            return [item.strip() for item in (self.accepted_categories or '').split(',') if item.strip()]

    def accepts(self, category):
        return not category or category.strip().lower() in {
            item.strip().lower() for item in self.categories()
        }

    def to_dict(self, distance_km=None):
        return {
            'centre_id': self.centre_id,
            'name': self.name,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'contact_info': self.contact_info,
            'accepted_categories': self.categories(),
            'distance_km': round(distance_km, 1) if distance_km is not None else None,
        }


class DisposalGuidance(db.Model):
    __tablename__ = 'disposal_guidance'

    guidance_id = db.Column(db.Integer, primary_key=True)
    waste_category = db.Column(db.String(50), unique=True, nullable=False)
    instructions = db.Column(db.Text, nullable=False)
    bag_colour = db.Column(db.String(100), nullable=False)

    classifications = db.relationship('Classification', back_populates='guidance', lazy=True)


class Classification(db.Model):
    __tablename__ = 'classifications'

    classification_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    guidance_id = db.Column(db.Integer, db.ForeignKey('disposal_guidance.guidance_id'), nullable=False)
    image_path = db.Column(db.String(200), nullable=True)
    predicted_category = db.Column(db.String(50), nullable=False)
    confidence_score = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    user = db.relationship('User', back_populates='classifications')
    guidance = db.relationship('DisposalGuidance', back_populates='classifications')


class WasteListing(db.Model):
    """A waste item a user has made available to the community."""
    __tablename__ = 'waste_listings'

    listing_id = db.Column(db.Integer, primary_key=True)
    seller_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    waste_category = db.Column(db.String(50), nullable=False)
    quantity = db.Column(db.String(80), nullable=False)
    price = db.Column(db.Float, nullable=True)
    description = db.Column(db.Text, nullable=False)
    location = db.Column(db.String(120), nullable=False)
    image_path = db.Column(db.String(200), nullable=True)
    status = db.Column(db.String(20), nullable=False, default='available')
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    seller = db.relationship('User', back_populates='listings')
    interests = db.relationship('ListingInterest', back_populates='listing', lazy=True,
                                cascade='all, delete-orphan')


class ListingInterest(db.Model):
    """A buyer's contact or offer request for a listed waste item."""
    __tablename__ = 'listing_interests'

    interest_id = db.Column(db.Integer, primary_key=True)
    listing_id = db.Column(db.Integer, db.ForeignKey('waste_listings.listing_id'), nullable=False)
    buyer_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    offer_amount = db.Column(db.Float, nullable=True)
    status = db.Column(db.String(20), nullable=False, default='pending')
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    listing = db.relationship('WasteListing', back_populates='interests')
    buyer = db.relationship('User', back_populates='listing_interests')
