# -*- coding: utf-8 -*-
"""
Onboarding feature package.

Provides complete onboarding functionality for companies, venues, and employees.

Components:
- ID generation utilities (atomic, collision-resistant)
- Onboarding services (company, venue, employee)
- API routes with authentication and authorization
- ACN validation for Australian companies
- Leave entitlements (AU standards)

Routes:
- POST /api/v1/onboarding/company - Register new company
- POST /api/v1/onboarding/venue - Add venue to company
- POST /api/v1/onboarding/employee - Onboard new employee
- POST /api/v1/onboarding/company/validate-acn - Validate ACN

Security:
- Authentication required for venue and employee onboarding
- Role-based authorization (Senior/Executive Management)
- Password hashing with BCrypt
- Audit logging for all operations
- CSRF protection
"""

from .bp import onboarding_bp, init_app
from .services import (
    CompanyOnboardingService,
    VenueOnboardingService,
    EmployeeOnboardingService,
)

__all__ = [
    "onboarding_bp",
    "init_app",
    "CompanyOnboardingService",
    "VenueOnboardingService",
    "EmployeeOnboardingService",
]

__version__ = "1.0.0"
