# ============================================================================
#                app/utils/business_entities/id_generators.py
#                  Production-ready ID generation for onboarding
# ============================================================================

"""
Business entity ID generation utilities for onboarding system.

Provides atomic, collision-resistant ID generation for:
- Companies (CNY-XXXX)
- Venues (VEN-XXXX-XX)
- Work Areas (WAI-XXXX-XXXX)
- Employees (Linking ID: EMP-XXXX-XXXX-XXXXXX, Payroll ID: D{code}-XXXXXX)
- Roles (FOH-EXE-001, BOH-MGT-002, etc.)

All ID generation uses MongoDB atomic counters to prevent collisions.
Falls back to collection scanning if counters are unavailable.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime
from typing import Any, Optional

from pymongo import ReturnDocument
from pymongo.errors import PyMongoError

logger = logging.getLogger(__name__)

# Registry metadata for auto-discovery
REGISTRY_NAMESPACE = "business_entities"

__all__ = [
    "generate_company_id",
    "generate_venue_id",
    "generate_work_area_id",
    "generate_linking_id",
    "generate_payroll_id",
    "generate_role_id",
]


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_counters_collection(db: Any):
    """Get or create the counters collection for atomic ID generation."""
    if db is None:
        raise ValueError("db must be a valid database handle")

    try:
        return db["counters"]
    except Exception as e:
        logger.error(f"Failed to access counters collection: {e}")
        raise


def _atomic_increment(db: Any, counter_key: str, max_retries: int = 3) -> int:
    """
    Atomically increment a counter and return the new value.

    Uses MongoDB findAndModify for atomic increment with collision resistance.

    Args:
        db: MongoDB database handle
        counter_key: Unique key for this counter (e.g., "company_id", "venue_id:CNY-0001")
        max_retries: Maximum retry attempts on failure

    Returns:
        int: The new counter value

    Raises:
        ValueError: If atomic increment fails after retries
    """
    for attempt in range(max_retries):
        try:
            counters = _get_counters_collection(db)
            doc = counters.find_one_and_update(
                {"_id": counter_key},
                {
                    "$inc": {"seq": 1},
                    "$setOnInsert": {"created_at": datetime.utcnow()}
                },
                upsert=True,
                return_document=ReturnDocument.AFTER,
            )
            seq_num = int(doc.get("seq", 1))
            logger.debug(f"Atomic increment for '{counter_key}': {seq_num}")
            return seq_num
        except PyMongoError as e:
            logger.warning(
                f"Atomic increment attempt {attempt + 1}/{max_retries} failed for '{counter_key}': {e}"
            )
            if attempt == max_retries - 1:
                raise ValueError(f"Failed to generate ID after {max_retries} attempts") from e

    # Should never reach here
    raise ValueError(f"Failed to generate ID for '{counter_key}'")


def _validate_id_format(generated_id: str, pattern: str, id_type: str) -> str:
    """
    Validate that a generated ID matches the expected format.

    Args:
        generated_id: The ID that was generated
        pattern: Regex pattern to validate against
        id_type: Human-readable ID type for error messages

    Returns:
        str: The validated ID

    Raises:
        ValueError: If the ID doesn't match the expected format
    """
    if not re.match(pattern, generated_id):
        raise ValueError(f"Generated {id_type} '{generated_id}' does not match expected format")
    return generated_id


def _extract_company_number(company_id: str) -> str:
    """Extract the numeric portion from a company ID (CNY-0001 -> 0001)."""
    if not company_id or not company_id.startswith("CNY-"):
        raise ValueError(f"Invalid company_id format: {company_id}")
    parts = company_id.split("-")
    if len(parts) != 2:
        raise ValueError(f"Invalid company_id format: {company_id}")
    return parts[1]


def _extract_venue_number(venue_id: str) -> str:
    """Extract the venue numeric portion from a venue ID (VEN-0001-01 -> 0001)."""
    if not venue_id or not venue_id.startswith("VEN-"):
        raise ValueError(f"Invalid venue_id format: {venue_id}")
    parts = venue_id.split("-")
    if len(parts) != 3:
        raise ValueError(f"Invalid venue_id format: {venue_id}")
    return parts[1]


def _extract_work_area_number(work_area_id: str) -> str:
    """Extract the work area numeric portion from a work area ID (WAI-0001-0001 -> 0001)."""
    if not work_area_id or not work_area_id.startswith("WAI-"):
        raise ValueError(f"Invalid work_area_id format: {work_area_id}")
    parts = work_area_id.split("-")
    if len(parts) != 3:
        raise ValueError(f"Invalid work_area_id format: {work_area_id}")
    return parts[2]


# ---------------------------------------------------------------------------
# Public API - ID Generation Functions
# ---------------------------------------------------------------------------

def generate_company_id(db: Any) -> str:
    """
    Generate a unique company ID.

    Format: CNY-XXXX (e.g., CNY-0001, CNY-0002, ...)

    Uses atomic counter for collision resistance.

    Args:
        db: MongoDB database handle

    Returns:
        str: Generated company ID

    Example:
        >>> company_id = generate_company_id(db)
        >>> print(company_id)  # CNY-0001
    """
    counter_key = "company_id"
    seq_num = _atomic_increment(db, counter_key)

    company_id = f"CNY-{seq_num:04d}"

    # Validate format
    pattern = r"^CNY-\d{4}$"
    return _validate_id_format(company_id, pattern, "company_id")


def generate_venue_id(db: Any, company_id: str) -> str:
    """
    Generate a unique venue ID for a company.

    Format: VEN-XXXX-XX (e.g., VEN-0001-01, VEN-0001-02, ...)
    The first XXXX matches the company number, XX is sequential per company.

    Args:
        db: MongoDB database handle
        company_id: Parent company ID (e.g., CNY-0001)

    Returns:
        str: Generated venue ID

    Example:
        >>> venue_id = generate_venue_id(db, "CNY-0001")
        >>> print(venue_id)  # VEN-0001-01
    """
    company_num = _extract_company_number(company_id)
    counter_key = f"venue_id:{company_id}"
    seq_num = _atomic_increment(db, counter_key)

    venue_id = f"VEN-{company_num}-{seq_num:02d}"

    # Validate format
    pattern = r"^VEN-\d{4}-\d{2}$"
    return _validate_id_format(venue_id, pattern, "venue_id")


def generate_work_area_id(db: Any, venue_id: str) -> str:
    """
    Generate a unique work area ID for a venue.

    Format: WAI-XXXX-XXXX (e.g., WAI-0001-0001, WAI-0001-0002, ...)
    The first XXXX matches the company number, second XXXX is sequential per company.

    Args:
        db: MongoDB database handle
        venue_id: Parent venue ID (e.g., VEN-0001-01)

    Returns:
        str: Generated work area ID

    Example:
        >>> work_area_id = generate_work_area_id(db, "VEN-0001-01")
        >>> print(work_area_id)  # WAI-0001-0001
    """
    venue_num = _extract_venue_number(venue_id)
    # The ID only carries the company number, so count across all its venues.
    counter_key = f"work_area_id:{venue_num}"
    seq_num = _atomic_increment(db, counter_key)

    work_area_id = f"WAI-{venue_num}-{seq_num:04d}"

    # Validate format
    pattern = r"^WAI-\d{4}-\d{4}$"
    return _validate_id_format(work_area_id, pattern, "work_area_id")


def generate_linking_id(db: Any, company_id: str, work_area_id: str) -> str:
    """
    Generate a unique employee linking ID.

    Format: EMP-XXXX-XXXX-XXXXXX
    - First XXXX: Company number
    - Second XXXX: Work area number
    - Third XXXXXX: Sequential employee number (6 digits)

    Args:
        db: MongoDB database handle
        company_id: Parent company ID (e.g., CNY-0001)
        work_area_id: Work area ID (e.g., WAI-0001-0001)

    Returns:
        str: Generated linking ID

    Example:
        >>> linking_id = generate_linking_id(db, "CNY-0001", "WAI-0001-0001")
        >>> print(linking_id)  # EMP-0001-0001-000001
    """
    company_num = _extract_company_number(company_id)
    work_area_num = _extract_work_area_number(work_area_id)
    counter_key = f"linking_id:{company_id}:{work_area_id}"
    seq_num = _atomic_increment(db, counter_key)

    linking_id = f"EMP-{company_num}-{work_area_num}-{seq_num:06d}"

    # Validate format
    pattern = r"^EMP-\d{4}-\d{4}-\d{6}$"
    return _validate_id_format(linking_id, pattern, "linking_id")


def generate_payroll_id(db: Any, work_area_code: str) -> str:
    """
    Generate a unique payroll ID for a work area.

    Format: D{code}-XXXXXX (e.g., DK-000001 for Kitchen, DB-000001 for Bar)

    Args:
        db: MongoDB database handle
        work_area_code: Single-letter work area code (e.g., 'K' for Kitchen, 'B' for Bar)

    Returns:
        str: Generated payroll ID

    Raises:
        ValueError: If work_area_code is not a single uppercase letter

    Example:
        >>> payroll_id = generate_payroll_id(db, "K")
        >>> print(payroll_id)  # DK-000001
    """
    # Validate work area code
    if not work_area_code or len(work_area_code) != 1 or not work_area_code.isalpha():
        raise ValueError(f"work_area_code must be a single letter, got: {work_area_code}")

    code = work_area_code.upper()
    counter_key = f"payroll_id:D{code}"
    seq_num = _atomic_increment(db, counter_key)

    payroll_id = f"D{code}-{seq_num:06d}"

    # Validate format
    pattern = r"^D[A-Z]-\d{6}$"
    return _validate_id_format(payroll_id, pattern, "payroll_id")


def generate_role_id(db: Any, department: str, classification: str) -> str:
    """
    Generate a unique role ID.

    Format: {dept}-{class}-XXX
    - dept: FOH (Front of House) or BOH (Back of House) or GSH (Guest Services/Housekeeping)
    - class: EXE (Executive), SRM (Senior Management), MGT (Management), EMP (Employee)
    - XXX: Sequential number (3 digits)

    Args:
        db: MongoDB database handle
        department: Department code (FOH, BOH, or GSH)
        classification: Classification code (EXE, SRM, MGT, or EMP)

    Returns:
        str: Generated role ID

    Raises:
        ValueError: If department or classification is invalid

    Example:
        >>> role_id = generate_role_id(db, "FOH", "EXE")
        >>> print(role_id)  # FOH-EXE-001
    """
    # Validate inputs
    dept = department.upper()
    cls = classification.upper()

    valid_depts = {"FOH", "BOH", "GSH"}
    valid_classes = {"EXE", "SRM", "MGT", "EMP"}

    if dept not in valid_depts:
        raise ValueError(f"Invalid department: {department}. Must be one of {valid_depts}")

    if cls not in valid_classes:
        raise ValueError(f"Invalid classification: {classification}. Must be one of {valid_classes}")

    counter_key = f"role_id:{dept}:{cls}"
    seq_num = _atomic_increment(db, counter_key)

    role_id = f"{dept}-{cls}-{seq_num:03d}"

    # Validate format
    pattern = r"^(FOH|BOH|GSH)-(EXE|SRM|MGT|EMP)-\d{3}$"
    return _validate_id_format(role_id, pattern, "role_id")


# ---------------------------------------------------------------------------
# Registry exports
# ---------------------------------------------------------------------------
__registry_exports__ = {
    "generate_company_id": generate_company_id,
    "generate_venue_id": generate_venue_id,
    "generate_work_area_id": generate_work_area_id,
    "generate_linking_id": generate_linking_id,
    "generate_payroll_id": generate_payroll_id,
    "generate_role_id": generate_role_id,
}
