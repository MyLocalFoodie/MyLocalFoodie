# -*- coding: utf-8 -*-
"""
app/models/users/business_users_models.py

Business Users (MongoEngine models)

Migration Notes
--------------
- Converted from Pydantic + PyMongo to MongoEngine Documents/EmbeddedDocuments.
- Public names preserved where relevant: BusinessUser, SecurityDetails, EmploymentDetails,
  PayRateBU, NextOfKin, PaymentEntry.
- `BusinessUser.to_dict()` returns a JSON-friendly dict compatible with legacy payloads.
- Indexes declared in meta["indexes"] (unique payroll_id; helper indexes for company/venue/work_area/status, etc.).
- Validation parity for IDs/email/local rules in `clean()`.

Assumptions
-----------
- Passwords are stored hashed in `password` (bcrypt or similar).
- `leave_entitlements` and `accrued_employment` are kept as DictFields to preserve the
  dynamic shapes mutated by the DAO layer ($inc/$set on arbitrary nested keys).
"""

from __future__ import annotations

from app.clock import utc_naive
import re
from typing import Any, Dict, List, Optional

import mongoengine as me
from bson import ObjectId


# ======================================================================
# Embedded models
# ======================================================================

# This module's original phone validation was permissive (spaces/dashes/brackets allowed)
_PHONE_RE = r"^\+?[0-9\s\-\(\)]+$"


# Domain of the work emails generated for new staff
GENERATED_EMAIL_DOMAIN = "mylocalfoodie.com"


class NextOfKin(me.EmbeddedDocument):
    meta = {"strict": False}
    name = me.StringField(required=True, min_length=1)
    relationship = me.StringField(required=True, min_length=1)
    contact = me.StringField(required=True, regex=_PHONE_RE)


class PayRateBU(me.EmbeddedDocument):
    """
    Pay rate block used specifically by Business Users.
    Matches legacy fields that downstream code may read.
    """
    meta = {"strict": False}
    hourly_rate = me.FloatField(required=False, min_value=0)
    per_annum_rate = me.FloatField(required=False, min_value=0)
    fortnight_rate = me.FloatField(required=False, min_value=0)
    monthly_rate = me.FloatField(required=False, min_value=0)


class EmploymentDetails(me.EmbeddedDocument):
    meta = {"strict": False}
    hired_date = me.DateTimeField(required=True)
    employment_type = me.StringField(required=True)  # "full time" | "part time" | "casual"
    pay_type = me.StringField(required=True)         # "salary" | "hourly"
    pay_rate = me.EmbeddedDocumentField(PayRateBU, required=True)
    role_name = me.StringField(required=False, null=True)
    department = me.StringField(required=False, null=True)
    hours_per_week = me.FloatField(required=False, min_value=0, null=True)


class SecurityDetails(me.EmbeddedDocument):
    """
    Login/security tracking used by BusinessUser service.
    (Distinct from business_entities.SecurityStatus; name preserved for compatibility.)
    """
    meta = {"strict": False}
    password_changed_at = me.DateTimeField(required=False, null=True)
    failed_login_attempts = me.IntField(default=0, min_value=0)
    last_login_attempt = me.DateTimeField(required=False, null=True)
    account_locked = me.BooleanField(default=False)
    locked_until = me.DateTimeField(required=False, null=True)
    password_history = me.ListField(me.StringField(), default=list)
    mfa_enabled = me.BooleanField(default=False)


class PaymentEntry(me.EmbeddedDocument):
    """
    Minimal structure for entries pushed into BusinessUser.payments[].
    Kept permissive to allow extra fields.
    """
    meta = {"strict": False}
    reference = me.StringField(required=False)
    pay_date = me.DateTimeField(required=False, null=True)
    pay_period_start = me.DateTimeField(required=False, null=True)
    pay_period_end = me.DateTimeField(required=False, null=True)
    gross = me.FloatField(required=False)
    tax = me.FloatField(required=False)
    net = me.FloatField(required=False)
    super = me.FloatField(required=False)
    recorded_at = me.DateTimeField(required=False, null=True)


# ======================================================================
# Root document
# ======================================================================

class BusinessUser(me.Document):
    """
    Business user account with employment, leave, security and payroll metadata.
    """
    meta = {
        "collection": "business_users",
        "strict": False,
        "indexes": [
            {"fields": ["payroll_id"], "unique": True, "sparse": False},
            {"fields": ["work_email"], "sparse": True},
            {"fields": ["linking_id"], "sparse": False},
            {"fields": ["company_id", "status"], "sparse": False},
            {"fields": ["venue_id", "status"], "sparse": False},
            {"fields": ["work_area_id", "status"], "sparse": False},
            {"fields": ["role_id"], "sparse": False},
            {"fields": ["last_login"], "sparse": False},
            {"fields": ["last_name", "first_name"], "sparse": False},
        ],
    }

    id = me.ObjectIdField(primary_key=True, default=ObjectId)

    # Identity / org
    linking_id = me.StringField(required=True, regex=r"^EMP-\d{4}-\d{4}-\d{6}$")
    payroll_id = me.StringField(required=True, regex=r"^D[A-Z]-\d{6}$")
    company_id = me.StringField(required=True, regex=r"^CNY-\d{4}$")
    company_name = me.StringField(required=True, min_length=2, max_length=100)
    venue_id = me.StringField(required=True, regex=r"^VEN-\d{4}-\d{2}$")
    venue_name = me.StringField(required=True, min_length=2, max_length=100)
    other_venue_ids = me.ListField(me.StringField(), default=list)  # other venues they lead
    work_area_id = me.StringField(required=True, regex=r"^WAI-\d{4}-\d{4}$")
    work_area_name = me.StringField(required=True, min_length=1, max_length=100)
    role_id = me.StringField(required=True, regex=r"^(ADM|BOH|FOH|GSH)-[A-Z]{3}-\d{3}$")
    role_name = me.StringField(required=True, min_length=2, max_length=100)

    # Personal
    first_name = me.StringField(required=True, min_length=1, max_length=100)
    last_name = me.StringField(required=True, min_length=1, max_length=100)
    preferred_name = me.StringField(required=False, null=True, max_length=100)
    date_of_birth = me.DateTimeField(required=False, null=True)
    address = me.StringField(required=True)
    suburb = me.StringField(required=True)
    state = me.StringField(required=True)
    post_code = me.StringField(required=True, regex=r"^\d{4}$")
    personal_contact = me.StringField(required=True, regex=_PHONE_RE)
    next_of_kin = me.EmbeddedDocumentField(NextOfKin, required=False, null=True)

    # Work contact
    work_email = me.EmailField(required=True)

    # Auth (legacy hash stored directly in `password`)
    password = me.StringField(required=True, min_length=20)

    # Employment blocks
    employment_details = me.EmbeddedDocumentField(EmploymentDetails, required=False, null=True)

    # Leave + accrued (kept permissive dicts)
    leave_entitlements = me.DictField(required=True, default=dict)
    accrued_employment = me.DictField(required=True, default=dict)

    # Security & status
    security = me.EmbeddedDocumentField(SecurityDetails, required=False, default=SecurityDetails)
    status = me.StringField(default="active")
    permissions = me.ListField(me.StringField(), default=list)

    # Payments
    payments = me.ListField(me.EmbeddedDocumentField(PaymentEntry), default=list)

    # Timestamps
    created_at = me.DateTimeField(default=utc_naive)
    updated_at = me.DateTimeField(required=False, null=True)
    last_login = me.DateTimeField(required=False, null=True)
    deactivated_at = me.DateTimeField(required=False, null=True)
    reactivated_at = me.DateTimeField(required=False, null=True)

    # -----------------------
    # Validators / clean
    # -----------------------
    def clean(self) -> None:
        # Addresses we generate are <payroll_id>@<our domain>; a real work email may be anything
        if self.work_email and "@" in self.work_email and self.payroll_id:
            local, domain = self.work_email.split("@", 1)
            if domain.lower() == GENERATED_EMAIL_DOMAIN and local != self.payroll_id:
                raise me.ValidationError("Work email must start with payroll ID")

        # linking_id must contain company/work-area numeric parts
        if self.linking_id and self.company_id and self.work_area_id:
            parts = self.linking_id.split("-")
            if len(parts) != 4:
                raise me.ValidationError("Invalid linking_id format (EMP-XXXX-YYYY-ZZZZZZ)")
            company_num = self.company_id.split("-")[1]
            work_area_num = self.work_area_id.split("-")[2]
            if parts[1] != company_num:
                raise me.ValidationError("linking_id company part doesn't match company_id")
            if parts[2] != work_area_num:
                raise me.ValidationError("linking_id work area part doesn't match work_area_id")

    def save(self, *args, **kwargs):
        if not kwargs.get("clean", True):
            # ensure we still validate unless explicitly disabled by caller
            kwargs["clean"] = True
        self.updated_at = utc_naive()
        return super().save(*args, **kwargs)

    # -----------------------
    # Serialization helpers
    # -----------------------
    def to_dict(self, include_id: bool = True) -> Dict[str, Any]:
        d: Dict[str, Any] = {
            "linking_id": self.linking_id,
            "payroll_id": self.payroll_id,
            "company_id": self.company_id,
            "company_name": self.company_name,
            "venue_id": self.venue_id,
            "venue_name": self.venue_name,
            "work_area_id": self.work_area_id,
            "work_area_name": self.work_area_name,
            "role_id": self.role_id,
            "role_name": self.role_name,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "preferred_name": self.preferred_name,
            "date_of_birth": self.date_of_birth,
            "address": self.address,
            "suburb": self.suburb,
            "state": self.state,
            "post_code": self.post_code,
            "personal_contact": self.personal_contact,
            "next_of_kin": self.next_of_kin.to_mongo().to_dict() if self.next_of_kin else None,
            "work_email": self.work_email,
            # SECURITY: password hash is NEVER included in serialization
            # "password": self.password,  # REMOVED - security vulnerability
            "employment_details": (
                self.employment_details.to_mongo().to_dict() if self.employment_details else None
            ),
            "leave_entitlements": dict(self.leave_entitlements or {}),
            "accrued_employment": dict(self.accrued_employment or {}),
            "security": self.security.to_mongo().to_dict() if self.security else None,
            "status": self.status,
            # `permissions` is mutated by the DAO via $addToSet/$pull; we don't declare the field
            # explicitly to keep schema lean. It's still stored in the document if present.
            "payments": [p.to_mongo().to_dict() for p in (self.payments or [])],
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "last_login": self.last_login,
            "deactivated_at": self.deactivated_at,
            "reactivated_at": self.reactivated_at,
        }
        if include_id:
            d["_id"] = str(self.id)
        return d

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "BusinessUser":
        payload = dict(payload or {})
        _id = payload.pop("_id", None)
        if _id is not None and not isinstance(_id, ObjectId):
            try:
                _id = ObjectId(_id)
            except Exception:
                _id = None
        return cls(id=_id, **payload)


__all__ = [
    "BusinessUser",
    "NextOfKin",
    "PayRateBU",
    "EmploymentDetails",
    "SecurityDetails",
    "PaymentEntry",
]


# ======================================================================
# Blueprint metadata for auto-registration
# ======================================================================
# These symbols allow your auto-discover/auto-register mechanism to pick up and
# register this module's models with the global ModelRegistry.
#
# The `register_models` helper is safe to call with either an `app` (to obtain the
# registry) or a direct `registry` instance. It registers only if the class exists.

AUTO_REGISTER = {
    "enabled": True,
    "module": __name__,
    "models": ["BusinessUser"],  # keep the list minimal; expand if you expose embedded types too
}


def register_models(app=None, registry=None) -> bool:
    """
    Register this module's models with the global ModelRegistry.

    Usage patterns:
        # Framework-driven (preferred)
        auto_register.import_and_register(...)  # calls register_models(app=current_app)

        # Manual
        from app.registries.models.models_registry import get_registry
        reg = get_registry(current_app)
        register_models(app=current_app, registry=reg)
    """
    try:
        if registry is None and app is not None:
            from app.registries.models.models_registry import get_registry
            registry = get_registry(app)

        if registry is None:
            # No-op if the registry isn't available yet
            return False

        # Register declared models
        for name in AUTO_REGISTER.get("models", []):
            cls = globals().get(name)
            if isinstance(cls, type):
                registry.register(name, cls)
        return True
    except Exception:
        # Fail closed (don't break startup); caller can inspect logs
        import logging

        logging.getLogger(__name__).exception("Failed to register business user models")
        return False
