# =============================================================================
# app/config.py
# Application Configuration
# -----------------------------------------------------------------------------
# All settings in one place. Change values here — nothing else needs updating.
# =============================================================================

import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Config:
    # ── Security ──────────────────────────────────────────────────────────────
    SECRET_KEY = os.environ.get('SECRET_KEY', 'wasteeye-change-this-in-production-xyz789')

    # ── Database ──────────────────────────────────────────────────────────────
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASE_DIR, 'wasteeye.db')}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ── AI Model ──────────────────────────────────────────────────────────────
    MODEL_PATH  = os.path.join(BASE_DIR, 'wasteeye_final_model.keras')
    CLASS_NAMES = ['ewaste', 'glass', 'metal', 'organic', 'paper', 'plastic']

    # ── Image Upload ──────────────────────────────────────────────────────────
    # Uploaded images are saved here permanently (per user sub-folder)
    UPLOAD_FOLDER      = os.path.join(BASE_DIR, 'static', 'uploads')
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024       # 5 MB max upload size
    ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'webp'}

    # ── Image Retention Policy ────────────────────────────────────────────────
    # Images older than this many days are automatically deleted.
    # Change this number to adjust the retention period.
    # Cleanup runs automatically on each request — no scheduler needed.
    IMAGE_RETENTION_DAYS = 7

    # ── Image Preprocessing ───────────────────────────────────────────────────
    # Must match training exactly — do not change these values
    IMAGE_SIZE = (224, 224)

    # ── Password Reset ────────────────────────────────────────────────────────
    RESET_TOKEN_EXPIRY_SECONDS = 3600   # 1 hour