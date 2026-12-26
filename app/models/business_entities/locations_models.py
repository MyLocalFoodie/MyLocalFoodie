# -*- coding: utf-8 -*-
# ----------------------------------------------------
#      models/business_entities/locations_models.py
# ----------------------------------------------------
"""
Location and address models for business entities (MongoEngine version)

Migration Notes
--------------
- Replaces Pydantic BaseModel classes with MongoEngine (Embedded)Documents while
  keeping public class names stable: Address, HeadOffice, VenueLocation.
- Field constraints mirror the original (min_length/max_length and regex).
- `ContactInfo` is imported from `.base_models` and is a MongoEngine
  EmbeddedDocument with equivalent fields (phone, email, address).
- No uniqueness/indexes enforced here for conservatism; add later if needed.
- `meta={'strict': False}` is used initially for a permissive rollout.

Post-migration hardening
------------------------
- If `location_id` must be unique when present, add a sparse unique index at the
  collection that embeds `VenueLocation` or normalize locations to a collection.
- Once stabilized, consider `strict=True` and tighter validation logic.
"""
from __future__ import annotations

import re
import mongoengine as me
from typing import Dict, Any

from .base_models import ContactInfo  # EmbeddedDocument (phone/email/address)


# ============================================================================
# Embedded Documents
# ============================================================================

class Address(me.EmbeddedDocument):
    """
    Base address model with standard Australian address fields.
    """

    meta = {"strict": False, "allow_inheritance": True}

    address = me.StringField(required=True, min_length=5, max_length=200)
    suburb = me.StringField(required=True, min_length=2, max_length=50)
    state = me.StringField(required=True, min_length=2, max_length=50)
    post_code = me.StringField(required=True, regex=r"^\d{4}$")

    def clean(self) -> None:
        # Mirror original length/regex validations explicitly to match behavior.
        if self.address and not (5 <= len(self.address) <= 200):
            raise me.ValidationError("address must be between 5 and 200 characters")
        if self.suburb and not (2 <= len(self.suburb) <= 50):
            raise me.ValidationError("suburb must be between 2 and 50 characters")
        if self.state and not (2 <= len(self.state) <= 50):
            raise me.ValidationError("state must be between 2 and 50 characters")
        if self.post_code and not re.match(r"^\d{4}$", self.post_code):
            raise me.ValidationError("post_code must be a 4-digit Australian postcode")


class HeadOffice(Address):
    """
    Head office location for a business entity.

    Extends the base address model with contact information.
    """

    # Embedded contact details
    contact = me.EmbeddedDocumentField(ContactInfo, required=True)
    # Address.clean() validates core fields; no extra clean() required.


class VenueLocation(Address):
    """
    Physical location for a venue.

    A venue location represents a physical address where one or more venues
    can be situated. Important for multi-outlet entities where multiple venues
    share the same location.
    """

    location_id = me.StringField(required=False, regex=r"^LOC-\d{4}-\d{2}$")
    location_name = me.StringField(required=False, min_length=2, max_length=100)

    def clean(self) -> None:
        # Run base validations first
        super().clean()

        if self.location_id and not re.match(r"^LOC-\d{4}-\d{2}$", self.location_id):
            raise me.ValidationError("Invalid location_id format (expected LOC-0000-00)")
        if self.location_name and not (2 <= len(self.location_name) <= 100):
            raise me.ValidationError("location_name must be between 2 and 100 characters")


# ============================================================================
# Registry Exports (for auto-discovery / auto-registration)
# ============================================================================

REGISTRY_NAMESPACE = "models.business_entities"

__registry_exports__: Dict[str, Any] = {
    "Address": Address,
    "HeadOffice": HeadOffice,
    "VenueLocation": VenueLocation,
}


def get_registry_exports() -> Dict[str, Any]:
    """Explicit export surface for the models registry."""
    return dict(__registry_exports__)


# Helpful explicit exports to preserve import surfaces like:
# from models.business_entities.locations_models import Address, HeadOffice, VenueLocation
__all__ = [
    "Address",
    "HeadOffice",
    "VenueLocation",
    "REGISTRY_NAMESPACE",
    "get_registry_exports",
]
