"""
Simple Routes for Maestro AI Chat

This package contains simple Flask routes for personas and health checks.
"""

from .persona_routes import persona_bp
from .health import health_bp

__all__ = ['persona_bp', 'health_bp']
