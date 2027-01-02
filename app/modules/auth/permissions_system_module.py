"""
Permissions: which roles can do what, and how far it reaches.

This is the one place to change who can do something. Services ask it:

    access = Access(person)                    # their staff record
    access.can("costs.see")                    # at all?
    access.whole_company("costs.see")          # every venue, or only their own?
    access.departments("costs.see")            # {"BOH": "Kitchen"}
    access.scope("rosters.see") == VENUE       # exactly how far?
    access.outranks(Access(another_person))    # are they at a higher level?

A role ID such as "BOH-SRM-202" has a department (BOH, the kitchen), a level (SRM, senior
management) and a number. Rules are for one role ("BOH-EXE-201"), a department's level
("BOH-EXE") or a level ("EXE"). The most exact one that fits applies, and no rule means no.

Levels from highest to lowest: executive (EXE), senior management (SRM), management (MGT),
department (DPM), sub-department (SDM) and employees (EMP). In a kitchen that's Head Chef,
Sous Chef, Junior Sous Chef, Chef de Partie, Demi Chef and Commis.

What everyone can do isn't listed here, such as seeing their own roster. Each service says so
at the top. Onboarding still decides for itself.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

__all__ = ["Access", "DEPARTMENTS", "PERMISSIONS", "COMPANY", "COMPANY_DEPARTMENT", "VENUE", "DEPARTMENT", "WORK_AREA",
           "level_rank"]

DEPARTMENTS = {"BOH": "Kitchen", "FOH": "Front of house", "GSH": "Guest services", "ADM": "Administration"}
LEVELS = ("EMP", "SDM", "DPM", "MGT", "SRM", "EXE")  # lowest to highest

# How far a permission reaches
COMPANY = "every venue and department"
COMPANY_DEPARTMENT = "their department at every venue"
VENUE = "every department at the venues they lead"  # Access.venues: their own, and any others on their record
DEPARTMENT = "their department at their venue"
WORK_AREA = "their work area"

# Head Chefs, Chefs de Cuisine and Venue Managers lead their own venue, and any others on their
# staff record. These lead every venue.
GROUP_ROLES = {
    "ADM-EXE": COMPANY,
    "BOH-EXE-201": COMPANY,  # Group / Corporate Executive Chef
    "BOH-EXE-202": COMPANY,  # Executive Chef
    "BOH-EXE-203": COMPANY,  # Executive Sous Chef
    "BOH-EXE-204": COMPANY,  # Executive Sous Chef Banquets
    "FOH-EXE-303": COMPANY,  # Director of Operations
    "GSH-EXE-401": COMPANY,  # Director of Operations
    "ADM-SRM-101": COMPANY,  # Finance Director
    "ADM-MGT-101": COMPANY,  # Finance Manager
    "ADM-DPM-101": COMPANY,  # Finance Supervisor
}

HR_ROLES = {
    "ADM-SRM-104": COMPANY,  # HR Director
    "ADM-MGT-106": COMPANY,  # HR Manager
    "ADM-DPM-106": COMPANY,  # HR Supervisor
}

# Kitchen costs are for the kitchen and front of house costs for front of house. Whoever runs the venue sees both.
SENIOR_COSTS = {
    **GROUP_ROLES,
    "BOH-EXE-201": COMPANY_DEPARTMENT,
    "BOH-EXE-202": COMPANY_DEPARTMENT,
    "BOH-EXE-203": COMPANY_DEPARTMENT,
    "BOH-EXE-204": COMPANY_DEPARTMENT,
    "BOH-EXE": DEPARTMENT,
    "GSH-EXE-403": DEPARTMENT,  # Director of Housekeeping
    "GSH-EXE-404": DEPARTMENT,  # Director of Maintenance
    "EXE": VENUE,
    "ADM-SRM": VENUE,
    "SRM": DEPARTMENT,
}

# Limited to the venues they lead in rosters, calendars, notices and staff records too
VENUE_HEADS = {
    "BOH-EXE-205": VENUE,  # Chef de Cuisine Banquets
    "BOH-EXE-206": VENUE,  # Chef de Cuisine
    "BOH-EXE-207": VENUE,  # Head Chef
    "FOH-EXE-301": VENUE,  # General Manager
    "FOH-EXE-304": VENUE,  # Hotel Manager
    "FOH-EXE-307": VENUE,  # Venue Manager
    "GSH-EXE-405": VENUE,  # Hotel Manager
}
VENUE_LEADERS = {
    **VENUE_HEADS,
    "BOH-SRM": VENUE,  # Senior Sous Chef and Sous Chef
    "FOH-SRM": VENUE,  # Assistant General, F&B, Restaurant, Banquet and Hotel Services Managers
    "GSH-SRM-401": VENUE,  # Assistant Hotel Manager
    "GSH-SRM-402": VENUE,  # Guest Services Manager
    "GSH-SRM-403": VENUE,  # Housekeeping Manager
    "GSH-SRM-404": VENUE,  # Maintenance Manager
}
SENIOR_MANAGEMENT = {**VENUE_LEADERS, "EXE": COMPANY, "SRM": COMPANY}
SEE_ROSTERS = {**VENUE_LEADERS, "EXE": COMPANY, "SRM": COMPANY, "MGT": VENUE, "DPM": VENUE}
CHANGE_ROSTERS = {**VENUE_LEADERS, "EXE": COMPANY, "SRM": VENUE, "MGT": WORK_AREA, "DPM": WORK_AREA}

PERMISSIONS: Dict[str, Dict[str, str]] = {
    "takings.see": {**GROUP_ROLES, "EXE": VENUE, "SRM": VENUE, "MGT": VENUE},  # and enter
    "takings.link_till": {**GROUP_ROLES, "EXE": VENUE, "SRM": VENUE},
    "costs.see": {**SENIOR_COSTS, "MGT": DEPARTMENT},  # and enter
    "wages.see": SENIOR_COSTS,  # Sous Chef and above in a kitchen
    "costs.set_targets": SENIOR_COSTS,

    # Everyone sees their own work area's roster
    "rosters.see": SEE_ROSTERS,
    "rosters.change": CHANGE_ROSTERS,
    "timesheets.approve": CHANGE_ROSTERS,  # never their own

    # Everyone sees their venue's notices and their own work area's
    "notices.see": {**VENUE_LEADERS, "EXE": COMPANY, "SRM": VENUE},
    "notices.post_to_venue": {**VENUE_LEADERS, "EXE": COMPANY, "SRM": VENUE},
    "notices.post_to_work_area": {
        **VENUE_LEADERS, "EXE": COMPANY, "SRM": VENUE, "MGT": WORK_AREA, "DPM": WORK_AREA, "SDM": WORK_AREA},

    # Everyone sees the company's calendar, their venue's and their own work area's.
    # This is for other work areas' and venues' calendars, and follows the roster
    "calendars.see": SEE_ROSTERS,
    "calendars.change_company": {"ADM-EXE": COMPANY, "ADM-SRM": COMPANY},
    "calendars.change_venue": {"EXE": VENUE, "SRM": VENUE},
    "calendars.change_work_area": {"EXE": WORK_AREA, "SRM": WORK_AREA, "MGT": WORK_AREA},
    "calendars.change_invited": {"EXE": COMPANY},  # someone else's own calendar, once they've accepted an invitation

    # Everyone edits their own recipes. These are for recipes by people at lower levels.
    "recipes.edit": {"EXE": DEPARTMENT, "SRM": DEPARTMENT, "MGT": WORK_AREA, "DPM": WORK_AREA},
    "recipes.remove_from_venue": {"EXE": DEPARTMENT, "SRM": DEPARTMENT},  # by anyone

    # Everyone reads their own. These are for roles at lower levels, or every role with COMPANY.
    "job_descriptions.see": {
        **HR_ROLES, "EXE": COMPANY, "SRM": COMPANY_DEPARTMENT, "MGT": COMPANY_DEPARTMENT,
        "DPM": COMPANY_DEPARTMENT, "SDM": COMPANY_DEPARTMENT},
    "job_descriptions.write": {**HR_ROLES, "EXE": COMPANY, "SRM": COMPANY_DEPARTMENT, "MGT": COMPANY_DEPARTMENT},

    # Everyone sees their own payslips
    "payslips.issue": {  # and see and cancel
        "EXE": COMPANY,
        "ADM-SRM-101": COMPANY,  # Finance Director
        "ADM-MGT-101": COMPANY,  # Finance Manager
        "ADM-DPM-101": COMPANY,  # Finance Supervisor
        "ADM-DPM-108": COMPANY,  # Payroll Supervisor
        "ADM-EMP-104": COMPANY,  # Payroll Administrator
    },

    # Everyone sees who works in their own work area, and keeps their own contact details up to date
    "staff.see": SENIOR_MANAGEMENT,
    "staff.see_pay": {**VENUE_HEADS, "EXE": COMPANY},
    "staff.change": SENIOR_MANAGEMENT,  # people at lower levels
    "staff.change_own_record": {"EXE": COMPANY},  # nobody is above them to do it
    # The other venues someone leads
    "staff.set_venues": {"ADM-EXE": COMPANY, "FOH-EXE-303": COMPANY, "GSH-EXE-401": COMPANY},

    # Head Chefs, Venue Managers and the like look after Maestro across the company, as well as at their venues.
    # Chat starts on for these, and off for everyone else until a manager turns it on
    "maestro.use": {"EXE": COMPANY, "SRM": COMPANY, "MGT": COMPANY},
    "maestro.manage": {"EXE": COMPANY, "SRM": VENUE, "MGT": VENUE},  # people at lower levels
    "maestro.change_budget": {"EXE": COMPANY, "SRM": VENUE},
}


def level_rank(level: Optional[str]) -> int:
    """0 for employees and anyone without a role, up to 5 for executives."""
    return LEVELS.index(level) if level in LEVELS else 0


class Access:
    """What one person can do. Pass it a fresh staff record, so a change of role applies straight away."""

    def __init__(self, person: Dict[str, Any]):
        role_id = person.get("role_id")
        parts = role_id.split("-") if isinstance(role_id, str) else []
        is_real = len(parts) == 3 and parts[0] in DEPARTMENTS and parts[1] in LEVELS
        self.role_id, self.department, self.level = (role_id, parts[0], parts[1]) if is_real else ("", "", "")
        self.rank = level_rank(self.level)
        # Needs venue_id and other_venue_ids from the staff record
        self.venues = [v for v in (person.get("venue_id"), *(person.get("other_venue_ids") or [])) if v]

    def outranks(self, other: "Access") -> bool:
        return self.rank > other.rank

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
        return {self.department: DEPARTMENTS[self.department]} if scope else {}
