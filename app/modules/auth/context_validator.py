# ------------------------------------------------------------
# modules/auth/context_validator.py
# ------------------------------------------------------------
from __future__ import annotations

from typing import Dict, Optional, Tuple, List, Any
from datetime import datetime
import logging
import re

from pymongo.errors import OperationFailure, PyMongoError
from pymongo.database import Database
from pymongo import IndexModel, ASCENDING

# Import the global Config class (no side effects at import-time)
from config import Config

logger = logging.getLogger(__name__)


class BusinessValidationError(Exception):
    """Custom exception for business validation errors."""
    def __init__(self, message: str, error_code: str = "VALIDATION_ERROR") -> None:
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)


class BusinessContextValidator:
    """
    Validates business context for permission checks and hierarchy management.

    Ensures proper access control and data integrity for business-related
    operations by validating relationships between business entities, venues,
    and work areas.
    """

    # Collection names pulled from central Config with safe defaults
    COLLECTION_BUSINESSES = getattr(Config, "COLLECTION_BUSINESSES", "businesses")
    COLLECTION_USERS = getattr(Config, "COLLECTION_BUSINESS_USERS", "business_users")

    def __init__(self, db: Database) -> None:
        """
        Initialize the validator with a MongoDB database instance.
        """
        self.db = db
        self.required_business_fields = {"company_id", "company_name", "venues"}
        self.required_venue_fields = {"venue_id", "venue_name", "workareas"}  # 'workareas' (lowercase) by schema
        self.required_work_area_fields = {"work_area_id", "work_area_name"}

    # ----------------------- Public API -----------------------

    def validate_business_context(self, context: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        Validate a context dict {business_id, venue_id?, work_area_id?}.

        Returns:
            (True, None) when valid; (False, reason) otherwise.
        """
        try:
            if not context:
                # No context provided means "not constraining"; allow it.
                return True, None

            # ---- Business ----
            business_id = context.get("business_id")
            if not business_id:
                return False, "Missing business_id in context"
            if not isinstance(business_id, str) or not re.match(r"^CNY-\d{4}$", business_id):
                return False, "Invalid business_id format"

            business = self.db[self.COLLECTION_BUSINESSES].find_one({"company_id": business_id})
            if not business:
                return False, f"Business {business_id} not found"
            if not self._validate_business_fields(business):
                return False, f"Invalid business structure for {business_id}"

            # ---- Venue (optional) ----
            venue_id = context.get("venue_id")
            if venue_id:
                if not isinstance(venue_id, str) or not re.match(r"^VEN-\d{4}$", venue_id):
                    return False, "Invalid venue_id format"

                venue = next((v for v in business.get("venues", []) if v.get("venue_id") == venue_id), None)
                if not venue:
                    return False, f"Venue {venue_id} not found in business {business_id}"
                if not self._validate_venue_fields(venue):
                    return False, f"Invalid venue structure for {venue_id}"

                # ---- Work Area (optional) ----
                work_area_id = context.get("work_area_id")
                if work_area_id:
                    if not isinstance(work_area_id, str) or not re.match(r"^WAI-\d{4}$", work_area_id):
                        return False, "Invalid work_area_id format"

                    work_area = next(
                        (w for w in venue.get("workareas", []) if w.get("work_area_id") == work_area_id),
                        None,
                    )
                    if not work_area:
                        return False, f"Work area {work_area_id} not found in venue {venue_id}"
                    if not self._validate_work_area_fields(work_area):
                        return False, f"Invalid work area structure for {work_area_id}"

            return True, None

        except PyMongoError as e:
            logger.error("Database error during business validation: %s", e)
            return False, "Database error during validation"
        except Exception as e:
            logger.error("Business context validation error: %s", e)
            return False, f"Validation error: {str(e)}"

    def get_business_by_id(self, business_id: str) -> Optional[Dict[str, Any]]:
        """Lookup a business by company_id."""
        try:
            return self.db[self.COLLECTION_BUSINESSES].find_one({"company_id": business_id})
        except PyMongoError as e:
            logger.error("Error retrieving business %s: %s", business_id, e)
            return None

    def get_venue_by_id(self, business_id: str, venue_id: str) -> Optional[Dict[str, Any]]:
        """Lookup a venue within a business by ids."""
        business = self.get_business_by_id(business_id)
        if not business:
            return None
        return next((v for v in business.get("venues", []) if v.get("venue_id") == venue_id), None)

    def get_work_area_by_id(self, business_id: str, venue_id: str, work_area_id: str) -> Optional[Dict[str, Any]]:
        """Lookup a work area within a venue by ids."""
        venue = self.get_venue_by_id(business_id, venue_id)
        if not venue:
            return None
        return next((w for w in venue.get("workareas", []) if w.get("work_area_id") == work_area_id), None)

    # --------------------- Index bootstrap --------------------

    @staticmethod
    def setup_db_indexes(db: Database) -> None:
        """
        Idempotently create helpful indexes for lookups used by this validator.
        """
        businesses = getattr(Config, "COLLECTION_BUSINESSES", "businesses")
        users = getattr(Config, "COLLECTION_BUSINESS_USERS", "business_users")

        try:
            if businesses not in db.list_collection_names():
                db.create_collection(businesses)

            if users not in db.list_collection_names():
                db.create_collection(users)

            business_indexes = [
                IndexModel([("company_id", ASCENDING)], name="company_id_1", unique=True),
                # Array-subdocument paths:
                IndexModel([("venues.venue_id", ASCENDING)], name="venues.venue_id_1"),
                IndexModel([("venues.workareas.work_area_id", ASCENDING)], name="venues.workareas.work_area_id_1"),
            ]
            user_indexes = [
                IndexModel([("payroll_id", ASCENDING)], name="payroll_id_1", unique=True),
                IndexModel([("linking_id", ASCENDING)], name="linking_id_1", unique=True),
                IndexModel([("work_email", ASCENDING)], name="work_email_1", unique=True),
                IndexModel([("company_id", ASCENDING)], name="company_id_1"),
                IndexModel([("venue_id", ASCENDING)], name="venue_id_1"),
                IndexModel([("role_id", ASCENDING)], name="role_id_1"),
            ]

            # Let pymongo handle “already exists” cases gracefully.
            db[businesses].create_indexes(business_indexes)
            db[users].create_indexes(user_indexes)
            logger.info("BusinessContextValidator indexes ensured.")

        except OperationFailure as e:
            logger.error("MongoDB operation failed during index setup: %s", e)
        except Exception as e:
            logger.error("Unexpected error during index setup: %s", e)

    # --------------------- Internal helpers -------------------

    def _validate_business_fields(self, business: Dict[str, Any]) -> bool:
        return all(k in business and business[k] is not None for k in self.required_business_fields)

    def _validate_venue_fields(self, venue: Dict[str, Any]) -> bool:
        return all(k in venue and venue[k] is not None for k in self.required_venue_fields)

    def _validate_work_area_fields(self, work_area: Dict[str, Any]) -> bool:
        return all(k in work_area and work_area[k] is not None for k in self.required_work_area_fields)
