"""
Staff profiles: seeing and changing people's details and photos.

| Who                             | Contact details and photo | Name, birth date and work details |
|---------------------------------|---------------------------|-----------------------------------|
| Yourself                        | change                    | see (executives: change)          |
| Executive and senior management | change for lower levels, see for everyone else in the company |  |
| Everyone else                   | nobody else's             | nobody else's                     |

Head Chefs, Chefs de Cuisine, Sous Chefs, Venue Managers and Restaurant Managers only see and change people at the venues they lead.

Who can do this is in app/modules/auth/permissions_system_module.py. Group executives also choose which other venues someone leads, such as a Head Chef at two of them.
That person then sees rosters, notices, takings and costs at each one, as far as their role allows.

Roles, main venues and pay aren't changed here, because they decide access and wages.
"""
from __future__ import annotations

from app.clock import utc_naive
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from bson.binary import Binary

from app.modules.auth import Access
from app.utils.auth.auth_utils import USERS_COLLECTION, _get_db
from app.utils.onboarding.phoneNumber_validator_utils import normalize_aus_phone_number

SERVICE_NAMESPACE = "profiles"
SERVICE_PRIORITY = 100

EMPLOYEES_COLLECTION = "employee"  # the onboarding record, which repeats these details
PHOTOS_COLLECTION = "staff_photos"
MAX_PHOTO_BYTES = 2 * 1024 * 1024
PHOTO_TYPES = {b"\xff\xd8\xff": "image/jpeg", b"\x89PNG\r\n\x1a\n": "image/png"}

EMPLOYMENT_TYPES = ("full time", "part time", "casual")

# field -> (label, shortest, longest), as the staff models require
TEXT_FIELDS = {
    "preferred_name": ("Preferred name", 0, 50),
    "address": ("Address", 5, 200),
    "suburb": ("Suburb", 2, 50),
    "state": ("State", 2, 50),
    "first_name": ("First name", 1, 50),
    "last_name": ("Last name", 1, 50),
}
CONTACT_FIELDS = {"preferred_name", "address", "suburb", "state", "post_code", "personal_contact", "next_of_kin"}
RECORD_FIELDS = {"first_name", "last_name", "date_of_birth", "hired_date", "employment_type"}
IN_EMPLOYMENT = {"hired_date", "employment_type"}

STORED_FIELDS = {
    "_id": 0, "payroll_id": 1, "company_id": 1, "role_id": 1, "role_name": 1, "venue_id": 1, "venue_name": 1, "other_venue_ids": 1,
    "work_area_name": 1, "work_email": 1, "first_name": 1, "last_name": 1, "preferred_name": 1,
    "date_of_birth": 1, "address": 1, "suburb": 1, "state": 1, "post_code": 1, "personal_contact": 1,
    "next_of_kin": 1, "employment_details.hired_date": 1, "employment_details.employment_type": 1,
}


class NotAllowedError(Exception):
    """The signed-in user may not do this."""


def _text(value: Any, label: str, shortest: int, longest: int) -> str:
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ValueError(f"{label} must be text")
    value = " ".join(value.split())
    if not value and shortest:
        raise ValueError(f"Enter the {label.lower()}")
    if not shortest <= len(value) <= longest:
        raise ValueError(f"{label} must be {shortest} to {longest} characters")
    return value


def _phone(value: Any, label: str) -> str:
    phone = normalize_aus_phone_number(value) if isinstance(value, str) else None
    if not phone:
        raise ValueError(f"{label} must be a valid Australian phone number")
    return phone


def _date(value: Any, label: str, latest: datetime) -> datetime:
    try:
        date = datetime.strptime(value, "%Y-%m-%d")
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a date") from None
    if not datetime(1900, 1, 1) <= date <= latest:
        raise ValueError(f"Check the {label.lower()}")
    return date


class ProfilesService:
    """Profiles, for one signed-in person."""

    def __init__(self, payroll_id: Optional[str]):
        self.db = _get_db()
        # Loaded each time, so a role change or deactivation applies straight away
        viewer = self.db[USERS_COLLECTION].find_one(
            {"payroll_id": payroll_id, "status": {"$ne": "inactive"}}, STORED_FIELDS) if payroll_id else None
        if not viewer or not viewer.get("company_id"):
            raise NotAllowedError("Your account isn't linked to an active staff record")
        self.viewer = viewer
        self.access = Access(viewer)

    # ----- Reading -----
    def get_profile(self, payroll_id: Optional[str] = None) -> Dict[str, Any]:
        """One person's details, or the viewer's own."""
        return self._to_dict(self._find(payroll_id))

    def get_photo(self, payroll_id: str) -> Tuple[bytes, str]:
        photo = self.db[PHOTOS_COLLECTION].find_one({"_id": self._find(payroll_id)["payroll_id"]})
        if not photo:
            raise LookupError("There's no photo")
        return bytes(photo["data"]), photo["type"]

    # ----- Changing -----
    def update_profile(self, payroll_id: str, data: Any) -> Dict[str, Any]:
        """Change the fields that were sent, and leave the rest."""
        person = self._find(payroll_id)
        if not isinstance(data, dict) or not data:
            raise ValueError("There's nothing to save")
        if set(data) - CONTACT_FIELDS - RECORD_FIELDS - {"other_venue_ids"}:
            raise ValueError("Some of those details can't be changed here")
        if (data.keys() & CONTACT_FIELDS and not self._can_edit_contact(person)) or (
                data.keys() & RECORD_FIELDS and not self._can_edit_record(person)):
            raise NotAllowedError("You can't change those details")
        if "other_venue_ids" in data and not self._can_set_venues(person):
            raise NotAllowedError("You can't change which venues this person leads")

        changes = {}
        for field, value in data.items():
            path = f"employment_details.{field}" if field in IN_EMPLOYMENT else field
            changes[path] = self._other_venues(person, value) if field == "other_venue_ids" else self._clean(field, value)
        if data.keys() & IN_EMPLOYMENT and not isinstance(person.get("employment_details"), dict):
            raise ValueError("This person has no employment record to change")

        changes.update(updated_at=utc_naive(), updated_by=self.viewer["payroll_id"])
        who = {"payroll_id": person["payroll_id"], "company_id": person["company_id"]}
        self.db[EMPLOYEES_COLLECTION].update_one(who, {"$set": changes})
        self.db[USERS_COLLECTION].update_one(who, {"$set": changes})
        return self.get_profile(person["payroll_id"])

    def save_photo(self, payroll_id: str, data: bytes) -> Dict[str, Any]:
        person = self._find(payroll_id)
        if not self._can_edit_contact(person):
            raise NotAllowedError("You can't change that photo")
        if len(data) > MAX_PHOTO_BYTES:
            raise ValueError("The photo must be smaller than 2 MB")
        # The file's own first bytes, because its name and stated type can be wrong
        kind = next((kind for start, kind in PHOTO_TYPES.items() if data.startswith(start)), None)
        if not kind:
            raise ValueError("The photo must be a JPEG or PNG")
        self.db[PHOTOS_COLLECTION].replace_one(
            {"_id": person["payroll_id"]},
            {"_id": person["payroll_id"], "company_id": person["company_id"], "data": Binary(data), "type": kind,
             "updated_at": utc_naive(), "updated_by": self.viewer["payroll_id"]},
            upsert=True)
        return self._to_dict(person)

    def delete_photo(self, payroll_id: str) -> Dict[str, Any]:
        person = self._find(payroll_id)
        if not self._can_edit_contact(person):
            raise NotAllowedError("You can't change that photo")
        self.db[PHOTOS_COLLECTION].delete_one({"_id": person["payroll_id"]})
        return self._to_dict(person)

    # ----- Rules -----
    def _find(self, payroll_id: Optional[str]) -> Dict[str, Any]:
        payroll_id = payroll_id or self.viewer["payroll_id"]
        if payroll_id != self.viewer["payroll_id"] and not self.access.can("staff.see"):
            raise NotAllowedError("You can only see your own profile")
        person = self._load(payroll_id)
        if not self._is_self(person) and not self.access.whole_company("staff.see") \
                and person.get("venue_id") not in self.access.venues:
            raise NotAllowedError("You can only see people at the venues you lead")
        return person

    def _load(self, payroll_id: str) -> Dict[str, Any]:
        person = self.db[USERS_COLLECTION].find_one(
            {"payroll_id": payroll_id, "company_id": self.viewer["company_id"]}, STORED_FIELDS)
        if not person:
            raise LookupError("That person wasn't found")
        return person

    def _is_self(self, person: Dict[str, Any]) -> bool:
        return person["payroll_id"] == self.viewer["payroll_id"]

    def _is_above(self, person: Dict[str, Any]) -> bool:
        return self.access.can("staff.change") and self.access.outranks(Access(person))

    def _can_edit_contact(self, person: Dict[str, Any]) -> bool:
        return self._is_self(person) or self._is_above(person)

    def _can_edit_record(self, person: Dict[str, Any]) -> bool:
        # Nobody ranks above an executive, so they keep their own record up to date
        return self._is_above(person) or (self._is_self(person) and self.access.can("staff.change_own_record"))

    def _can_set_venues(self, person: Dict[str, Any]) -> bool:
        """Only for people whose role is about the venues they lead."""
        theirs = Access(person)
        return (self.access.can("staff.set_venues") and bool(person.get("venue_id"))
                and theirs.can("takings.see") and not theirs.whole_company("takings.see"))

    def _company_venues(self) -> Dict[str, str]:
        people = self.db[USERS_COLLECTION].find(
            {"company_id": self.viewer["company_id"], "venue_id": {"$nin": [None, ""]}}, {"venue_id": 1, "venue_name": 1})
        return dict(sorted({p["venue_id"]: p.get("venue_name") or p["venue_id"] for p in people}.items(), key=lambda v: v[1].lower()))

    def _other_venues(self, person: Dict[str, Any], chosen: Any) -> List[str]:
        venues = self._company_venues()
        if not isinstance(chosen, list) or not all(isinstance(v, str) and v in venues for v in chosen):
            raise ValueError("Choose from your company's venues")
        return sorted(set(chosen) - {person["venue_id"]})

    # ----- Helpers -----
    @staticmethod
    def _clean(field: str, value: Any) -> Any:
        if field in TEXT_FIELDS:
            return _text(value, *TEXT_FIELDS[field]) or None
        if field == "post_code":
            value = _text(value, "Postcode", 4, 4)
            if not (value.isascii() and value.isdigit()):
                raise ValueError("Postcode must be 4 digits")
            return value
        if field == "personal_contact":
            return _phone(value, "Mobile")
        if field == "next_of_kin":
            if not isinstance(value, dict):
                raise ValueError("Enter the emergency contact's name, relationship and phone")
            return {
                "name": _text(value.get("name"), "Emergency contact's name", 1, 100),
                "relationship": _text(value.get("relationship"), "Emergency contact's relationship", 1, 50),
                "contact": _phone(value.get("contact"), "Emergency contact's phone"),
            }
        if field == "date_of_birth":
            return _date(value, "Date of birth", utc_naive())
        if field == "hired_date":
            return _date(value, "Start date", utc_naive() + timedelta(days=366))
        if value not in EMPLOYMENT_TYPES:
            raise ValueError("Choose full time, part time or casual")
        return value

    def _venue_details(self, person: Dict[str, Any]) -> Dict[str, Any]:
        others = person.get("other_venue_ids") or []
        can_set = self._can_set_venues(person)
        names = self._company_venues() if others or can_set else {}
        return {
            "other_venues": [{"id": v, "name": names[v]} for v in others if v in names],
            "can_set_venues": can_set,
            "venue_choices": [{"id": v, "name": name} for v, name in names.items() if v != person.get("venue_id")] if can_set else [],
        }

    def _to_dict(self, person: Dict[str, Any]) -> Dict[str, Any]:
        job = person.get("employment_details") or {}
        kin = person.get("next_of_kin") or {}
        photo = self.db[PHOTOS_COLLECTION].find_one({"_id": person["payroll_id"]}, {"updated_at": 1})

        def day(value: Any) -> str:
            return value.strftime("%Y-%m-%d") if isinstance(value, datetime) else str(value or "")[:10]

        return {
            **{field: person.get(field) or "" for field in (
                "payroll_id", "role_name", "venue_name", "work_area_name", "work_email", "first_name",
                "last_name", "preferred_name", "address", "suburb", "state", "post_code", "personal_contact")},
            "next_of_kin": {field: kin.get(field) or "" for field in ("name", "relationship", "contact")},
            "date_of_birth": day(person.get("date_of_birth")),
            "hired_date": day(job.get("hired_date")),
            "employment_type": (job.get("employment_type") or "").lower().replace("-", " "),
            # Changes with each new photo, so the page shows the latest one
            "photo": int(photo["updated_at"].timestamp() * 1000) if photo else None,
            **self._venue_details(person),
            "is_self": self._is_self(person),
            "can_edit_contact": self._can_edit_contact(person),
            "can_edit_record": self._can_edit_record(person),
        }


SERVICE_EXPORTS = {"ProfilesService": ProfilesService}
