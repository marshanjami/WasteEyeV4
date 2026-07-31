# =============================================================================
# app/auth.py
# Authentication Routes
# -----------------------------------------------------------------------------
# Handles all user account routes:
#   GET/POST  /login           — login form
#   GET/POST  /signup          — registration form
#   GET       /logout          — clears session and redirects to login
#   GET/POST  /forgot-password — request a password reset token
#   GET/POST  /reset-password/<token> — use token to set a new password
#   GET/POST  /profile         — view and update username/password
#
# Passwords are NEVER stored in plain text.
# werkzeug.security handles hashing with pbkdf2:sha256 (built into Flask).
# =============================================================================

from datetime import datetime
from functools import wraps

from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, session, current_app
)
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

from . import db
from .models import User

# All auth routes live under the 'auth' blueprint
auth = Blueprint('auth', __name__)


# ── Login Required Decorator ───────────────────────────────────────────────────

def login_required(f):
    """
    Decorator that protects routes from unauthenticated access.
    If the user is not logged in (no user_id in session), redirects to /login.

    Usage:
        @main.route('/dashboard')
        @login_required
        def dashboard():
            ...
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'info')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def get_current_user():
    """
    Returns the currently logged-in User object from the database,
    or None if no user is logged in.
    """
    user_id = session.get('user_id')
    if not user_id:
        return None
    return db.session.get(User, user_id)


# ── Route: Login ───────────────────────────────────────────────────────────────

@auth.route('/login', methods=['GET', 'POST'])
def login():
    """
    GET  → renders the login form
    POST → validates credentials and logs the user in
    """

    # If already logged in, go straight to dashboard
    if 'user_id' in session:
        return redirect(url_for('main.dashboard'))

    if request.method == 'POST':
        email    = request.form.get('email',    '').strip().lower()
        password = request.form.get('password', '').strip()

        # Basic presence check
        if not email or not password:
            flash('Please enter both email and password.', 'error')
            return render_template('login.html')

        # Look up the user by email
        user = User.query.filter_by(email=email).first()

        # check_password_hash compares the submitted password against
        # the stored hash — it never decrypts the hash
        if not user or not check_password_hash(user.password_hash, password):
            flash('Incorrect email or password. Please try again.', 'error')
            return render_template('login.html')

        # Success — store user ID in the session cookie
        session['user_id'] = user.user_id
        session['name'] = user.name
        return redirect(url_for('main.dashboard'))

    return render_template('login.html')


# ── Route: Signup ──────────────────────────────────────────────────────────────

@auth.route('/signup', methods=['GET', 'POST'])
def signup():
    """
    GET  → renders the signup form
    POST → validates input, creates account, and logs the user in
    """

    if 'user_id' in session:
        return redirect(url_for('main.dashboard'))

    if request.method == 'POST':
        name      = request.form.get('name',      '').strip()
        email     = request.form.get('email',     '').strip().lower()
        password  = request.form.get('password',  '').strip()
        password2 = request.form.get('password2', '').strip()

        # ── Validation ─────────────────────────────────────────────────────
        if not all([name, email, password, password2]):
            flash('All fields are required.', 'error')
            return render_template('signup.html')

        if len(name) < 3:
            flash('Name must be at least 3 characters.', 'error')
            return render_template('signup.html')

        if len(password) < 8:
            flash('Password must be at least 8 characters.', 'error')
            return render_template('signup.html')

        if password != password2:
            flash('Passwords do not match.', 'error')
            return render_template('signup.html')

        # Check email is not already registered
        if User.query.filter_by(email=email).first():
            flash('An account with that email already exists.', 'error')
            return render_template('signup.html')

        # ── Create user ────────────────────────────────────────────────────
        # generate_password_hash uses pbkdf2:sha256 with a random salt
        # The hash is safe to store — it cannot be reversed to get the password
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

        new_user = User(
            name          = name,
            email         = email,
            password_hash = hashed_password
        )
        db.session.add(new_user)
        db.session.commit()

        # Log the new user in immediately
        session['user_id'] = new_user.user_id
        session['name'] = new_user.name

        flash(f'Welcome to WasteEye, {name}! Your account has been created.', 'success')
        return redirect(url_for('main.dashboard'))

    return render_template('signup.html')


# ── Route: Logout ──────────────────────────────────────────────────────────────

@auth.route('/logout')
def logout():
    """
    Clears the session and redirects to the login page.
    """
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))


# ── Route: Forgot Password ─────────────────────────────────────────────────────

@auth.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    """
    GET  → renders the forgot password form (email input)
    POST → generates a secure reset token and stores it on the user record

    In production this token would be emailed to the user.
    For this project the token is shown on screen so it can be tested
    without an email server. This is clearly noted in the UI.
    """

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()

        if not email:
            flash('Please enter your email address.', 'error')
            return render_template('forgot_password.html')

        user = User.query.filter_by(email=email).first()

        # Always show success message even if email not found —
        # this prevents attackers from discovering which emails are registered
        if user:
            serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
            token = serializer.dumps(user.user_id, salt='password-reset')

            # In production: send email with reset link
            # For now: pass the reset link to the template to display
            reset_link = url_for('auth.reset_password', token=token, _external=True)
            return render_template('forgot_password.html',
                                   reset_link=reset_link,
                                   submitted=True)

        return render_template('forgot_password.html', submitted=True)

    return render_template('forgot_password.html', submitted=False)


# ── Route: Reset Password ──────────────────────────────────────────────────────

@auth.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """
    GET  → validates the token and shows the new password form
    POST → sets the new password if the token is valid and not expired
    """

    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    try:
        user_id = serializer.loads(token, salt='password-reset',
                                   max_age=current_app.config['RESET_TOKEN_EXPIRY_SECONDS'])
    except (BadSignature, SignatureExpired):
        flash('This password reset link is invalid or has expired.', 'error')
        return redirect(url_for('auth.forgot_password'))
    user = db.session.get(User, user_id)
    if user is None:
        flash('This password reset link is invalid or has expired.', 'error')
        return redirect(url_for('auth.forgot_password'))

    if request.method == 'POST':
        password  = request.form.get('password',  '').strip()
        password2 = request.form.get('password2', '').strip()

        if len(password) < 8:
            flash('Password must be at least 8 characters.', 'error')
            return render_template('reset_password.html', token=token)

        if password != password2:
            flash('Passwords do not match.', 'error')
            return render_template('reset_password.html', token=token)

        # Update the password hash and clear the reset token
        user.password_hash      = generate_password_hash(password, method='pbkdf2:sha256')
        db.session.commit()

        flash('Your password has been reset. Please log in with your new password.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('reset_password.html', token=token)


# ── Route: Profile ─────────────────────────────────────────────────────────────

@auth.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """
    GET  → shows the profile page with username and account info
    POST → handles username change OR password change (separate form fields)
    """
    user = get_current_user()

    if request.method == 'POST':
        action = request.form.get('action')

        # ── Change Username ────────────────────────────────────────────────
        if action == 'change_name':
            new_name = request.form.get('name', '').strip()

            if len(new_name) < 3:
                flash('Name must be at least 3 characters.', 'error')
            else:
                user.name = new_name
                db.session.commit()
                session['name'] = new_name
                flash('Name updated successfully.', 'success')

        # ── Change Password ────────────────────────────────────────────────
        elif action == 'change_password':
            current_password = request.form.get('current_password', '').strip()
            new_password     = request.form.get('new_password',     '').strip()
            confirm_password = request.form.get('confirm_password', '').strip()

            if not check_password_hash(user.password_hash, current_password):
                flash('Current password is incorrect.', 'error')
            elif len(new_password) < 8:
                flash('New password must be at least 8 characters.', 'error')
            elif new_password != confirm_password:
                flash('New passwords do not match.', 'error')
            else:
                user.password_hash = generate_password_hash(
                    new_password, method='pbkdf2:sha256'
                )
                db.session.commit()
                flash('Password changed successfully.', 'success')

        return redirect(url_for('auth.profile'))

    # Get user's scan stats for the profile page
    from .models import Classification
    total_scans = Classification.query.filter_by(user_id=user.user_id).count()

    return render_template('profile.html',
                           user=user,
                           total_scans=total_scans,
                           active_page='profile')
