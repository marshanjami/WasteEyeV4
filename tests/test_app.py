import unittest
import sys
import os
from unittest.mock import patch, MagicMock

# Add Cwd to path so we can import app modules properly
sys.path.insert(0, os.getcwd())

# Mock load_model before importing app modules to avoid loading TensorFlow/Keras
with patch('app.model.load_model', return_value=MagicMock()):
    from app import create_app, db
    from app.models import User, WasteListing, ListingInterest, DisposalGuidance

class WasteEyeTestCase(unittest.TestCase):
    def setUp(self):
        # Configure app for testing
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.client = self.app.test_client()

        # Create database tables within application context
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        # Note: create_app() automatically runs seed_disposal_guidance() which seeds the categories.

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def register_and_login(self, email="test@test.com", password="password"):
        # Register a test user
        self.client.post('/signup', data={
            'name': 'Test User',
            'email': email,
            'password': password,
            'password2': password
        })
        # Log in
        self.client.post('/login', data={
            'email': email,
            'password': password
        })

    def test_user_authentication(self):
        """Test registration, login, and profile access."""
        # 1. Register a user
        response = self.client.post('/signup', data={
            'name': 'Auth User',
            'email': 'auth@test.com',
            'password': 'password123',
            'password2': 'password123'
        }, follow_redirects=True)
        self.assertIn(b'Your account has been created', response.data)

        # 2. Log in
        response = self.client.post('/login', data={
            'email': 'auth@test.com',
            'password': 'password123'
        }, follow_redirects=True)
        self.assertIn(b'Dashboard', response.data)

        # 3. View Profile
        response = self.client.get('/profile')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'auth@test.com', response.data)

    def test_marketplace_listing_creation(self):
        """Test creating a waste listing, including prefill checks."""
        self.register_and_login()

        # 1. Access listing form with category query param
        response = self.client.get('/marketplace/new?category=plastic')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'selected', response.data)  # prefilled selection check

        # 2. Publish new listing
        response = self.client.post('/marketplace/new', data={
            'title': 'Plastic Bottles Collection',
            'waste_category': 'plastic',
            'quantity': '5 kg',
            'price': '150',
            'location': 'Nairobi',
            'description': 'Clean, washed PET plastic bottles.'
        }, follow_redirects=True)
        self.assertIn(b'Your waste listing is now live.', response.data)

        # 3. Check listing in marketplace page
        response = self.client.get('/marketplace')
        self.assertIn(b'Plastic Bottles Collection', response.data)

    def test_marketplace_listing_with_prefilled_image(self):
        """Test creating a listing carrying over a prefilled scan image path."""
        self.register_and_login()

        # Simulate prefilled image query param (belonging to user_id=1)
        prefilled_path = "uploads/1/test_scan.jpg"
        
        response = self.client.get(f'/marketplace/new?category=plastic&image={prefilled_path}')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'uploads/1/test_scan.jpg', response.data)
        
        response = self.client.post('/marketplace/new', data={
            'title': 'Scanned Bottles',
            'waste_category': 'plastic',
            'quantity': '2 bags',
            'price': '80',
            'location': 'Nakuru',
            'description': 'Clean bottles.',
            'prefilled_image': prefilled_path
        }, follow_redirects=True)
        self.assertIn(b'Your waste listing is now live.', response.data)

        listing = WasteListing.query.filter_by(title='Scanned Bottles').first()
        self.assertIsNotNone(listing)
        self.assertEqual(listing.image_path, prefilled_path)

    def test_marketplace_offer_accept_decline(self):
        """Test offer submission and accept/decline flows."""
        # Setup Seller
        self.register_and_login(email="seller@test.com", password="password")
        self.client.post('/marketplace/new', data={
            'title': 'Cardboard Boxes',
            'waste_category': 'plastic',  # use seeded category
            'quantity': '10 kg',
            'price': '200',
            'location': 'Mombasa',
            'description': 'Dry cardboards.'
        })
        
        # Log out seller
        self.client.get('/logout')

        # Setup Buyer & submit offer
        self.register_and_login(email="buyer@test.com", password="password")
        listing = WasteListing.query.filter_by(title='Cardboard Boxes').first()
        self.assertIsNotNone(listing)
        
        response = self.client.post(f'/marketplace/{listing.listing_id}', data={
            'message': 'I would love to collect these, offering 180.',
            'offer_amount': '180'
        }, follow_redirects=True)
        self.assertIn(b'Your interest was sent to the seller.', response.data)

        # Log out buyer
        self.client.get('/logout')

        # Seller logs back in to accept/decline
        self.register_and_login(email="seller@test.com", password="password")
        interest = ListingInterest.query.first()
        self.assertIsNotNone(interest)
        self.assertEqual(interest.status, 'pending')

        # Accept the offer
        response = self.client.post(f'/marketplace/interests/{interest.interest_id}/accept', follow_redirects=True)
        self.assertIn(b'Offer accepted. Listing marked as sold.', response.data)
        
        # Verify database update
        db.session.refresh(interest)
        db.session.refresh(listing)
        self.assertEqual(interest.status, 'accepted')
        self.assertEqual(listing.status, 'sold')

if __name__ == '__main__':
    unittest.main()
