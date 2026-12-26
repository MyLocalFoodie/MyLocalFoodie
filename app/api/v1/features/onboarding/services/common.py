# -*- coding: utf-8 -*-
"""Helpers shared by the company, venue and employee onboarding services."""

from __future__ import annotations

import json
import logging
from functools import wraps
from typing import Any, Callable, Dict, Iterable, Optional

import mongoengine as me
from flask import jsonify, request

from app.models.business_entities.venues_models import Venue
from app.models.users.business_users_models import BusinessUser
from app.services.staff_directory.directory_services import (
    COMPANY_WIDE_TIERS,
    get_role_tier,
)
from app.utils.onboarding.phoneNumber_validator_utils import normalize_aus_phone_number

logger = logging.getLogger(__name__)


class NotAllowedError(Exception):
    """The signed-in user may not do this."""


def require_fields(data: Any, fields: Iterable[str], label: str = "") -> None:
    """Raise ValueError unless `data` is an object with a value for every field."""
    prefix = f"{label} " if label else ""
    if not isinstance(data, dict):
        raise ValueError(f"Missing {label or 'request'} details")
    missing = [
        f for f in fields
        if data.get(f) is None or (isinstance(data[f], str) and not data[f].strip())
    ]
    if missing:
        raise ValueError(f"Missing {prefix}fields: {', '.join(missing)}")
    not_text = [f for f in fields if not isinstance(data[f], (str, int, float, dict, list))]
    if not_text:
        raise ValueError(f"Invalid {prefix}fields: {', '.join(not_text)}")


def parse_phone(value: Any, label: str) -> str:
    """Return an Australian phone number in the format the models store."""
    phone = normalize_aus_phone_number(str(value))
    if not phone:
        raise ValueError(f"{label} must be a valid Australian phone number")
    return phone


def next_free_id(generate: Callable[[], str], model: Any, field: str) -> str:
    """
    Generate IDs until one is unused.

    Records created before the counters existed may already hold low numbers.
    """
    while True:
        candidate = generate()
        if not model.objects(**{field: candidate}).first():
            return candidate


def save_together(*documents: me.Document) -> None:
    """
    Save the documents in order (each is validated as it is saved).

    If a save fails, the ones already saved are removed so that a retry isn't
    blocked by a half-finished registration.
    """
    saved = []
    try:
        for doc in documents:
            doc.save()
            saved.append(doc)
    except Exception:
        for doc in reversed(saved):
            try:
                doc.delete()
            except Exception:
                logger.exception("Could not undo a partly saved onboarding record")
        raise


def _find_field_errors(errors: Any) -> Dict[str, str]:
    """Flatten nested model errors to {field: message}."""
    found: Dict[str, str] = {}
    for name, detail in (errors.items() if isinstance(errors, dict) else ()):
        nested = _find_field_errors(detail)
        found.update(nested or {str(name): str(detail)})
    return found


def describe_model_error(error: me.ValidationError) -> str:
    """Turn a model validation error into a message a user can act on."""
    errors = _find_field_errors(error.to_dict())
    general = errors.pop("__all__", None)
    if errors:
        return f"Please check: {', '.join(sorted(f.replace('_', ' ') for f in errors))}"
    return general or error.message or "Some details are not valid"


def get_company_manager(session_user: Optional[Dict[str, Any]]) -> BusinessUser:
    """
    Return the signed-in user's current record if they may onboard people and venues.

    Role and company come from the database, not the session or token, so a
    demotion or deactivation takes effect straight away.
    """
    payroll_id = (session_user or {}).get("payroll_id")
    user = BusinessUser.objects(payroll_id=payroll_id).first() if payroll_id else None
    if (
        not user
        or user.status == "inactive"
        or get_role_tier(user.role_id) not in COMPANY_WIDE_TIERS
    ):
        raise NotAllowedError("Only senior or executive management can do this")
    return user


def require_same_company(manager: BusinessUser, company_id: Any) -> None:
    if not company_id or manager.company_id != company_id:
        raise NotAllowedError("You can only manage your own company")


def find_company_venue(company: Any, venue_id: Any) -> Optional[Venue]:
    """Return the venue if it belongs to the company."""
    for venue in (company.venues if company else []) or []:
        if getattr(venue, "venue_id", None) == venue_id:
            return venue
    return None


def handle_onboarding_errors(view: Callable) -> Callable:
    """Turn expected onboarding failures into JSON errors the forms can show."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        try:
            return view(*args, **kwargs)
        except NotAllowedError as e:
            return jsonify({"error": str(e)}), 403
        except me.NotUniqueError:
            logger.warning("Duplicate record in %s", view.__name__)
            return jsonify({"error": "A record with these details already exists"}), 409
        except me.ValidationError as e:
            logger.warning("Invalid details in %s: %s", view.__name__, e)
            return jsonify({"error": describe_model_error(e)}), 400
        except ValueError as e:
            logger.warning("Rejected details in %s: %s", view.__name__, e)
            return jsonify({"error": str(e)}), 400
        except Exception:
            logger.exception("Error in %s", view.__name__)
            return jsonify({"error": "Internal server error"}), 500
    return wrapper


def raw_password(*path: str) -> str:
    """
    Read a password exactly as typed.

    The JSON sanitiser strips leading "$" signs, which would change the password.
    Passwords are hashed, never used in a query.
    """
    value: Any = json.loads(request.get_data(as_text=True))
    for key in path:
        value = value.get(key) if isinstance(value, dict) else None
    if not isinstance(value, str):
        raise ValueError("Password is required")
    return value
