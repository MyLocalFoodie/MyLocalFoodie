"""
Permissions: which roles can do what, and how far it reaches.

This is the one place to change who can do something. Services ask it:

    access = Access(person)                    # their staff record
    access.can("costs.see")                    # at all?
    access.whole_company("costs.see")          # every venue, or only their own?
    access.departments("costs.see")            # {"BOH": "Kitchen"}

A role ID such as "BOH-SRM-202" has a department (BOH, the kitchen), a level (SRM, senior
management) and a number. Rules are for one role ("BOH-EXE-201"), a department's level
("BOH-EXE") or a level ("EXE"). The most exact one that fits applies, and no rule means no.

Levels from highest to lowest: executive (EXE), senior management (SRM), management (MGT),
department (DPM), sub-department (SDM) and employees (EMP). In a kitchen that's Head Chef,
Sous Chef, Junior Sous Chef, Chef de Partie, Demi Chef and Commis.

Takings and costs use this so far. Other features still have their own rules, in the table
at the top of each service.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

__all__ = ["Access", "DEPARTMENTS", "PERMISSIONS"]

DEPARTMENTS = {"BOH": "Kitchen", "FOH": "Front of house", "GSH": "Guest services", "ADM": "Administration"}

# How far a permission reaches
COMPANY = "every venue and department"
COMPANY_DEPARTMENT = "their department at every venue"
VENUE = "every department at their venue"
DEPARTMENT = "their department at their venue"

# Head Chefs, Executive Chefs and Venue Managers each lead one venue. These lead them all.
GROUP_ROLES = {
    "ADM-EXE": COMPANY,
    "BOH-EXE-201": COMPANY,  # Group / Corporate Executive Chef
    "FOH-EXE-303": COMPANY,  # Director of Operations
    "GSH-EXE-401": COMPANY,  # Director of Operations
    "ADM-SRM-101": COMPANY,  # Finance Director
    "ADM-MGT-101": COMPANY,  # Finance Manager
    "ADM-DPM-101": COMPANY,  # Finance Supervisor
}

# Kitchen costs are for the kitchen and front of house costs for front of house. Whoever runs the venue sees both.
SENIOR_COSTS = {
    **GROUP_ROLES,
    "BOH-EXE-201": COMPANY_DEPARTMENT,
    "BOH-EXE": DEPARTMENT,
    "GSH-EXE-403": DEPARTMENT,  # Director of Housekeeping
    "GSH-EXE-404": DEPARTMENT,  # Director of Maintenance
    "EXE": VENUE,
    "ADM-SRM": VENUE,
    "SRM": DEPARTMENT,
}

PERMISSIONS: Dict[str, Dict[str, str]] = {
    "takings.see": {**GROUP_ROLES, "EXE": VENUE, "SRM": VENUE, "MGT": VENUE},  # and enter
    "takings.link_till": {**GROUP_ROLES, "EXE": VENUE, "SRM": VENUE},
    "costs.see": {**SENIOR_COSTS, "MGT": DEPARTMENT},  # and enter
    "wages.see": SENIOR_COSTS,  # Sous Chef and above in a kitchen
    "costs.set_targets": SENIOR_COSTS,
}


class Access:
    """What one person can do. Pass it a fresh staff record, so a change of role applies straight away."""

    def __init__(self, person: Dict[str, Any]):
        role_id = person.get("role_id")
        parts = role_id.split("-") if isinstance(role_id, str) else []
        self.role_id, self.department, self.level = (role_id, parts[0], parts[1]) if len(parts) == 3 else ("", "", "")

    def scope(self, permission: str) -> Optional[str]:
        """How far a permission reaches, or None if they don't have it."""
        rules = PERMISSIONS[permission]
        keys = (self.role_id, f"{self.department}-{self.level}", self.level)
        return next((rules[key] for key in keys if key in rules), None)

    def can(self, permission: str) -> bool:
        return self.scope(permission) is not None

    def whole_company(self, permission: str) -> bool:
        return self.scope(permission) in (COMPANY, COMPANY_DEPARTMENT)

    def departments(self, permission: str) -> Dict[str, str]:
        """The departments a permission reaches, by name."""
        scope = self.scope(permission)
        if scope in (COMPANY, VENUE):
            return dict(DEPARTMENTS)
        return {self.department: DEPARTMENTS[self.department]} if scope and self.department in DEPARTMENTS else {}
