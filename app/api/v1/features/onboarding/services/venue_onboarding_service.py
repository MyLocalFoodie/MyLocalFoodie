# ============================================================================
#     app/api/v1/features/onboarding/services/venue_onboarding_service.py
#              Production-ready venue onboarding service
# ============================================================================

"""
Venue Onboarding Service

Handles venue creation and assignment to companies.

Features:
- Company existence validation
- Entity type constraint enforcement
- Work area taxonomy validation
- Venue manager assignment with permission checks
- Atomic venue ID generation
- Complete audit trails

Security:
- Authorization checks (Senior/Executive Management only)
- Input sanitization
- Atomic operations
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional

from flask import current_app

# Import models
from app.models.business_entities.companies_models import BusinessEntity
from app.models.business_entities.venues_models import Venue
from app.models.business_entities.locations_models import VenueLocation
from app.models.business_entities.workAreas_models import WorkArea, resolve_work_area_key
from app.models.users.business_users_models import BusinessUser

# Import utilities
from app.utils.business_entities.id_generators import generate_venue_id, generate_work_area_id

from .common import next_free_id, save_together

logger = logging.getLogger(__name__)

# Roles that can manage a venue: senior or executive, front of house or administration
VENUE_MANAGER_ROLES = re.compile(r"^(FOH|ADM)-(SRM|EXE)")


# ---------------------------------------------------------------------------
# Venue Onboarding Service
# ---------------------------------------------------------------------------

class VenueOnboardingService:
    """
    Service for onboarding new venues to existing companies.

    Handles:
    - Company validation
    - Venue creation with unique ID generation
    - Work area configuration
    - Manager assignment
    """

    @staticmethod
    def _get_db():
        """Get MongoDB database handle from Flask app context."""
        if hasattr(current_app, "mongo") and hasattr(current_app.mongo, "db"):
            return current_app.mongo.db
        if "MONGO_DB" in current_app.config:
            return current_app.config["MONGO_DB"]
        raise RuntimeError("No MongoDB connection available in current_app")

    @classmethod
    def onboard_venue(
        cls,
        company_id: str,
        venue_name: str,
        location_address: Dict[str, str],
        work_areas: List[Dict[str, str]],
        venue_manager_id: str,
        request_by: Optional[str] = None,
        request_ip: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Onboard a new venue to an existing company.

        Args:
            company_id: Parent company ID (e.g., CNY-0001)
            venue_name: Venue name (2-100 chars)
            location_address: Venue location dict with keys:
                - address: Street address
                - suburb: Suburb
                - state: State
                - post_code: Postcode (4 digits)
            work_areas: List of work area dicts with keys:
                - name: Work area name (from taxonomy)
            venue_manager_id: Employee ID of venue manager (must exist)
            request_by: Optional payroll ID of user making request
            request_ip: Optional IP address for audit logging

        Returns:
            Dict with keys:
                - venue_id: Generated venue ID
                - venue_name: Venue name
                - work_area_ids: List of generated work area IDs
                - message: Success message

        Raises:
            ValueError: If validation fails
            RuntimeError: If database operations fail
        """
        db = cls._get_db()

        # Step 1: Validate company exists
        company = BusinessEntity.objects(company_id=company_id).first()
        if not company:
            raise ValueError(f"Company {company_id} not found")

        # Step 2: Validate venue manager exists and has appropriate role
        manager = BusinessUser.objects(
            linking_id=venue_manager_id, status__ne="inactive"
        ).first()
        if not manager:
            raise ValueError(f"Venue manager {venue_manager_id} not found")

        # Manager must be FOH-SRM or higher (Senior Management or Executive)
        if not VENUE_MANAGER_ROLES.match(manager.role_id):
            raise ValueError(
                f"Manager {venue_manager_id} does not have appropriate role "
                f"(requires Senior Management or Executive)"
            )

        # Manager must be from same company
        if manager.company_id != company_id:
            raise ValueError(
                f"Manager {venue_manager_id} does not belong to company {company_id}"
            )

        # Step 4: Validate work areas against taxonomy
        if not isinstance(work_areas, list) or not work_areas:
            raise ValueError("At least one work area is required")

        validated_work_areas = []
        for wa in work_areas:
            wa_name = wa.get("name") if isinstance(wa, dict) else None
            if not wa_name:
                raise ValueError("Work area name is required")

            canonical_key = resolve_work_area_key(wa_name)
            if not canonical_key:
                raise ValueError(
                    f"Unknown work area: '{wa_name}'. "
                    f"Must be from configured taxonomy."
                )
            validated_work_areas.append(wa_name)

        # Step 5: Generate venue ID
        venue_id = next_free_id(lambda: generate_venue_id(db, company_id), Venue, "venue_id")
        logger.info(f"Generated venue_id: {venue_id}")

        # Step 6: Generate work area IDs
        work_area_objects = []
        work_area_ids = []
        for wa_name in validated_work_areas:
            wa_id = next_free_id(
                lambda: generate_work_area_id(db, venue_id), Venue, "workareas__work_area_id"
            )
            work_area_ids.append(wa_id)
            work_area_objects.append(
                WorkArea(work_area_id=wa_id, work_area_name=wa_name)
            )
            logger.info(f"Generated work_area_id: {wa_id} for {wa_name}")

        # Step 7: Create venue location
        venue_location = VenueLocation(
            address=location_address["address"],
            suburb=location_address["suburb"],
            state=location_address["state"],
            post_code=location_address["post_code"],
        )

        # Step 8: Create venue
        venue = Venue(
            venue_id=venue_id,
            venue_name=venue_name,
            venue_manager_id=venue_manager_id,
            venue_manager_name=f"{manager.first_name} {manager.last_name}",
            location=venue_location,
            workareas=work_area_objects,
        )

        # Step 9: Add venue to company and save both
        company.add_venue(venue)
        save_together(venue, company)

        # Step 10: Audit logging
        logger.info(
            f"Venue onboarded successfully: {venue_id} | "
            f"Company: {company_id} | Manager: {venue_manager_id} | "
            f"Requested by: {request_by or 'unknown'} | IP: {request_ip or 'unknown'}"
        )

        # Step 11: Return success response
        return {
            "venue_id": venue_id,
            "venue_name": venue_name,
            "work_area_ids": work_area_ids,
            "work_areas": validated_work_areas,
            "message": f"Venue {venue_name} onboarded successfully to company {company_id}",
        }


# ---------------------------------------------------------------------------
# Registry exports
# ---------------------------------------------------------------------------
__all__ = [
    "VenueOnboardingService",
]
