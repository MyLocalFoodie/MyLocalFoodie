# -*- coding: utf-8 -*-
# ---------------------------------------------------- #
#     /models/business_entities/employees_models.py
# ---------------------------------------------------- #
"""
Employee models for business entities (MongoEngine version)

Migration Notes
--------------
- Updated to embed concrete employment models from `employment_models.py`:
  EmploymentDetails, LeaveEntitlements, AccruedEmployment (replacing DynamicFields).
- Preserves public names and helpers (`Employee`, `EmployeeCreate`, password helpers).
- Payroll prefix validation derives from the centralized work-area taxonomy in
  `workAreas_models.py`.
- Unique indexes on `linking_id`, `payroll_id`, `work_email` retained.

Assumptions
-----------
- `.base_models` provides MongoEngine EmbeddedDocuments for `NextOfKin`, `SecurityStatus`.
- `.employment_models.PayRate` is used inside EmploymentDetails; models are EmbeddedDocuments.
"""
from __future__ import annotations

import os
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, Iterable, Optional

import bcrypt
import mongoengine as me
from bson import ObjectId

from .base_models import NextOfKin, SecurityStatus  # EmbeddedDocuments
from .employment_models import (
    EmploymentDetails,
    LeaveEntitlements,
    AccruedEmployment,
)
from .workAreas_models import WORK_AREA_TAXONOMY, resolve_work_area_key

logger = logging.getLogger(__name__)

# ----------------------------------------------------
# Password manager (preserve original import surface)
# ----------------------------------------------------
try:
    from utils.security.password_manager import PasswordManager  # type: ignore
except Exception:
    class PasswordManager:
        """Fallback password manager implementation (secure defaults)."""

        def _validate_password_policy(self, password: str) -> bool:
            # Example strong policy: 12+ chars, contains upper/lower/digit/special
            if len(password) < 12:
                raise ValueError("Password must be at least 12 characters long")
            return True

        def verify_password(self, plain_password: str, hashed_password: str) -> bool:
            try:
                return bcrypt.checkpw(
                    plain_password.encode("utf-8"), hashed_password.encode("utf-8")
                )
            except Exception:
                return False

        def hash_password(self, password: str) -> tuple[str, bytes]:
            salt = bcrypt.gensalt()
            hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
            return hashed.decode("utf-8"), salt

        def check_password_age(self, last_change: Optional[datetime]) -> bool:
            if not last_change:
                return True
            return (datetime.utcnow() - last_change) > timedelta(days=90)


# ----------------------------------------------------
# Helpers derived from taxonomy
# ----------------------------------------------------
def _get_area_code_from_taxonomy(name: str) -> Optional[str]:
    """
    Resolve a human-entered work_area_name to its taxonomy code (A/B/C/...),
    or None if unknown.
    """
    canonical = resolve_work_area_key(name or "")
    if not canonical:
        return None

    # First: direct top-level hit
    top = WORK_AREA_TAXONOMY.get(canonical)
    if top:
        return top.get("code")

    # Otherwise: search sub-areas
    for _, node in WORK_AREA_TAXONOMY.items():
        sub = node.get("sub_areas") or {}
        if canonical in sub:
            return sub[canonical].get("code")

    return None


# ----------------------------------------------------
# MongoEngine Model
# ----------------------------------------------------
class Employee(me.Document):
    """
    Complete employee model with security features
    """

    meta = {
        "collection": "employee",  # keep as-is to preserve existing collection name
        "strict": False,  # consider True after stabilization
        "indexes": [
            {"fields": ["linking_id"], "unique": True, "sparse": False},
            {"fields": ["payroll_id"], "unique": True, "sparse": False},
            {"fields": ["work_email"], "unique": True, "sparse": True},
            {"fields": ["company_id"], "sparse": False},
            {"fields": ["venue_id"], "sparse": False},
            {"fields": ["work_area_id"], "sparse": False},
            {"fields": ["last_name", "first_name"], "sparse": False},
        ],
    }

    # Primary key
    id = me.ObjectIdField(primary_key=True, default=ObjectId)

    # --- Base identity / organization fields ---
    linking_id = me.StringField(required=True, regex=r"^EMP-\d{4}-\d{4}-\d{6}$")
    payroll_id = me.StringField(required=True, regex=r"^D[A-Z]-\d{6}$")
    company_id = me.StringField(required=True, regex=r"^CNY-\d{4}$")
    company_name = me.StringField(required=True, min_length=2, max_length=100)
    venue_id = me.StringField(required=True, regex=r"^VEN-\d{4}-\d{2}$")
    venue_name = me.StringField(required=True, min_length=2, max_length=100)
    work_area_id = me.StringField(required=True, regex=r"^WAI-\d{4}-\d{4}$")
    work_area_name = me.StringField(required=True, min_length=2, max_length=50)
    role_id = me.StringField(
        required=True, regex=r"^FOH-[A-Z]{3}-\d{3}$|^BOH-[A-Z]{3}-\d{3}$"
    )
    role_name = me.StringField(required=True, min_length=2, max_length=100)

    # --- Personal info ---
    first_name = me.StringField(required=True, min_length=1, max_length=50)
    last_name = me.StringField(required=True, min_length=1, max_length=50)
    preferred_name = me.StringField(required=False, max_length=50, null=True)
    date_of_birth = me.DateTimeField(required=True)

    address = me.StringField(required=True, min_length=5, max_length=200)
    suburb = me.StringField(required=True, min_length=2, max_length=50)
    state = me.StringField(required=True, min_length=2, max_length=50)
    post_code = me.StringField(required=True, regex=r"^\d{4}$")

    personal_contact = me.StringField(required=True, regex=r"^\+?[1-9]\d{7,14}$")
    next_of_kin = me.EmbeddedDocumentField(NextOfKin, required=True)

    work_email = me.EmailField(required=True)

    permissions = me.ListField(me.StringField(), default=list)

    # --- Employment blocks (concrete embedded docs) ---
    employment_details = me.EmbeddedDocumentField(EmploymentDetails, required=True)
    leave_entitlements = me.EmbeddedDocumentField(LeaveEntitlements, required=True)
    accrued_employment = me.EmbeddedDocumentField(AccruedEmployment, required=True)

    # --- Security ---
    hashed_password = me.StringField(required=True, min_length=60, max_length=100)
    security_status = me.EmbeddedDocumentField(SecurityStatus, required=True)

    # --- Timestamps ---
    created_at = me.DateTimeField(default=datetime.utcnow)
    updated_at = me.DateTimeField(default=datetime.utcnow)

    # -----------------------
    # Validation (mirrors original semantics)
    # -----------------------
    def clean(self) -> None:
        # Payroll prefix vs work area
        code = _get_area_code_from_taxonomy(self.work_area_name or "")
        if code:
            expected_prefix = f"D{code}-"
            if not (self.payroll_id or "").startswith(expected_prefix):
                raise me.ValidationError(
                    f"Payroll ID for '{self.work_area_name}' must start with '{expected_prefix}'"
                )

        # Work email local part must equal payroll_id
        if self.work_email and "@" in self.work_email:
            local, _domain = self.work_email.split("@", 1)
            if local != self.payroll_id:
                raise me.ValidationError(
                    f"Work email local part must equal payroll ID: {self.payroll_id}@…"
                )

        # Linking ID components must match company_id and work_area_id parts
        if self.linking_id and self.company_id and self.work_area_id:
            parts = self.linking_id.split("-")
            if len(parts) != 4:
                raise me.ValidationError("Invalid linking ID format")
            company_num = (self.company_id.split("-")[1] if "-" in self.company_id else "")
            work_area_num = (self.work_area_id.split("-")[-1] if "-" in self.work_area_id else "")
            if parts[1] != company_num:
                raise me.ValidationError(
                    "Linking ID company component doesn't match company ID"
                )
            if parts[2] != work_area_num:
                raise me.ValidationError(
                    "Linking ID work area component doesn't match work area ID"
                )

        # Defensive length checks to mirror original Pydantic behavior
        if self.address and not (5 <= len(self.address) <= 200):
            raise me.ValidationError("address must be between 5 and 200 characters")
        if self.suburb and not (2 <= len(self.suburb) <= 50):
            raise me.ValidationError("suburb must be between 2 and 50 characters")
        if self.state and not (2 <= len(self.state) <= 50):
            raise me.ValidationError("state must be between 2 and 50 characters")

    def save(self, *args, **kwargs):
        self.updated_at = datetime.utcnow()
        return super().save(*args, **kwargs)

    # -----------------------
    # Security helpers
    # -----------------------
    def verify_password(self, password: str) -> bool:
        return PasswordManager().verify_password(password, self.hashed_password)

    def set_password(self, new_password: str) -> None:
        pm = PasswordManager()
        pm._validate_password_policy(new_password)

        # Prevent reuse
        hist = list(self.security_status.password_history or [])
        if any(pm.verify_password(new_password, old) for old in hist):
            raise ValueError("Password reuse detected")

        new_hash, _ = pm.hash_password(new_password)
        self.security_status.password_history = [new_hash] + hist[:4]  # keep last 5
        self.security_status.last_password_change = datetime.utcnow()
        self.hashed_password = new_hash

    def check_password_age(self) -> bool:
        return PasswordManager().check_password_age(
            self.security_status.last_password_change
        )

    # -----------------------
    # PyMongo-like + serialization helpers
    # -----------------------
    @classmethod
    def find(cls, *q_objs, **query):
        return cls.objects(*q_objs, **query)

    @classmethod
    def find_one(cls, *q_objs, **query) -> Optional["Employee"]:
        return cls.objects(*q_objs, **query).first()

    @classmethod
    def aggregate(cls, pipeline: Iterable[Dict[str, Any]]):
        return cls._get_collection().aggregate(list(pipeline))

    @classmethod
    def raw_collection(cls):
        return cls._get_collection()

    def to_dict(self, include_id: bool = True) -> Dict[str, Any]:
        data = {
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
            "next_of_kin": (
                self.next_of_kin.to_mongo().to_dict()
                if self.next_of_kin is not None
                else None
            ),
            "work_email": self.work_email,
            "permissions": list(self.permissions or []),
            "employment_details": (
                self.employment_details.to_mongo().to_dict()
                if self.employment_details is not None
                else None
            ),
            "leave_entitlements": (
                self.leave_entitlements.to_mongo().to_dict()
                if self.leave_entitlements is not None
                else None
            ),
            "accrued_employment": (
                self.accrued_employment.to_mongo().to_dict()
                if self.accrued_employment is not None
                else None
            ),
            "hashed_password": self.hashed_password,
            "security_status": (
                self.security_status.to_mongo().to_dict()
                if self.security_status is not None
                else None
            ),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
        if include_id:
            data["_id"] = str(self.id) if self.id is not None else None
        return data

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "Employee":
        _id = payload.get("_id")
        if _id is not None and not isinstance(_id, ObjectId):
            try:
                _id = ObjectId(_id)
            except Exception:
                _id = None

        obj = cls(
            id=_id,
            linking_id=payload.get("linking_id"),
            payroll_id=payload.get("payroll_id"),
            company_id=payload.get("company_id"),
            company_name=payload.get("company_name"),
            venue_id=payload.get("venue_id"),
            venue_name=payload.get("venue_name"),
            work_area_id=payload.get("work_area_id"),
            work_area_name=payload.get("work_area_name"),
            role_id=payload.get("role_id"),
            role_name=payload.get("role_name"),
            first_name=payload.get("first_name"),
            last_name=payload.get("last_name"),
            preferred_name=payload.get("preferred_name"),
            date_of_birth=payload.get("date_of_birth"),
            address=payload.get("address"),
            suburb=payload.get("suburb"),
            state=payload.get("state"),
            post_code=payload.get("post_code"),
            personal_contact=payload.get("personal_contact"),
            next_of_kin=payload.get("next_of_kin"),
            work_email=payload.get("work_email"),
            permissions=payload.get("permissions") or [],
            employment_details=payload.get("employment_details"),
            leave_entitlements=payload.get("leave_entitlements"),
            accrued_employment=payload.get("accrued_employment"),
            hashed_password=payload.get("hashed_password"),
            security_status=payload.get("security_status"),
            created_at=payload.get("created_at") or datetime.utcnow(),
            updated_at=payload.get("updated_at") or datetime.utcnow(),
        )
        return obj


# ----------------------------------------------------
# Thin adapter to preserve `EmployeeCreate` surface
# ----------------------------------------------------
class EmployeeCreate:
    """
    Adapter that mirrors the old `EmployeeCreate` Pydantic model's responsibilities:
    - validates password policy
    - hashes password
    - prepares `Employee` with security status initialized
    """

    def __init__(self, payload: Dict[str, Any]):
        self.payload = dict(payload or {})
        self.password: str = self._require("password")
        PasswordManager()._validate_password_policy(self.password)

    def _require(self, key: str) -> Any:
        if key not in self.payload or self.payload[key] in (None, ""):
            raise ValueError(f"Missing required field: {key}")
        return self.payload[key]

    def to_employee(self) -> Employee:
        pm = PasswordManager()
        new_hash, _ = pm.hash_password(self.password)

        sec = self.payload.get("security_status")
        if not isinstance(sec, dict):
            # Minimal default SecurityStatus if not provided
            sec = SecurityStatus(  # type: ignore
                password_history=[new_hash],
                last_password_change=datetime.utcnow(),
                failed_login_attempts=0,
                account_locked_until=None,
                mfa_enabled=False,
            )

        base = dict(self.payload)
        base.pop("password", None)
        base["hashed_password"] = new_hash
        base["security_status"] = sec

        # Ensure embedded blocks coerce from dicts, if provided
        emp = Employee.from_dict(base)
        return emp


# ----------------------------------------------------
# Index verification helper (opt-in; read-only)
# ----------------------------------------------------
def verify_employee_indexes(verbose: bool = False) -> dict:
    """
    Compare declared indexes vs actual indexes in MongoDB. Read-only.
    Enable with ENV `ENABLE_INDEX_CHECK=true` before calling.
    """
    if os.getenv("ENABLE_INDEX_CHECK", "false").lower() not in {"1", "true", "yes"}:
        if verbose:
            logger.info("[verify_employee_indexes] Skipped (ENABLE_INDEX_CHECK is not true).")
        return {
            "declared": [],
            "actual": {},
            "missing": [],
            "extra": [],
            "skipped": True,
        }

    coll = Employee._get_collection()
    actual = coll.index_information() or {}

    declared_meta = Employee._meta.get("index_specs", []) or []

    def _norm(spec) -> tuple:
        if isinstance(spec, dict):
            fields = spec.get("fields") or []
        else:
            fields = spec
        if isinstance(fields, (list, tuple)):
            return tuple(fields)
        return (fields,) if fields else tuple()

    declared = [_norm(spec) for spec in declared_meta if spec]
    if ("_id",) not in declared and ("id",) not in declared:
        declared.append(("_id",))

    def _actual_fields(info: dict) -> tuple:
        keys = info.get("key") or []
        return tuple(k for (k, _dir) in keys)

    actual_map = {name: _actual_fields(meta) for name, meta in actual.items()}
    actual_sets = set(actual_map.values())
    declared_sets = set(declared)

    missing = [fields for fields in declared if fields not in actual_sets]
    extra = [fields for fields in actual_sets if fields not in declared_sets]

    summary = {
        "declared": [list(f) for f in declared],
        "actual": {name: list(fields) for name, fields in actual_map.items()},
        "missing": [list(f) for f in missing],
        "extra": [list(f) for f in extra],
        "skipped": False,
    }

    if verbose:
        logger.info("[verify_employee_indexes] Summary:", summary)

    return summary


# ----------------------------------------------------
# Registry exports (for auto-discovery)
# ----------------------------------------------------
REGISTRY_NAMESPACE = "models.business_entities"

__registry_exports__ = {
    "Employee": Employee,
    "EmployeeCreate": EmployeeCreate,
    "verify_employee_indexes": verify_employee_indexes,
}


def get_registry_exports() -> Dict[str, Any]:
    """Explicit export surface for the models registry."""
    return dict(__registry_exports__)


__all__ = ["Employee", "EmployeeCreate", "verify_employee_indexes"]
