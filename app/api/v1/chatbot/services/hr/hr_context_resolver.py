# app/api/v1/chatbot/services/hr_context_resolver.py
# -*- coding: utf-8 -*-

from __future__ import annotations

from typing import Any, Dict, Optional
from logging import getLogger

from flask_login import current_user

from app.models.users.business_users_models import BusinessUser
from app.models.business_entities.venues_models import BusinessVenue
from app.models.business_entities.companies_models import BusinessCompany
from app.models.roles.employment.employment_role_models import EmploymentRole

log = getLogger(__name__)


def _safe_get(obj: Any, attr: str, default: Any = None) -> Any:
    return getattr(obj, attr, default)


def resolve_hr_context() -> Dict[str, Any]:
    """
    Resolve HR context for the logged-in user from Mongo collections.

    Returns a dict like:
    {
      "jurisdiction": "AU/VIC",
      "company_name": "...",
      "venue_name": "...",
      "venue_type": "...",
      "company_size": 42,
      "employment_types": ["full-time","casual"],
      "default_role_title": "Senior Sous Chef"  # where available
    }
    """
    ctx: Dict[str, Any] = {}

    if not current_user or not getattr(current_user, "id", None):
        log.debug("[hr-context] No authenticated user; returning empty context")
        return ctx

    try:
        bu: Optional[BusinessUser] = BusinessUser.objects(user_id=current_user.id).first()
    except Exception as e:
        log.warning("[hr-context] Failed to load BusinessUser: %s", e)
        return ctx

    if not bu:
        return ctx

    # Basic employment info from BusinessUser
    ctx["employee_id"] = str(getattr(bu, "id", ""))
    ctx["employment_types"] = list(getattr(bu, "employment_types", []) or [])
    ctx["default_role_title"] = getattr(bu, "role_title", None)

    # Venue & company
    venue: Optional[BusinessVenue] = None
    company: Optional[BusinessCompany] = None

    try:
        venue = _safe_get(bu, "venue", None)
        if venue and not isinstance(venue, BusinessVenue):
            # if stored as id
            venue = BusinessVenue.objects(id=venue).first()
    except Exception:
        venue = None

    if venue:
        ctx["venue_id"] = str(getattr(venue, "id", ""))
        ctx["venue_name"] = _safe_get(venue, "name")
        ctx["venue_type"] = _safe_get(venue, "venue_type")
        ctx["venue_location"] = _safe_get(venue, "location")

        # Derive jurisdiction from venue state/country if present
        country = (getattr(venue, "country", "") or "").upper()
        state = (getattr(venue, "state", "") or "").upper()
        if country or state:
            ctx["jurisdiction"] = "/".join([p for p in (country, state) if p])

    try:
        company = _safe_get(bu, "company", None)
        if company and not isinstance(company, BusinessCompany):
            company = BusinessCompany.objects(id=company).first()
    except Exception:
        company = None

    if company:
        ctx["company_id"] = str(getattr(company, "id", ""))
        ctx["company_name"] = _safe_get(company, "name")
        ctx["company_size"] = _safe_get(company, "employee_count")
        ctx["industry"] = _safe_get(company, "industry")

    return ctx


def lookup_employment_role(title: str, jurisdiction: Optional[str] = None) -> Optional[EmploymentRole]:
    """
    Use the structured employment roles dataset as the canonical source
    for duties/skills where possible.
    """
    try:
        qs = EmploymentRole.objects(title__iexact=title)
        if jurisdiction:
            qs = qs.filter(jurisdiction__iexact=jurisdiction)
        return qs.first()
    except Exception as e:
        log.warning("[hr-context] Failed to lookup EmploymentRole(%s): %s", title, e)
        return None
