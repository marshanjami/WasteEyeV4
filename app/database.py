"""Small, idempotent SQLite migration for the original WasteEye schema."""

from sqlalchemy import inspect

from . import db


def migrate_legacy_schema():
    """Preserve legacy records while replacing the old three-table design."""
    inspector = inspect(db.engine)
    tables = set(inspector.get_table_names())

    # Add status column to listing_interests if it exists but is missing status
    if 'listing_interests' in tables:
        columns = [col['name'] for col in inspector.get_columns('listing_interests')]
        if 'status' not in columns:
            with db.engine.begin() as connection:
                connection.exec_driver_sql(
                    "ALTER TABLE listing_interests ADD COLUMN status VARCHAR(20) NOT NULL DEFAULT 'pending'"
                )

    if 'scan_history' not in tables:
        return

    with db.engine.begin() as connection:
        connection.exec_driver_sql("""
            CREATE TABLE users_migrated (
                user_id INTEGER NOT NULL PRIMARY KEY,
                name VARCHAR(80) NOT NULL,
                email VARCHAR(120) NOT NULL UNIQUE,
                password_hash VARCHAR(256) NOT NULL,
                created_at DATETIME NOT NULL
            )
        """)
        connection.exec_driver_sql("""
            INSERT INTO users_migrated (user_id, name, email, password_hash, created_at)
            SELECT id, username, email, password_hash, COALESCE(created_at, CURRENT_TIMESTAMP)
            FROM users
        """)
        connection.exec_driver_sql("""
            CREATE TABLE recycling_centres_migrated (
                centre_id INTEGER NOT NULL PRIMARY KEY,
                name VARCHAR(150) NOT NULL,
                latitude FLOAT NOT NULL,
                longitude FLOAT NOT NULL,
                contact_info VARCHAR(255),
                accepted_categories TEXT NOT NULL
            )
        """)
        connection.exec_driver_sql("""
            INSERT INTO recycling_centres_migrated
            SELECT centerid, name, latitude, longitude, contact_info, accepted_categories
            FROM recycling_centers
        """)
        connection.exec_driver_sql("""
            CREATE TABLE disposal_guidance_migrated (
                guidance_id INTEGER NOT NULL PRIMARY KEY,
                waste_category VARCHAR(50) NOT NULL UNIQUE,
                instructions TEXT NOT NULL,
                bag_colour VARCHAR(100) NOT NULL
            )
        """)
        connection.exec_driver_sql("""
            INSERT INTO disposal_guidance_migrated (waste_category, instructions, bag_colour)
            SELECT DISTINCT predicted_class, 'Follow local disposal guidance.', 'Unspecified'
            FROM scan_history
        """)
        connection.exec_driver_sql("""
            CREATE TABLE classifications_migrated (
                classification_id INTEGER NOT NULL PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users_migrated(user_id),
                guidance_id INTEGER NOT NULL REFERENCES disposal_guidance_migrated(guidance_id),
                image_path VARCHAR(200),
                predicted_category VARCHAR(50) NOT NULL,
                confidence_score FLOAT NOT NULL,
                timestamp DATETIME NOT NULL
            )
        """)
        connection.exec_driver_sql("""
            INSERT INTO classifications_migrated
                (classification_id, user_id, guidance_id, image_path, predicted_category, confidence_score, timestamp)
            SELECT s.id, s.user_id, g.guidance_id, s.image_filename, s.predicted_class,
                   s.confidence, COALESCE(s.timestamp, CURRENT_TIMESTAMP)
            FROM scan_history AS s
            JOIN disposal_guidance_migrated AS g ON g.waste_category = s.predicted_class
        """)
        connection.exec_driver_sql('DROP TABLE scan_history')
        connection.exec_driver_sql('DROP TABLE users')
        connection.exec_driver_sql('DROP TABLE recycling_centers')
        connection.exec_driver_sql('ALTER TABLE users_migrated RENAME TO users')
        connection.exec_driver_sql('ALTER TABLE recycling_centres_migrated RENAME TO recycling_centres')
        connection.exec_driver_sql('ALTER TABLE disposal_guidance_migrated RENAME TO disposal_guidance')
        connection.exec_driver_sql('ALTER TABLE classifications_migrated RENAME TO classifications')


def seed_disposal_guidance():
    """Create/update guidance used by the classifier's supported categories."""
    from .models import DisposalGuidance
    from .recommendations import DISPOSAL_RULES

    changed = False
    for category, rule in DISPOSAL_RULES.items():
        guidance = DisposalGuidance.query.filter_by(waste_category=category).first()
        instructions = '\n'.join(rule['steps'])
        bag_colour = rule['bin_colour']
        if guidance is None:
            db.session.add(DisposalGuidance(
                waste_category=category, instructions=instructions, bag_colour=bag_colour
            ))
            changed = True
        elif guidance.instructions == 'Follow local disposal guidance.':
            guidance.instructions = instructions
            guidance.bag_colour = bag_colour
            changed = True
    if changed:
        db.session.commit()
