# =============================================================================
# app/__init__.py
# Flask Application Factory
# -----------------------------------------------------------------------------
# Creates and configures the Flask app, initialises the database,
# loads the AI model, registers blueprints, and sets up the automatic
# image cleanup hook that runs once per day.
# =============================================================================

from flask import Flask
from flask_sqlalchemy import SQLAlchemy

# db created at module level so models.py can import without circular imports
db = SQLAlchemy()


def create_app():
    app = Flask(
        __name__,
        template_folder='../templates',
        static_folder='../static'
    )

    from .config import Config
    app.config.from_object(Config)

    # ── Initialise SQLAlchemy ──────────────────────────────────────────────────
    db.init_app(app)

    # ── Load AI model once at startup ──────────────────────────────────────────
    from .model import load_model
    app.config['MODEL'] = load_model(app.config['MODEL_PATH'])

    # ── Create database tables ─────────────────────────────────────────────────
    with app.app_context():
        from . import models   # noqa
        from .database import migrate_legacy_schema, seed_disposal_guidance
        migrate_legacy_schema()
        db.create_all()
        seed_disposal_guidance()

    # ── Register blueprints ────────────────────────────────────────────────────
    from .routes import main
    from .auth   import auth
    app.register_blueprint(main)
    app.register_blueprint(auth)

    # ── Register automatic image cleanup hook ──────────────────────────────────
    # This runs before every request but does real work at most once per day
    # (controlled by the sentinel file in utils.cleanup_old_images).
    from .utils import cleanup_old_images

    @app.before_request
    def run_image_cleanup():
        """
        Triggers the image cleanup check before each request.
        Internally, cleanup_old_images() uses a sentinel file to ensure
        it only scans the uploads folder at most once every 24 hours,
        so this adds negligible overhead to normal requests.
        """
        cleanup_old_images(
            upload_folder   = app.config['UPLOAD_FOLDER'],
            retention_days  = app.config['IMAGE_RETENTION_DAYS']
        )

    # ── Register custom error pages ────────────────────────────────────────────
    @app.errorhandler(404)
    def page_not_found(e):
        from flask import render_template
        return render_template('404.html'), 404

    @app.errorhandler(500)
    def internal_error(e):
        from flask import render_template
        return render_template('404.html', error_code=500), 500

    return app
