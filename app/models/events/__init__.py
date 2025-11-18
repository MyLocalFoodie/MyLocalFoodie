"""
Events models package.

Contains Event model for calendar and scheduling functionality.
"""

from .events_models import Event, EventCategory, register_models

__all__ = ["Event", "EventCategory", "register_models"]
