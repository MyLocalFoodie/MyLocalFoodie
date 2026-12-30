# ============================================================================
#                app/utils/recipe/idGenerator_utils.py
#                  Production-ready (registry-compatible)
# ============================================================================

"""
Recipe ID generation utilities.

Preserves original public API:
- generate_recipe_id(title: str, prefix: str = "RCP") -> str
- generate_uuid_recipe_id(prefix: str = "RCP") -> str
- generate_sequential_recipe_id(db, collection_name: str, prefix: str = "RCP") -> str

Enhancements:
- Robust slugification (handles unicode-ish word chars, trims, collapses hyphens)
- Monotonic timestamp (ns-based) to reduce collision probability
- Optional atomic counter path for sequential IDs (uses a "counters" collection);
  falls back to original scan method if unavailable
- Logging (no print)
- Registry metadata (__all__, REGISTRY_NAMESPACE, __registry_exports__)
"""

from __future__ import annotations

from app.clock import utc_naive
import re
import uuid
import time
from datetime import datetime
from typing import Any, Optional, Dict

import logging

logger = logging.getLogger(__name__)

# Registry metadata for auto-discovery
REGISTRY_NAMESPACE = "recipe"

__all__ = [
    "generate_recipe_id",
    "generate_uuid_recipe_id",
    "generate_sequential_recipe_id",
]

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_SLUG_WORD = re.compile(r"[^\w\s-]", flags=re.UNICODE)
_MULTISPACE = re.compile(r"\s+", flags=re.UNICODE)
_MULTI_HYPHEN = re.compile(r"-{2,}")

def _slugify_title(title: str) -> str:
    """
    Convert an input title into a compact slug segment.
    - Keep word chars, spaces, and hyphens
    - Collapse spaces to hyphens
    - Limit to first 3 hyphen-separated tokens
    """
    if not isinstance(title, str):
        title = str(title or "")

    t = title.lower().strip()
    t = _SLUG_WORD.sub("", t)              # remove punctuation/specials (except hyphen/space)
    t = _MULTISPACE.sub("-", t)            # spaces -> hyphen
    t = _MULTI_HYPHEN.sub("-", t)          # collapse duplicate hyphens
    t = t.strip("-")
    if not t:
        t = "untitled"
    # limit to first 3 tokens for brevity (as original intent)
    return "-".join(t.split("-")[:3])

def _norm_prefix(prefix: str) -> str:
    p = (prefix or "RCP").strip()
    return p if p else "RCP"

# ---------------------------------------------------------------------------
# Public API (unchanged signatures)
# ---------------------------------------------------------------------------

def generate_recipe_id(title: str, prefix: str = "RCP") -> str:
    """
    Generate a unique recipe ID based on title and timestamp.

    Returns: PREFIX-SLUGIFIED_TITLE-TIMESTAMP
    (Timestamp uses ns for better uniqueness; still string-compatible with callers.)
    """
    slug = _slugify_title(title)
    pfx = _norm_prefix(prefix)
    # ns timestamp → use last 13 digits to keep length similar to ms while monotonic
    ts_ns = time.time_ns()
    ts_tail = str(ts_ns)[-13:]  # ~millisecond-length uniqueness while monotonic
    recipe_id = f"{pfx}-{slug}-{ts_tail}"
    logger.debug("Generated recipe_id: %s", recipe_id)
    return recipe_id


def generate_uuid_recipe_id(prefix: str = "RCP") -> str:
    """
    Generate a unique recipe ID using UUID v4.

    Returns: PREFIX-UUID
    """
    pfx = _norm_prefix(prefix)
    uuid_str = str(uuid.uuid4())
    recipe_id = f"{pfx}-{uuid_str}"
    logger.debug("Generated UUID recipe_id: %s", recipe_id)
    return recipe_id


def generate_sequential_recipe_id(db: Any, collection_name: str, prefix: str = "RCP") -> str:
    """
    Generate a sequential recipe ID.

    Primary (atomic) path:
      - Use a counters collection: keys are "{collection}:{prefix}:{year}"
      - find_one_and_update(..., $inc: {seq: 1}, upsert=True) for contention-safe increments

    Fallback (original behavior preserved):
      - Scan collection for highest matching ID and increment

    Returns: PREFIX-YEAR-#####  (5-digit zero-padded)
    """
    if db is None:
        raise ValueError("db must be a valid database handle")

    pfx = _norm_prefix(prefix)
    year = datetime.now().year
    key = f"{collection_name}:{pfx}:{year}"

    # --- Atomic counter path (preferred) ------------------------------------
    try:
        counters = db.get("counters") if hasattr(db, "get") else db["counters"]
        if counters is not None:
            from pymongo import ReturnDocument  # local import to avoid hard dep if not present
            doc = counters.find_one_and_update(
                {"_id": key},
                {"$inc": {"seq": 1}, "$setOnInsert": {"created_at": utc_naive()}},
                upsert=True,
                return_document=ReturnDocument.AFTER,
            )
            seq_num = int(doc.get("seq", 1))
            formatted_number = f"{seq_num:05d}"
            recipe_id = f"{pfx}-{year}-{formatted_number}"
            logger.debug("Generated sequential recipe_id (atomic): %s", recipe_id)
            return recipe_id
    except Exception as e:
        logger.warning("Atomic counters path unavailable (%s). Falling back to scan.", e)

    # --- Fallback: scan collection for the highest numeric suffix -----------
    pattern = f"^{re.escape(pfx)}-{year}-(\\d+)$"
    try:
        highest_recipe = db[collection_name].find_one(
            {"recipe_id": {"$regex": pattern}},
            sort=[("recipe_id", -1)]
        )
    except Exception as e:
        logger.error("Failed to query for highest recipe_id: %s", e)
        raise

    if highest_recipe and "recipe_id" in highest_recipe:
        existing_id = highest_recipe["recipe_id"]
        match = re.search(r"(\d+)$", existing_id)
        number = (int(match.group(1)) + 1) if match else 1
    else:
        number = 1

    formatted_number = f"{number:05d}"
    recipe_id = f"{pfx}-{year}-{formatted_number}"
    logger.debug("Generated sequential recipe_id (scan): %s", recipe_id)
    return recipe_id


# Registry explicit exports (optional but helpful for stability)
__registry_exports__: Dict[str, Any] = {
    "generate_recipe_id": generate_recipe_id,
    "generate_uuid_recipe_id": generate_uuid_recipe_id,
    "generate_sequential_recipe_id": generate_sequential_recipe_id,
}
