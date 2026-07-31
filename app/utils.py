# =============================================================================
# app/utils.py
# Utility Helper Functions
# -----------------------------------------------------------------------------
# Covers:
#   - File extension validation
#   - Saving uploaded images to per-user folders
#   - Cleaning up temp files
#   - Deleting images older than the retention period (IMAGE_RETENTION_DAYS)
# =============================================================================

import os
import uuid
from datetime import datetime, timedelta


def allowed_file(filename: str, allowed_extensions: set) -> bool:
    """
    Checks whether an uploaded filename has an allowed image extension.
    """
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in allowed_extensions
    )


def cleanup_file(filepath: str) -> None:
    """
    Deletes a single file from disk if it exists.
    Used to clean up temporary files after processing.
    """
    if filepath and os.path.exists(filepath):
        os.remove(filepath)


def save_user_image(file, user_id: int, upload_folder: str) -> str:
    """
    Saves an uploaded image file into a per-user sub-folder inside static/uploads/.

    Folder structure:
        static/uploads/<user_id>/<uuid>.<ext>

    Using a UUID as the filename avoids collisions if a user uploads
    multiple images at the same time.

    Args:
        file          : The FileStorage object from request.files
        user_id       : The current user's database ID
        upload_folder : The base uploads folder path from config (UPLOAD_FOLDER)

    Returns:
        The relative path from static/ — e.g. "uploads/3/abc123.jpg"
        This is what gets stored in the database and passed to url_for('static').
    """
    ext = file.filename.rsplit('.', 1)[1].lower()

    # Create the user's personal upload sub-folder if it doesn't exist
    user_folder = os.path.join(upload_folder, str(user_id))
    os.makedirs(user_folder, exist_ok=True)

    # Generate a unique filename using UUID
    unique_filename = f"{uuid.uuid4().hex}.{ext}"
    full_path = os.path.join(user_folder, unique_filename)

    # Save the file to disk
    file.save(full_path)

    # Return the relative path from static/ for database storage
    # Use forward slashes so Flask's url_for() works on all platforms
    return f"uploads/{user_id}/{unique_filename}"


def cleanup_old_images(upload_folder: str, retention_days: int) -> int:
    """
    Scans all user upload folders and deletes image files older than
    retention_days. Called automatically on each request via a Flask
    before_request hook so no external scheduler is needed.

    This function is intentionally fast — it only runs a full scan once
    per day by checking a sentinel file timestamp.

    Args:
        upload_folder   : The base uploads folder path (UPLOAD_FOLDER from config)
        retention_days  : How many days to keep images (IMAGE_RETENTION_DAYS from config)

    Returns:
        The number of files deleted in this cleanup run.
    """
    # ── Sentinel file check ────────────────────────────────────────────────────
    # We don't want to scan the entire uploads folder on every single request
    # because that would be slow. Instead we write a small sentinel file each
    # time we run a cleanup. If the sentinel is less than 24 hours old, we
    # skip the scan entirely.
    sentinel_path = os.path.join(upload_folder, '.last_cleanup')

    # Check if cleanup already ran today
    if os.path.exists(sentinel_path):
        last_run = datetime.fromtimestamp(os.path.getmtime(sentinel_path))
        if datetime.utcnow() - last_run < timedelta(hours=24):
            return 0   # Too soon — skip cleanup

    deleted_count = 0
    cutoff_time   = datetime.utcnow() - timedelta(days=retention_days)

    # Walk through all user sub-folders in the uploads directory
    if not os.path.exists(upload_folder):
        return 0

    for user_folder_name in os.listdir(upload_folder):
        user_folder_path = os.path.join(upload_folder, user_folder_name)

        # Only process directories (skip the sentinel file and other files)
        if not os.path.isdir(user_folder_path):
            continue

        for filename in os.listdir(user_folder_path):
            file_path = os.path.join(user_folder_path, filename)

            # Only process image files
            if not os.path.isfile(file_path):
                continue

            # Check file age using its last-modified timestamp
            file_modified = datetime.fromtimestamp(os.path.getmtime(file_path))
            if file_modified < cutoff_time:
                try:
                    os.remove(file_path)
                    deleted_count += 1
                except OSError:
                    # File may have been deleted by another process — skip
                    pass

    # Update the sentinel file timestamp to record when cleanup last ran
    os.makedirs(upload_folder, exist_ok=True)
    with open(sentinel_path, 'w') as f:
        f.write(datetime.utcnow().isoformat())

    if deleted_count > 0:
        print(f"[WasteEye] Cleanup: deleted {deleted_count} image(s) older than {retention_days} days.")

    return deleted_count