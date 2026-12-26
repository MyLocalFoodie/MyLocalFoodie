# -*- coding: utf-8 -*-
"""
Work Areas (Embedded)Document and taxonomy helpers (MongoEngine)

Migration Notes
--------------
- Contains the work-area taxonomy and validation for `WorkArea`.
- Exposes `resolve_work_area_key()` so other modules (e.g., `venues_models.py`)
  can de-duplicate by canonical category without altering stored values.
- Validation accepts flexible inputs ("Front Office", "front_office",
  "Front Office & Reception") and checks against the configured taxonomy.
- Kept permissive `meta = {"strict": False}` for initial rollout; tighten later.

Assumptions
-----------
- This module defines only embedded docs and helpers—no connection init here.
"""
from __future__ import annotations

import re
from typing import Dict, Optional, Set, Tuple, Any

import mongoengine as me

# --------------------------------------------------------------------------------------
# Work Area Taxonomy (canonical snake_case keys)
# --------------------------------------------------------------------------------------
WORK_AREA_TAXONOMY: Dict[str, Dict] = {
    "administration": {
        "code": "A",
        "label": "Administration",
        "sub_areas": {
            "front_office": {"code": "A", "label": "Front Office & Reception"},
            "back_office": {"code": "A", "label": "Back Office"},
            "finance": {"code": "A", "label": "Finance & Accounting"},
        },
    },
    "human_resources": {"code": "H", "label": "Human Resources"},
    "information_technology": {"code": "T", "label": "Information Technology"},
    "operations": {
        "code": "O",
        "label": "Operations",
        "sub_areas": {
            "executive_management": {"code": "O", "label": "Executive Leadership"},
        },
    },
    "guest_services": {"code": "G", "label": "Guest Services"},
    "housekeeping": {"code": "C", "label": "Housekeeping"},
    "laundry": {"code": "L", "label": "Laundry"},
    "kitchen": {"code": "K", "label": "Kitchen"},
    "food_beverage": {"code": "F", "label": "Food & Beverage Service"},
    "restaurant": {"code": "R", "label": "Restaurant"},
    "bar": {"code": "B", "label": "Bar"},
    "banquets_events": {"code": "E", "label": "Banquets & Events"},
    "maintenance": {"code": "M", "label": "Maintenance & Engineering"},
    "security": {"code": "S", "label": "Security"},
}


def _norm_key(s: str) -> str:
    """
    Normalize a human-entered work area string to a canonical snake_case key:
    - Lowercase
    - Strip leading/trailing whitespace
    - Replace &, / with " and "
    - Replace hyphens/whitespace with underscores
    - Collapse multiple underscores
    """
    x = s.strip().lower()
    x = re.sub(r"[&/]", " and ", x)
    x = re.sub(r"[-\s]+", "_", x)
    x = re.sub(r"_+", "_", x)
    return x


def _taxonomy_keys_and_aliases() -> Tuple[Set[str], dict]:
    """
    Returns:
      - allowed_keys: set of canonical keys (top-level and sub-area keys)
      - alias_to_key: map of common aliases -> (canonical_key, human_label)
    """
    allowed: Set[str] = set()
    aliases: dict = {}

    def register(key: str, label: str):
        allowed.add(key)
        aliases[key] = (key, label)
        aliases[_norm_key(label)] = (key, label)
        # Add a friendly variant with spaces when the key has underscores
        aliases[_norm_key(key.replace("_", " "))] = (key, label)

    for top_key, node in WORK_AREA_TAXONOMY.items():
        register(top_key, node.get("label", top_key.replace("_", " ").title()))
        sub = node.get("sub_areas") or {}
        for sub_key, sub_node in sub.items():
            register(sub_key, sub_node.get("label", sub_key.replace("_", " ").title()))

    return allowed, aliases


VALID_WORK_AREA_KEYS, _ALIASES = _taxonomy_keys_and_aliases()


def resolve_work_area_key(name: str) -> Optional[str]:
    """
    Resolve an input name to a canonical taxonomy key, or None if not found.
    """
    if not name:
        return None
    key = _norm_key(name)
    if key in VALID_WORK_AREA_KEYS:
        return key
    hit = _ALIASES.get(key)
    return hit[0] if hit else None


def get_area_code(name_or_key: str) -> Optional[str]:
    """
    Convenience: return the taxonomy single-letter code for a given human name
    or canonical key (e.g., "Kitchen" -> "K", "kitchen" -> "K").
    """
    key = resolve_work_area_key(name_or_key)
    if not key:
        return None
    # direct top-level
    node = WORK_AREA_TAXONOMY.get(key)
    if node and "code" in node:
        return node["code"]
    # search in sub-areas
    for tkey, tnode in WORK_AREA_TAXONOMY.items():
        sub = tnode.get("sub_areas") or {}
        if key in sub:
            return sub[key].get("code")
    return None


class WorkArea(me.EmbeddedDocument):
    """
    Work area within a venue.

    Each work area must be defined in WORK_AREA_TAXONOMY (top-level or sub-area).
    """

    meta = {"strict": False}

    work_area_name = me.StringField(required=True, min_length=2, max_length=50)
    work_area_id = me.StringField(required=True, regex=r"^WAI-\d{4}-\d{4}$")

    def clean(self) -> None:
        """
        Validate that the work area is part of the configured taxonomy.
        """
        if not self.work_area_name:
            raise me.ValidationError("work_area_name is required")

        canonical = resolve_work_area_key(self.work_area_name)
        if not canonical:
            # Provide a concise error that still guides callers
            raise me.ValidationError(
                f"Unknown work area: '{self.work_area_name}'. "
                "Use a configured area or sub-area from the taxonomy."
            )


# =============================================================================
# Registry Exports (for auto-discovery / auto-registration)
# =============================================================================

REGISTRY_NAMESPACE = "models.business_entities"

__registry_exports__: Dict[str, Any] = {
    "WorkArea": WorkArea,
    "WORK_AREA_TAXONOMY": WORK_AREA_TAXONOMY,
    "VALID_WORK_AREA_KEYS": VALID_WORK_AREA_KEYS,
    "resolve_work_area_key": resolve_work_area_key,
    "get_area_code": get_area_code,
}

def get_registry_exports() -> Dict[str, Any]:
    """Explicit export surface for the models registry."""
    return dict(__registry_exports__)


__all__ = [
    "WORK_AREA_TAXONOMY",
    "VALID_WORK_AREA_KEYS",
    "resolve_work_area_key",
    "get_area_code",
    "WorkArea",
    "REGISTRY_NAMESPACE",
    "get_registry_exports",
]
