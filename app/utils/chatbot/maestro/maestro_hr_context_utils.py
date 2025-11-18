# app/utils/chatbot/maestro/maestro_hr_context_utils.py
# -*- coding: utf-8 -*-
"""
Maestro · HR Context Resolver Utilities

Pulls jurisdiction, company profile, and employment metadata for the
CURRENT logged-in user from MongoDB collections:

- business_users
- business_venues
- business_entities (companies)

Designed to:
- Be auto-discovered by utils_registry (filename *_utils.py)
- Expose resolve_hr_context(user_id, ...) for chatbot/personas
"""

from __future__ import annotations

from typing import Any, Dict, Optional
from logging import getLogger

from flask import current_app

log = getLogger(__name__)

# NOTE: adjust these imports to your actual model module paths
try:
    from app.models.users.business_users_models import BusinessUser
    from app.models.business_entities.venues_models import BusinessVenue
    from app.models.business_entities.companies_models import BusinessCompany
except Exception:  # keep import from breaking app startup
    BusinessUser = BusinessVenue = BusinessCompany = None  # type: ignore[assignment]


def _safe_get_company(company_id: str) -> Optional[Any]:
    if not BusinessCompany:
        return None
    try:
        return BusinessCompany.objects(company_id=company_id).first()
    except Exception as e:
        log.warning("HR context: company lookup failed for %s: %s", company_id, e)
        return None


def _safe_get_venue(venue_id: str) -> Optional[Any]:
    if not BusinessVenue:
        return None
    try:
        return BusinessVenue.objects(venue_id=venue_id).first()
    except Exception as e:
        log.warning("HR context: venue lookup failed for %s: %s", venue_id, e)
        return None


def _safe_get_user(user_id: str) -> Optional[Any]:
    if not BusinessUser:
        return None
    try:
        # user_id could be Mongo _id, linking_id, or payroll_id – adapt as needed
        qs = BusinessUser.objects
        user = (
            qs(linking_id=user_id).first()
            or qs(payroll_id=user_id).first()
            or qs(id=user_id).first()
        )
        return user
    except Exception as e:
        log.warning("HR context: user lookup failed for %s: %s", user_id, e)
        return None


def resolve_hr_context(user_id: str, app: Optional[Any] = None) -> Dict[str, Any]:
    """
    Build a unified HR context dict for the given logged-in user.

    Returns a structure suitable to pass into the HR-Pro persona, e.g.:

    {
      "jurisdiction": "AU-VIC",
      "company": {...},
      "venue": {...},
      "employment": {...},
      "employment_types": ["full time"],
      "company_size": "50-99",
    }
    """
    if app is None:
        try:
            app = current_app  # type: ignore[assignment]
        except Exception:
            app = None

    ctx: Dict[str, Any] = {
        "jurisdiction": "TBD",
        "company": {},
        "venue": {},
        "employment": {},
        "employment_types": [],
        "company_size": "TBD",
        "union_presence": "unknown",
    }

    user = _safe_get_user(user_id)
    if not user:
        return ctx

    # --- Company & venue basics ---------------------------------------------
    company_id = getattr(user, "company_id", None)
    venue_id = getattr(user, "venue_id", None)

    company = _safe_get_company(company_id) if company_id else None
    venue = _safe_get_venue(venue_id) if venue_id else None

    # Jurisdiction: prefer venue.state, then user.address.state, then company
    state = None
    try:
        if venue and getattr(venue, "state", None):
            state = venue.state
        elif getattr(user, "address", None) and getattr(user.address, "state", None):
            state = user.address.state
        elif company and getattr(company, "state", None):
            state = company.state
    except Exception:
        pass

    if state:
        # You can make this richer (e.g. "AU-VIC") if you want
        ctx["jurisdiction"] = f"AU-{state}" if len(state) > 3 else state

    # Company summary
    if company:
        ctx["company"] = {
            "company_id": getattr(company, "company_id", None),
            "company_name": getattr(company, "company_name", None),
            "entity_type": getattr(company, "entity_type", None),
            "head_office_suburb": getattr(getattr(company, "address", None), "suburb", None)
            if getattr(company, "address", None) else None,
        }

    # Venue summary + rough size
    if venue:
        ctx["venue"] = {
            "venue_id": getattr(venue, "venue_id", None),
            "venue_name": getattr(venue, "venue_name", None),
            "suburb": getattr(venue, "suburb", None),
            "state": getattr(venue, "state", None),
            "post_code": getattr(venue, "post_code", None),
        }
        # very approximate headcount from workareas[].employees[]
        try:
            workareas = getattr(venue, "workareas", []) or []
            headcount = sum(len(getattr(wa, "employees", []) or []) for wa in workareas)
            if headcount == 0:
                ctx["company_size"] = "TBD"
            elif headcount < 20:
                ctx["company_size"] = "1-19"
            elif headcount < 50:
                ctx["company_size"] = "20-49"
            elif headcount < 100:
                ctx["company_size"] = "50-99"
            else:
                ctx["company_size"] = "100+"
        except Exception:
            pass

    # Employment details from business_users
    employment_details = getattr(user, "employment_details", None)
    if employment_details:
        employment_type = getattr(employment_details, "employment_type", None)
        if employment_type:
            ctx["employment_types"].append(str(employment_type))

        ctx["employment"] = {
            "employment_type": employment_type,
            "pay_type": getattr(employment_details, "pay_type", None),
            "pay_rate": getattr(employment_details, "pay_rate", None),
        }

    return ctx


# --------------------------------------------------------------------------- #
# Registry hook (optional)
# --------------------------------------------------------------------------- #

def init_utils(app, registry=None) -> None:
    """
    Optional utils_registry hook.

    Registers a callable so other components can do:
      registry.get("chatbot.maestro.hr.resolve_hr_context")(user_id)
    """
    # UtilsRegistry exposes register_func / register_class / register_module
    if not registry or not hasattr(registry, "register_func"):
        return

    try:
        registry.register_func(
            "chatbot.maestro.hr.resolve_hr_context",
            lambda user_id: resolve_hr_context(user_id, app),
        )
    except Exception as e:
        log.warning("HR context utils registry registration issue: %s", e)
