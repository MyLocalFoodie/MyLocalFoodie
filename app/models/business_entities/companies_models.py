# -*- coding: utf-8 -*-
"""
Business entity and company models (MongoEngine, normalized venues via references)

Migration Notes
--------------
- Switched BusinessEntity.venues from embedded snapshots to references:
    venues: ListField(ReferenceField(Venue, reverse_delete_rule=me.PULL))
- Back-compat adapters:
    * from_dict(): accepts inline venue dicts, upserts Venue by venue_id, stores refs.
    * add_venue(): accepts dict | Venue | ObjectId | id-string; normalizes to Venue ref.
    * to_dict(): returns embedded venue dicts by dereferencing (calls Venue.to_dict()).
- Validation parity with original Pydantic models is preserved (ID formats, ACN normalization,
  admin_user_id prefix check, entity-type derivation and constraints).

Assumptions
-----------
- .locations_models.HeadOffice and VenueLocation are MongoEngine EmbeddedDocuments.
- .venues_models.Venue is a MongoEngine Document with:
    - unique index on venue_id
    - .to_dict(include_id=True) and .from_dict(payload) helpers.
"""
from __future__ import annotations

import os
import logging
from datetime import datetime
from typing import Iterable, List, Optional, Dict, Any, Set, Union

import mongoengine as me
from bson import ObjectId

# NOTE: Adjusted import module names to align with file names provided:
#   locations_models.py and venues_models.py
from .locations_models import HeadOffice, VenueLocation  # EmbeddedDocuments (VenueLocation referenced for type-only)
from .venues_models import Venue  # Referenced Document

logger = logging.getLogger(__name__)


# ----------------------------------------------------
# BusinessEntityType (embedded, unchanged surface)
# ----------------------------------------------------
class BusinessEntityType(me.EmbeddedDocument):
    """
    Type of business entity and its properties
    """
    meta = {"strict": False}

    entity_type = me.StringField(
        required=True, choices=("multi-venue", "multi-outlet", "single-venue")
    )
    outlet_count = me.IntField(required=False, min_value=1, null=True)
    venue_count = me.IntField(required=False, min_value=1, null=True)
    location_count = me.IntField(required=False, min_value=1, null=True)

    def clean(self) -> None:
        et = self.entity_type
        vc = self.venue_count
        lc = self.location_count

        if et == "multi-venue":
            if vc is not None and vc <= 1:
                raise me.ValidationError("Multi-venue entity must have more than one venue")
            if lc is not None and lc <= 1:
                raise me.ValidationError("Multi-venue entity must have more than one location")
        elif et == "multi-outlet":
            if vc is not None and vc <= 1:
                raise me.ValidationError("Multi-outlet entity must have more than one venue")
            if lc is not None and lc != 1:
                raise me.ValidationError("Multi-outlet entity must have exactly one location")
        elif et == "single-venue":
            if vc is not None and vc != 1:
                raise me.ValidationError("Single-venue entity must have exactly one venue")
            if lc is not None and lc != 1:
                raise me.ValidationError("Single-venue entity must have exactly one location")


# ----------------------------------------------------
# BusinessEntity (root document) — venues normalized
# ----------------------------------------------------
class BusinessEntity(me.Document):
    """
    Main business entity model representing a company in the system
    """

    meta = {
        "collection": "business_entity",
        "strict": False,  # consider True after rollout stabilizes
        "indexes": [
            {"fields": ["company_id"], "unique": True, "sparse": False},
            {"fields": ["company_name"], "sparse": False},
        ],
    }

    # Primary key
    id = me.ObjectIdField(primary_key=True, default=ObjectId)

    # Identity / admin
    company_id = me.StringField(required=True, regex=r"^CNY-\d{4}$")
    company_name = me.StringField(required=True, min_length=2, max_length=100)
    director_name = me.StringField(required=True, min_length=2, max_length=100)
    ACN = me.StringField(required=True, regex=r"^\d{3} \d{3} \d{3}$")
    admin_user_id = me.StringField(required=True, regex=r"^CNY-\d{4}-\d{4}$")

    # Structure
    entity_type = me.EmbeddedDocumentField(BusinessEntityType, required=False, null=True)
    head_office = me.EmbeddedDocumentField(HeadOffice, required=True)

    # ✅ Normalized references to Venue
    venues = me.ListField(
        me.ReferenceField(Venue, reverse_delete_rule=me.PULL),
        required=True,
        min_length=1,
    )

    # Timestamps
    created_at = me.DateTimeField(default=datetime.utcnow)
    updated_at = me.DateTimeField(default=datetime.utcnow)

    # -----------------------
    # Validation & derivation
    # -----------------------
    def clean(self) -> None:
        """
        Mirror original validators:
          - company_id format (regex on field)
          - ACN normalized to 'XXX XXX XXX'
          - admin_user_id prefix must match company_id
          - derive/update entity_type counts from venues
        """
        # ACN normalization and validation
        if self.ACN:
            clean_acn = self.ACN.replace(" ", "")
            if len(clean_acn) != 9 or not clean_acn.isdigit():
                raise me.ValidationError("ACN must be 9 digits (numbers only)")
            self.ACN = f"{clean_acn[:3]} {clean_acn[3:6]} {clean_acn[6:9]}"

        # Admin belongs to company (CNY-XXXX-YYYY must prefix-match company_id's XXXX)
        if self.company_id and self.admin_user_id:
            try:
                _, company_prefix = self.company_id.split("-", 1)
            except ValueError:
                company_prefix = ""
            if not self.admin_user_id.startswith(f"CNY-{company_prefix}"):
                raise me.ValidationError("Admin ID must belong to the company")

        # Derive entity type (or update counts) from current venues
        self._derive_or_update_entity_type()

        # Defensive min/max checks for names
        for field_name, min_len, max_len in (
            ("company_name", 2, 100),
            ("director_name", 2, 100),
        ):
            val = getattr(self, field_name, None)
            if val and not (min_len <= len(val) <= max_len):
                raise me.ValidationError(f"{field_name} must be {min_len}..{max_len} chars")

    def save(self, *args, **kwargs):
        self.updated_at = datetime.utcnow()
        return super().save(*args, **kwargs)

    # -----------------------
    # Public methods (preserve API)
    # -----------------------
    def add_venue(self, venue: Union[Dict[str, Any], Venue, ObjectId, str]) -> None:
        """
        Add a venue with validation (parity with original).

        Accepts:
          - dict: upserts Venue by venue_id and links the reference
          - Venue: links directly
          - ObjectId / hex string: resolves and links

        Validates:
          - Venue ID uniqueness within this entity
          - Entity type constraints
          - For multi-outlet, all venues share the same location
        """
        v_doc = self._coerce_venue_ref(venue)

        if any(v.id == v_doc.id for v in (self.venues or [])):
            raise ValueError("Venue is already linked to this entity")

        # If entity_type already set, enforce constraints
        if self.entity_type and self.entity_type.entity_type == "single-venue":
            if len(self.venues or []) >= 1:
                raise ValueError("Cannot add multiple venues to a single-venue entity")

        if self.entity_type and self.entity_type.entity_type == "multi-outlet":
            if len(self.venues or []) > 0:
                existing = self.venues[0]
                if not self._same_location(existing, v_doc):
                    raise ValueError(
                        "All venues in a multi-outlet entity must share the same location"
                    )

        self.venues.append(v_doc)
        self.updated_at = datetime.utcnow()
        self._update_entity_type()

    # -----------------------
    # Internal helpers (normalization & derivation)
    # -----------------------
    @staticmethod
    def _same_location(v1: Venue, v2: Venue) -> bool:
        """
        Compare venue locations; prefer location_id when present, else compare
        the serialized address block to avoid false positives.
        """
        loc1 = v1.location
        loc2 = v2.location
        if not loc1 and not loc2:
            return True
        if bool(loc1) != bool(loc2):
            return False

        # Both present
        id1 = getattr(loc1, "location_id", None)
        id2 = getattr(loc2, "location_id", None)
        if id1 and id2:
            return id1 == id2

        # Fallback: compare dict shapes
        d1 = loc1.to_mongo().to_dict()
        d2 = loc2.to_mongo().to_dict()
        return d1 == d2

    def _derive_or_update_entity_type(self) -> None:
        venues = list(self.venues or [])
        venue_count = len(venues)

        # Count unique locations (by location_id when present, else by venue_id)
        unique_locations: Set[str] = set()
        for v in venues:
            loc = getattr(v, "location", None)
            loc_id = getattr(loc, "location_id", None) if loc else None
            unique_locations.add(loc_id or getattr(v, "venue_id", None) or str(v.id))
        location_count = len(unique_locations)

        if not self.entity_type:
            entity_type_value = self._classify_entity(venue_count, location_count)
            self.entity_type = BusinessEntityType(
                entity_type=entity_type_value,
                venue_count=venue_count,
                location_count=location_count,
            )
        else:
            # Update counts but preserve the provided type
            self.entity_type.venue_count = venue_count
            self.entity_type.location_count = location_count
            # Validate counts against chosen type
            self.entity_type.clean()

    def _update_entity_type(self) -> None:
        venues = list(self.venues or [])
        venue_count = len(venues)

        unique_locations: Set[str] = set()
        for v in venues:
            loc = getattr(v, "location", None)
            loc_id = getattr(loc, "location_id", None) if loc else None
            unique_locations.add(loc_id or getattr(v, "venue_id", None) or str(v.id))
        location_count = len(unique_locations)

        entity_type_value = self._classify_entity(venue_count, location_count)
        self.entity_type = BusinessEntityType(
            entity_type=entity_type_value,
            venue_count=venue_count,
            location_count=location_count,
        )

    @staticmethod
    def _classify_entity(venue_count: int, location_count: int) -> str:
        if venue_count > 1 and location_count > 1:
            return "multi-venue"
        if venue_count > 1 and location_count == 1:
            return "multi-outlet"
        return "single-venue"

    @staticmethod
    def _coerce_venue_ref(v: Union[Dict[str, Any], Venue, ObjectId, str]) -> Venue:
        """
        Normalize various inputs to a persisted Venue document (returning the doc).
        - dict: upsert by venue_id (required), update fields, save
        - Venue: ensure saved
        - ObjectId / str: fetch
        """
        if isinstance(v, Venue):
            if not v.id:
                v.save()
            return v

        if isinstance(v, ObjectId):
            doc = Venue.objects(id=v).first()
            if not doc:
                raise ValueError(f"Venue with id {v} not found")
            return doc

        if isinstance(v, str):
            try:
                oid = ObjectId(v)
            except Exception as exc:
                raise ValueError(f"Invalid venue id string: {v}") from exc
            doc = Venue.objects(id=oid).first()
            if not doc:
                raise ValueError(f"Venue with id {v} not found")
            return doc

        if isinstance(v, dict):
            venue_id = v.get("venue_id")
            if not venue_id:
                raise ValueError("venue_id is required to upsert a Venue from dict")

            existing = Venue.objects(venue_id=venue_id).first()
            if existing:
                # Minimal-diff field updates
                for key in [
                    "venue_name",
                    "venue_manager_id",
                    "venue_manager_name",
                    "location",
                    "workareas",
                ]:
                    if key in v:
                        setattr(existing, key, v[key])
                existing.save()
                return existing
            else:
                doc = Venue.from_dict(v)
                doc.save()
                return doc

        raise TypeError("Unsupported venue input type")

    # -----------------------
    # Serialization helpers (stable shapes)
    # -----------------------
    def to_dict(self, include_id: bool = True, deref: bool = True) -> Dict[str, Any]:
        """
        Return a dict compatible with the original schema.
        If deref=True (default), `venues` are returned as embedded dicts by
        dereferencing the Venue documents and calling Venue.to_dict().
        """
        data = {
            "company_id": self.company_id,
            "company_name": self.company_name,
            "director_name": self.director_name,
            "ACN": self.ACN,
            "admin_user_id": self.admin_user_id,
            "entity_type": (
                self.entity_type.to_mongo().to_dict() if self.entity_type is not None else None
            ),
            "head_office": (
                self.head_office.to_mongo().to_dict() if self.head_office is not None else None
            ),
            "venues": (
                [
                    v.to_dict(include_id=True) if hasattr(v, "to_dict") else {"_id": str(v.id)}
                    for v in (self.venues or [])
                ]
                if deref
                else [str(v.id) for v in (self.venues or [])]
            ),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
        if include_id:
            data["_id"] = str(self.id) if self.id is not None else None
        return data

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "BusinessEntity":
        """
        Construct a BusinessEntity from a dict.
        Accepts inline `venues` payloads (dicts), Venue docs, ObjectIds, or id strings.
        """
        payload = dict(payload or {})
        _id = payload.pop("_id", None)
        if _id is not None and not isinstance(_id, ObjectId):
            try:
                _id = ObjectId(_id)
            except Exception:
                _id = None

        venues_in = payload.pop("venues", [])
        instance = cls(
            id=_id,
            company_id=payload.get("company_id"),
            company_name=payload.get("company_name"),
            director_name=payload.get("director_name"),
            ACN=payload.get("ACN"),
            admin_user_id=payload.get("admin_user_id"),
            entity_type=payload.get("entity_type"),
            head_office=payload.get("head_office"),
            created_at=payload.get("created_at") or datetime.utcnow(),
            updated_at=payload.get("updated_at") or datetime.utcnow(),
        )

        # Normalize and attach venue references
        venue_docs: List[Venue] = []
        for v in venues_in:
            venue_docs.append(cls._coerce_venue_ref(v))
        instance.venues = venue_docs

        return instance

    # -----------------------
    # PyMongo-like helpers
    # -----------------------
    @classmethod
    def find(cls, *q_objs, **query):
        return cls.objects(*q_objs, **query)

    @classmethod
    def find_one(cls, *q_objs, **query) -> Optional["BusinessEntity"]:
        return cls.objects(*q_objs, **query).first()

    @classmethod
    def aggregate(cls, pipeline: Iterable[dict]):
        return cls._get_collection().aggregate(list(pipeline))

    @classmethod
    def raw_collection(cls):
        return cls._get_collection()


# ----------------------------------------------------
# Index verification helper (opt-in; read-only)
# ----------------------------------------------------
def verify_business_entity_indexes(verbose: bool = False) -> dict:
    """
    Compare declared indexes vs actual indexes in MongoDB. Read-only.
    Enable with ENV `ENABLE_INDEX_CHECK=true` before calling.
    """
    if os.getenv("ENABLE_INDEX_CHECK", "false").lower() not in {"1", "true", "yes"}:
        if verbose:
            logger.info("[verify_business_entity_indexes] Skipped (ENABLE_INDEX_CHECK is not true).")
        return {
            "declared": [],
            "actual": {},
            "missing": [],
            "extra": [],
            "skipped": True,
        }

    coll = BusinessEntity._get_collection()
    actual = coll.index_information() or {}

    declared_meta = BusinessEntity._meta.get("index_specs", []) or []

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

    actual_map = {name: list(_actual_fields(meta)) for name, meta in actual.items()}
    actual_sets = set(tuple(v) for v in actual_map.values())
    declared_sets = set(declared)

    missing = [list(fields) for fields in declared if fields not in actual_sets]
    extra = [list(fields) for fields in actual_sets if fields not in declared_sets]

    summary = {
        "declared": [list(f) for f in declared],
        "actual": actual_map,
        "missing": missing,
        "extra": extra,
        "skipped": False,
    }

    if verbose:
        logger.info("[verify_business_entity_indexes] Summary: %s", summary)

    return summary


# ----------------------------------------------------
# Registry exports (for auto-discovery)
# ----------------------------------------------------
REGISTRY_NAMESPACE = "models.business_entities"

__registry_exports__ = {
    # Classes
    "BusinessEntityType": BusinessEntityType,
    "BusinessEntity": BusinessEntity,
    # Helpers
    "verify_business_entity_indexes": verify_business_entity_indexes,
}


def get_registry_exports() -> Dict[str, Any]:
    """
    Explicit export surface for the models registry.
    """
    return dict(__registry_exports__)


__all__ = ["BusinessEntityType", "BusinessEntity", "verify_business_entity_indexes"]
