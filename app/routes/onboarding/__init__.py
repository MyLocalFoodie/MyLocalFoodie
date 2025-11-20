# -*- coding: utf-8 -*-
"""
Onboarding routes package.

Imports all route modules to register them with the blueprint.
"""

from . import company_routes, venue_routes, employee_routes, utility_routes

__all__ = ["company_routes", "venue_routes", "employee_routes", "utility_routes"]
