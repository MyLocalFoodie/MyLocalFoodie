# ===================================================================================
#               app/routes/resources/compliance/compliance_routes.py
#        compliance Routes - Compliance(resources)Landing Page & enpoint Routes
# ===================================================================================

"""
Compliance Resource routes for Compliance(resources)Landing Page & endpoint Routes.

This module provides:
-           - Compliance Resource landing page
- Health check endpoints for monitoring
- Auto-discovered and registered by app.registries.routes.routes_registry

Route Structure:
    GET  /            -> Compliance Resource Landing Page (templates/resources/compliance/dashboard.html)
    GET  /health      -> Health check endpoint
    GET  /ping        -> Simple ping endpoint
"""

from flask import Blueprint, render_template, redirect, url_for, session
import logging

# ============================================================================
# Blueprint Metadata (for routes registry auto-discovery)
# ============================================================================

__bpname__ = " "
__bpprefix__ = None  # No prefix - routes at root level
__bptag__ = " "
__bpdescription__ = "compliance Routes - Compliance(resources)Landing Page & enpoint Routes"
__version__ = "1.0.0"

# ============================================================================
# Logger
# ============================================================================

logger = logging.getLogger(__name__)
