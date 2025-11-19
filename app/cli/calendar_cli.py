# ============================================================================
#                     app/cli/calendar_cli.py
#           Flask CLI Commands for Calendar Management
# ============================================================================
"""
Flask CLI commands for calendar operations.

Usage:
    flask calendar.create-indexes    - Create MongoDB indexes
    flask calendar.demo-data          - Load demo data (development only)

Register these commands in your Flask app via:
    from app.cli.calendar_cli import calendar_cli
    app.cli.add_command(calendar_cli)
"""

from __future__ import annotations

import click
from flask import current_app
from flask.cli import AppGroup

calendar_cli = AppGroup('calendar', help='Calendar management commands')


@calendar_cli.command('create-indexes')
def create_indexes():
    """Create MongoDB compound indexes for calendar collections."""
    click.echo("Creating calendar MongoDB indexes...")

    try:
        from app.models.calendar.calendar_models import Calendar, CalendarEvent, Invitation

        # Create indexes for each collection
        Calendar.ensure_indexes()
        click.echo(" Calendar indexes created")

        CalendarEvent.ensure_indexes()
        click.echo(" CalendarEvent indexes created")

        Invitation.ensure_indexes()
        click.echo(" Invitation indexes created")

        click.echo("\n All calendar indexes created successfully!")

    except Exception as e:
        click.echo(f" Failed to create indexes: {e}", err=True)
        raise


@calendar_cli.command('demo-data')
@click.option('--force', is_flag=True, help='Force creation even in production')
def load_demo_data(force):
    """Load demo calendar data (development only)."""
    if current_app.config.get('ENV') == 'production' and not force:
        click.echo(" Cannot load demo data in production (use --force to override)", err=True)
        return

    click.echo("Loading calendar demo data...")
    click.echo(" Demo data loading not yet implemented")
    click.echo("   Create fixtures in app/fixtures/calendar_seed.json and implement loader")


__all__ = ['calendar_cli']
