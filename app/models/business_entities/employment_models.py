# -*- coding: utf-8 -*-
"""
Employment details models for business entities (MongoEngine version)

Migration Notes
--------------
- Replaces Pydantic BaseModel classes with MongoEngine EmbeddedDocuments while
  keeping public class names stable: EmploymentDetails, LeaveEntitlements,
  AccruedEmployment.
- Field constraints mirror the original schema (regex choices, non-negative
  numeric fields). Clean methods re-assert constraints defensively.
- Assumes `.base_models.PayRate` is a MongoEngine EmbeddedDocument with equivalent
  fields. Import path updated to `.base_models` to align with current layout.

Post-migration considerations
-----------------------------
- Consider `meta = {"strict": True}` once the rollout stabilizes.
- If you migrate values from existing documents, ensure numeric fields are present
  and non-negative; these are marked `required=True` to preserve original schema intent.
"""
from __future__ import annotations

from typing import Optional, Dict, Any
from datetime import datetime
import re

import mongoengine as me

from .base_models import PayRate  # EmbeddedDocument (currency, super, banking, etc.)


# ============================================================================
# Embedded Documents
# ============================================================================

class EmploymentDetails(me.EmbeddedDocument):
    """
    Employment details for an employee.

    Contains information about employment terms, hiring date,
    and compensation structure.
    """

    meta = {"strict": False}

    hired_date = me.DateTimeField(required=True)
    employment_type = me.StringField(
        required=True,
        regex=r"^(full time|part time|casual)$"
    )
    pay_type = me.StringField(
        required=True,
        regex=r"^(salary|hourly)$"
    )
    pay_rate = me.EmbeddedDocumentField(PayRate, required=True)
    termination_date = me.DateTimeField(required=False, null=True)
    termination_reason = me.StringField(required=False, null=True)

    def clean(self) -> None:
        # Defensive re-assertion of constraints (MongoEngine has already applied regex)
        if self.employment_type and not re.match(
            r"^(full time|part time|casual)$", self.employment_type
        ):
            raise me.ValidationError(
                "employment_type must be one of: full time, part time, casual"
            )
        if self.pay_type and not re.match(r"^(salary|hourly)$", self.pay_type):
            raise me.ValidationError("pay_type must be one of: salary, hourly")
        if self.termination_reason is not None and self.termination_reason == "":
            raise me.ValidationError("termination_reason, if provided, cannot be empty")


class LeaveEntitlements(me.EmbeddedDocument):
    """
    Leave entitlements for an employee.

    Tracks accrued and used leave across various leave types.
    All values non-negative; use hours as float to match existing utilities.
    """

    meta = {"strict": False}

    holiday_accrued = me.FloatField(required=True, min_value=0)
    holiday_taken = me.FloatField(required=True, min_value=0)
    sick_accrued = me.FloatField(required=True, min_value=0)
    sick_taken = me.FloatField(required=True, min_value=0)
    carers_accrued = me.FloatField(required=True, min_value=0)
    carers_taken = me.FloatField(required=True, min_value=0)
    bereavement_accrued = me.FloatField(required=True, min_value=0)
    bereavement_taken = me.FloatField(required=True, min_value=0)
    maternity_entitlement = me.FloatField(required=True, min_value=0)
    maternity_taken = me.FloatField(required=True, min_value=0)
    unpaid_leave_taken = me.FloatField(required=True, min_value=0)


class AccruedEmployment(me.EmbeddedDocument):
    """
    Accrued employment metrics.

    Tracks employment duration, tax, and salary information.
    """

    meta = {"strict": False}

    days_employed = me.IntField(required=True, min_value=0)
    unpaid_leave = me.FloatField(required=True, min_value=0)
    tax_withheld = me.FloatField(required=True, min_value=0)
    salary_ytd = me.FloatField(required=True, min_value=0)
    tax_withheld_ytd = me.FloatField(required=True, min_value=0)


# ============================================================================
# Registry Exports (for auto-discovery / auto-registration)
# ============================================================================

REGISTRY_NAMESPACE = "models.business_entities"

__registry_exports__: Dict[str, Any] = {
    "EmploymentDetails": EmploymentDetails,
    "LeaveEntitlements": LeaveEntitlements,
    "AccruedEmployment": AccruedEmployment,
}


def get_registry_exports() -> Dict[str, Any]:
    """Explicit export surface for the models registry."""
    return dict(__registry_exports__)


__all__ = [
    "EmploymentDetails",
    "LeaveEntitlements",
    "AccruedEmployment",
    "get_registry_exports",
    "REGISTRY_NAMESPACE",
]
