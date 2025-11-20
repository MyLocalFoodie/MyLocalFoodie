# -*- coding: utf-8 -*-
"""
Onboarding services package.

Provides business logic for company, venue, and employee onboarding.

Auto-Discovery Compliance:
- All service modules follow *_services.py naming convention
- SERVICE_NAMESPACE and SERVICE_EXPORTS defined in each service module
"""

from .company_onboarding_services import (
    CompanyOnboardingService,
    validate_acn,
    normalize_acn,
)
from .venue_onboarding_services import VenueOnboardingService
from .employee_onboarding_services import (
    EmployeeOnboardingService,
    AU_LEAVE_STANDARDS,
    PERMISSIONS_BY_CLASSIFICATION,
)

__all__ = [
    "CompanyOnboardingService",
    "VenueOnboardingService",
    "EmployeeOnboardingService",
    "validate_acn",
    "normalize_acn",
    "AU_LEAVE_STANDARDS",
    "PERMISSIONS_BY_CLASSIFICATION",
]
