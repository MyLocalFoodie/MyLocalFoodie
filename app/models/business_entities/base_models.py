# ============================================================================
#         app/models/business_entities/base_models.py  (MongoEngine)
#   Embedded model primitives used across business_entities domain models
# ============================================================================
"""
models/business_entities/base.py (MongoEngine version)

Migration Notes
--------------
- Replaces Pydantic BaseModels with MongoEngine EmbeddedDocuments:
  ContactInfo, NextOfKin, SecurityStatus, PayRate.
- Keeps the original utility PyObjectId for compatibility with any legacy code
  that still serializes/deserializes ObjectIds as strings.
- SecurityStatus now includes BOTH the original security-clearance fields
  (has_clearance, clearance_level, last_check_date, next_check_date, status, notes)
  AND the account-security fields used by employees.py
  (password_history, last_password_change, failed_login_attempts, account_locked_until, mfa_enabled).
  This preserves behavior without breaking call sites.
- Field constraints (regex/lengths/min values) mirror the original definitions.
- meta.strict=False for a permissive rollout; you can tighten later.

Registry Notes
--------------
- This module is auto-discovered by the models registry.
- Provides REGISTRY_NAMESPACE, __registry_exports__, and get_registry_exports()
  to support stable, explicit exports for global access.

TODO
----
- Consider adding stricter formats (e.g., AU-specific phone validation) once
  end-to-end tests pass.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any, Union
from datetime import datetime
import logging
import re

from bson import ObjectId
import mongoengine as me

# ----------------------------------------------------------------------------
# Module metadata & logging
# ----------------------------------------------------------------------------
__version__ = "1.0.0"
logger = logging.getLogger(__name__)

# Registry metadata (used by app/registries/models/models_registry.py)
REGISTRY_NAMESPACE = "business_entities"  # concise, stable namespace for imports


# ----------------------------------------------------------------------------
# Compatibility helper (unchanged surface)
# ----------------------------------------------------------------------------
class PyObjectId(str):
    """Custom type for handling MongoDB ObjectIDs (legacy compatibility)."""

    @classmethod
    def __get_validators__(cls):
        # For legacy Pydantic code paths that might still import this type.
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not isinstance(v, (str, ObjectId)):
            raise TypeError("ObjectId required")

        if isinstance(v, str):
            if not ObjectId.is_valid(v):
                raise ValueError("Invalid ObjectId")
            return PyObjectId(v)

        return PyObjectId(str(v))

    def __repr__(self):
        return f"PyObjectId({super().__repr__()})"

    # Allow direct comparison with ObjectId
    def __eq__(self, other):
        if isinstance(other, (str, ObjectId, PyObjectId)):
            return str(self) == str(other)
        return False

    # Convert to ObjectId when needed
    def to_object_id(self):
        return ObjectId(self)


# ----------------------------------------------------------------------------
# Embedded Documents
# ----------------------------------------------------------------------------
_PHONE_RE = r"^\+?[1-9]\d{7,14}$"  # E.164-ish: min 8 to max 15 digits (no leading 0)


class ContactInfo(me.EmbeddedDocument):
    """Contact information for a person or entity"""

    meta = {"strict": False}

    phone = me.StringField(required=True, regex=_PHONE_RE)
    email = me.EmailField(required=True)
    address = me.StringField(required=False, null=True)

    def clean(self) -> None:
        # Defensive checks (MongoEngine regex already applied)
        if self.address is not None and self.address == "":
            raise me.ValidationError("address, if provided, cannot be empty")


class NextOfKin(me.EmbeddedDocument):
    """Next of kin information for emergency contacts"""

    meta = {"strict": False}

    name = me.StringField(required=True, min_length=1)
    relationship = me.StringField(required=True, min_length=1)
    contact = me.StringField(required=True, regex=_PHONE_RE)


class SecurityStatus(me.EmbeddedDocument):
    """
    Security status and clearance information + account security metadata.

    Combines original clearance fields with account-security fields used by employees.py.
    """

    meta = {"strict": False}

    # --- Original clearance/status fields ---
    has_clearance = me.BooleanField(default=False)
    clearance_level = me.StringField(required=False, null=True)
    last_check_date = me.DateTimeField(required=False, null=True)
    next_check_date = me.DateTimeField(required=False, null=True)
    status = me.StringField(default="inactive")
    notes = me.StringField(required=False, null=True)

    # --- Account security fields used by Employee model ---
    password_history = me.ListField(me.StringField(), default=list)  # list of bcrypt hashes
    last_password_change = me.DateTimeField(required=False, null=True)
    failed_login_attempts = me.IntField(min_value=0, default=0)
    account_locked_until = me.DateTimeField(required=False, null=True)
    mfa_enabled = me.BooleanField(default=False)

    def clean(self) -> None:
        # If provided, ensure non-empty strings where appropriate
        if self.clearance_level is not None and self.clearance_level == "":
            raise me.ValidationError("clearance_level, if provided, cannot be empty")
        if self.notes is not None and self.notes == "":
            raise me.ValidationError("notes, if provided, cannot be empty")
        if self.status is not None and self.status == "":
            raise me.ValidationError("status cannot be empty")


class PayRate(me.EmbeddedDocument):
    """Pay rate information for employees"""

    meta = {"strict": False}

    hourly_rate = me.FloatField(required=True, min_value=0)
    currency = me.StringField(default="AUD")
    last_updated = me.DateTimeField(default=datetime.utcnow)
    tax_threshold_claimed = me.BooleanField(default=True)
    tax_free_threshold = me.FloatField(default=18200.0)
    medicare_levy_exemption = me.BooleanField(default=False)

    # Superannuation details
    super_rate = me.FloatField(default=0.11, min_value=0)  # 11% super guarantee
    super_fund = me.StringField(required=False, null=True)
    super_member_number = me.StringField(required=False, null=True)

    # Banking details
    bank_name = me.StringField(required=False, null=True)
    bsb = me.StringField(required=False, regex=r"^\d{6}$", null=True)
    account_number = me.StringField(required=False, regex=r"^\d{6,10}$", null=True)
    account_name = me.StringField(required=False, null=True)

    def clean(self) -> None:
        # Defensive checks beyond regex/min values
        if self.currency and not re.match(r"^[A-Z]{3}$", self.currency):
            # Keep permissive default, but enforce ISO-like 3-letter codes if user overrides
            raise me.ValidationError("currency must be a 3-letter uppercase code (e.g., AUD)")
        if self.super_fund is not None and self.super_fund == "":
            raise me.ValidationError("super_fund, if provided, cannot be empty")
        if self.super_member_number is not None and self.super_member_number == "":
            raise me.ValidationError("super_member_number, if provided, cannot be empty")
        if self.bank_name is not None and self.bank_name == "":
            raise me.ValidationError("bank_name, if provided, cannot be empty")
        if self.account_name is not None and self.account_name == "":
            raise me.ValidationError("account_name, if provided, cannot be empty")


# ----------------------------------------------------------------------------
# Explicit exports for stability (used by models registry)
# ----------------------------------------------------------------------------
__all__ = [
    "PyObjectId",
    "ContactInfo",
    "NextOfKin",
    "SecurityStatus",
    "PayRate",
]

# For auto-registries that prefer a mapping
__registry_exports__ = {
    "PyObjectId": PyObjectId,
    "ContactInfo": ContactInfo,
    "NextOfKin": NextOfKin,
    "SecurityStatus": SecurityStatus,
    "PayRate": PayRate,
}


def get_registry_exports() -> Dict[str, Any]:
    """
    Accessor for registry exports. Kept as a function so registries can import
    lazily without executing module-level code beyond definitions.
    """
    return dict(__registry_exports__)
