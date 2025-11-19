#!/usr/bin/env python3
# ============================================================================
#              app/scripts/calendar/create_indexes.py
#   Script to create MongoDB compound indexes for calendar collections
# ============================================================================
"""
Creates optimized compound indexes for calendar collections.

Usage:
    python -m app.scripts.calendar.create_indexes

    Or via Flask CLI:
    flask calendar.create-indexes

Indexes Created:
    - Calendars: calendar_type, company scoping, uniqueness constraints
    - CalendarEvents: time-windowed queries, RBAC filtering, soft delete
    - Invitations: status filtering, guest/organizer lookup, uniqueness

All indexes are idempotent (safe to run multiple times).
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

# Ensure project root on path
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

logger = logging.getLogger(__name__)


def create_calendar_indexes():
    """Create all calendar-related MongoDB indexes."""
    from app.models.calendar.calendar_models import Calendar, CalendarEvent, Invitation

    print("=" * 70)
    print("Creating Calendar MongoDB Indexes")
    print("=" * 70)

    # Calendar collection
    print("\n1. Creating Calendar indexes...")
    try:
        Calendar.ensure_indexes()
        print("    Calendar indexes created successfully")
    except Exception as e:
        print(f"    Failed to create Calendar indexes: {e}")
        logger.exception("Calendar index creation failed")

    # CalendarEvent collection
    print("\n2. Creating CalendarEvent indexes...")
    try:
        CalendarEvent.ensure_indexes()
        print("    CalendarEvent indexes created successfully")
    except Exception as e:
        print(f"    Failed to create CalendarEvent indexes: {e}")
        logger.exception("CalendarEvent index creation failed")

    # Invitation collection
    print("\n3. Creating Invitation indexes...")
    try:
        Invitation.ensure_indexes()
        print("    Invitation indexes created successfully")
    except Exception as e:
        print(f"    Failed to create Invitation indexes: {e}")
        logger.exception("Invitation index creation failed")

    print("\n" + "=" * 70)
    print("Index creation complete!")
    print("=" * 70)


def main():
    """Main entry point."""
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Connect to MongoDB
    print("\nConnecting to MongoDB...")
    try:
        import mongoengine
        from app.config.base_config import get_config

        config = get_config('development')
        mongo_uri = config.MONGO_URI or config.MONGODB_URI
        mongo_db = config.MONGO_DBNAME or config.MONGODB_DBNAME

        mongoengine.connect(
            db=mongo_db,
            host=mongo_uri,
            alias='default',
        )
        print(f" Connected to database: {mongo_db}")

    except Exception as e:
        print(f" Failed to connect to MongoDB: {e}")
        logger.exception("MongoDB connection failed")
        return 1

    # Create indexes
    try:
        create_calendar_indexes()
        return 0
    except Exception as e:
        print(f"\n Index creation failed: {e}")
        logger.exception("Index creation failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
