# -*- coding: utf-8 -*-
"""
Venue Document with MongoEngine

Migration Notes
--------------
- Split from the original combined module: `WorkArea` + helpers live in
  `workAreas_models.py`. Import paths in this file are stable and local.
- Keeps ObjectId primary key (`_id`) and unique business key (`venue_id`).
- Validation mirrors original: regex checks on IDs, duplicate work-area
  prevention using canonical taxonomy keys from `workAreas_models.py`.
- Indexes are explicit and an opt-in verification helper is provided
  (read-only unless explicitly enabled).

Assumptions
-----------
- `.locations_models.VenueLocation` is a MongoEngine EmbeddedDocument.
- Connection initialization remains in your Flask app factory.
"""
from __future__ import annotations

logger = logging.getLogger(__name__)

import logging

import os
import re
from datetime import datetime
from typing import Iterable, Optional, Dict, Any

import mongoengine as me
from bson import ObjectId

from .locations_models import VenueLocation
from .workAreas_models import WorkArea, resolve_work_area_key


class Venue(me.Document):
    """
    Venue model representing a business location.
    """

    meta = {
        "collection": "venue",
        "strict": False,  # permissive for rollout; consider True after stabilization
        "indexes": [
            {"fields": ["venue_id"], "unique": True, "sparse": False},
            {"fields": ["venue_manager_id"], "sparse": False},
            {"fields": ["venue_name"], "sparse": False},
        ],
    }

    id = me.ObjectIdField(primary_key=True, default=ObjectId)

    venue_id = me.StringField(required=True, regex=r"^VEN-\d{4}-\d{2}$")
    venue_name = me.StringField(required=True, min_length=2, max_length=100)

    venue_manager_id = me.StringField(
        required=True, regex=r"^EMP-\d{4}-\d{4}-\d{6}$"
    )
    venue_manager_name = me.StringField(required=True, min_length=2, max_length=100)

    location = me.EmbeddedDocumentField(VenueLocation, required=False, null=True)

    workareas = me.ListField(
        me.EmbeddedDocumentField(WorkArea),
        required=True,
        min_length=1,
    )

    # Optional timestamps (non-breaking, useful for auditing)
    created_at = me.DateTimeField(default=datetime.utcnow)
    updated_at = me.DateTimeField(default=datetime.utcnow)

    # -----------------------
    # Validation (mirrors original semantics)
    # -----------------------
    def clean(self) -> None:
        if self.venue_id and not re.match(r"^VEN-\d{4}-\d{2}$", self.venue_id):
            raise me.ValidationError("Invalid venue ID format")

        if self.venue_manager_id and not re.match(
            r"^EMP-\d{4}-\d{4}-\d{6}$", self.venue_manager_id
        ):
            raise me.ValidationError("Invalid manager ID format")

        # Ensure no duplicate work areas (by canonical taxonomy category)
        canonical = []
        for wa in (self.workareas or []):
            ck = resolve_work_area_key(wa.work_area_name or "")
            if not ck:
                # Let WorkArea.clean raise its detailed message, but guard here too.
                raise me.ValidationError(
                    f"Unknown work area in venue: '{wa.work_area_name}'"
                )
            canonical.append(ck)

        if len(canonical) != len(set(canonical)):
            raise me.ValidationError(
                "Duplicate work areas are not allowed (by canonical category)"
            )

    def save(self, *args, **kwargs):
        self.updated_at = datetime.utcnow()
        if not self.created_at:
            self.created_at = datetime.utcnow()
        return super().save(*args, **kwargs)

    # -----------------------
    # Thin serialization helpers (stable shapes)
    # -----------------------
    def to_dict(self, include_id: bool = True) -> dict:
        data = {
            "venue_id": self.venue_id,
            "venue_name": self.venue_name,
            "venue_manager_id": self.venue_manager_id,
            "venue_manager_name": self.venue_manager_name,
            "location": (
                self.location.to_mongo().to_dict() if self.location is not None else None
            ),
            "workareas": [
                wa.to_mongo().to_dict() if hasattr(wa, "to_mongo") else dict(wa)
                for wa in (self.workareas or [])
            ],
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
        if include_id:
            data["_id"] = str(self.id) if self.id is not None else None
        return data

    @classmethod
    def from_dict(cls, payload: dict) -> "Venue":
        _id = payload.get("_id")
        if _id is not None and not isinstance(_id, ObjectId):
            try:
                _id = ObjectId(_id)
            except Exception:
                _id = None

        location = payload.get("location")
        workareas = payload.get("workareas") or []

        obj = cls(
            id=_id,
            venue_id=payload.get("venue_id"),
            venue_name=payload.get("venue_name"),
            venue_manager_id=payload.get("venue_manager_id"),
            venue_manager_name=payload.get("venue_manager_name"),
            location=location,
            workareas=workareas,
            created_at=payload.get("created_at") or datetime.utcnow(),
            updated_at=payload.get("updated_at") or datetime.utcnow(),
        )
        return obj

    # -----------------------
    # Lightweight PyMongo-like helpers
    # -----------------------
    @classmethod
    def find(cls, *q_objs, **query):
        return cls.objects(*q_objs, **query)

    @classmethod
    def find_one(cls, *q_objs, **query) -> Optional["Venue"]:
        return cls.objects(*q_objs, **query).first()

    @classmethod
    def aggregate(cls, pipeline: Iterable[dict]):
        return cls._get_collection().aggregate(list(pipeline))

    @classmethod
    def raw_collection(cls):
        return cls._get_collection()


# -----------------------
# Index verification helper (opt-in; read-only)
# -----------------------
def verify_venue_indexes(verbose: bool = False) -> dict:
    """
    Compare declared indexes vs actual indexes in MongoDB. Read-only.
    Enable with ENV `ENABLE_INDEX_CHECK=true` before calling.
    """
    if os.getenv("ENABLE_INDEX_CHECK", "false").lower() not in {"1", "true", "yes"}:
        if verbose:
            logger.info("[verify_venue_indexes] Skipped (ENABLE_INDEX_CHECK is not true).")
        return {
            "declared": [],
            "actual": {},
            "missing": [],
            "extra": [],
            "skipped": True,
        }

    coll = Venue._get_collection()
    actual = coll.index_information() or {}

    # Derive declared from MongoEngine meta
    declared_meta = Venue._meta.get("index_specs", []) or []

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
        logger.info("[verify_venue_indexes] Summary:", summary)

    return summary


# ============================================================================
# Registry Exports (for auto-discovery / auto-registration)
# ============================================================================

REGISTRY_NAMESPACE = "models.business_entities"

__registry_exports__: Dict[str, Any] = {
    "Venue": Venue,
}

def get_registry_exports() -> Dict[str, Any]:
    """Explicit export surface for the models registry."""
    return dict(__registry_exports__)


__all__ = [
    "Venue",
    "verify_venue_indexes",
    "REGISTRY_NAMESPACE",
    "get_registry_exports",
]
