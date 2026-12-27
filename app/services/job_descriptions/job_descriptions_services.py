"""
Job descriptions: what each role in a company is expected to do.

| Who                                       | Reads                                  | Writes            |
|-------------------------------------------|----------------------------------------|-------------------|
| Executives (EXE) and HR_ROLES             | every role in the company              | the same          |
| Senior management, management (SRM, MGT)  | own role, lower levels in department   | those lower levels|
| Dept. and sub-dept. managers (DPM, SDM)   | own role, lower levels in department   | nothing           |
| Everyone else                             | own role                               | nothing           |

The department is the first part of a role ID, e.g. BOH in "BOH-SRM-201".
People confirm they've read their own. Those who can write a description also
see who has confirmed it.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from mongoengine.errors import NotUniqueError

from app.models.job_descriptions.job_descriptions_models import (
    JOB_TYPES, JobDescription, JobDescriptionConfirmation)
from app.utils.auth.auth_utils import USERS_COLLECTION, _get_db
from app.utils.onboarding.onboarding_helper_utils import load_role_mappings

SERVICE_NAMESPACE = "job_descriptions"
SERVICE_PRIORITY = 100

HR_ROLES = {"ADM-SRM-104", "ADM-MGT-106", "ADM-DPM-106"}  # HR Director, Manager and Supervisor
WRITERS = {"SRM", "MGT"}  # as well as EXE and HR_ROLES
# Role levels from lowest to highest
RANKS = {"EMP": 0, "SDM": 1, "DPM": 2, "MGT": 3, "SRM": 4, "EXE": 5}

STARTERS = Path(__file__).resolve().parents[2] / "data" / "job_descriptions.json"
MAX_LINE, MAX_SUMMARY, MAX_LINES = 300, 3000, 40
TEXTS = {"location": "The location", "supervisor": "Who they report to", "experience_summary": "The experience"}
LISTS = {"main_duties": "duties", "qualifications": "qualifications", "skills": "skills",
         "performance_goals": "goals"}
CONTENT = ("job_title", "job_type", "job_description", *TEXTS, *LISTS)

STAFF_FIELDS = {
    "_id": 0, "payroll_id": 1, "linking_id": 1, "first_name": 1, "last_name": 1, "preferred_name": 1,
    "role_id": 1, "role_name": 1, "company_id": 1, "company_name": 1,
}
ACTIVE = {"status": {"$ne": "inactive"}}


class NotAllowedError(Exception):
    """The signed-in user may not do this."""


def _parts(role_id: Any) -> List[str]:
    """The department and level in a role ID."""
    parts = role_id.split("-") if isinstance(role_id, str) else []
    return parts[:2] if len(parts) == 3 else ["", ""]


def _name(person: Dict[str, Any]) -> str:
    return " ".join(filter(None, [person.get("preferred_name") or person.get("first_name"), person.get("last_name")]))


def _text(value: Any, label: str, limit: int = MAX_LINE) -> str:
    value = "" if value is None else value
    if not isinstance(value, str) or len(value.strip()) > limit:
        raise ValueError(f"{label} can be up to {limit} characters")
    return value.strip()


class JobDescriptionService:
    """Job descriptions for one signed-in person."""

    def __init__(self, payroll_id: Optional[str]):
        self.db = _get_db()
        # Loaded each time, so a role change or deactivation applies straight away
        viewer = self.db[USERS_COLLECTION].find_one(
            {"payroll_id": payroll_id, **ACTIVE}, STAFF_FIELDS) if payroll_id else None
        if not viewer or not viewer.get("linking_id") or not viewer.get("company_id"):
            raise NotAllowedError("Your account isn't linked to an active staff record")
        self.viewer = viewer
        self.company_id = viewer["company_id"]
        self.role_id = viewer.get("role_id") or ""
        self.department, self.level = _parts(self.role_id)
        self.whole_company = self.level == "EXE" or self.role_id in HR_ROLES
        self.roles = {
            role["role_id"]: {"id": role["role_id"], "name": role["role"], "group": level}
            for levels in load_role_mappings().values() for level, roles in levels.items() for role in roles
        }

    # ----- Reading -----
    def get_overview(self) -> Dict[str, Any]:
        written = {d.role_id: d for d in JobDescription.objects(company_id=self.company_id)}
        in_use: Dict[str, int] = {}
        for person in self.db[USERS_COLLECTION].find({"company_id": self.company_id, **ACTIVE}, {"role_id": 1}):
            if isinstance(person.get("role_id"), str):
                in_use[person["role_id"]] = in_use.get(person["role_id"], 0) + 1
        mine = written.get(self.role_id)
        return {
            "mine": {
                "role_id": self.role_id,
                "role_name": self._role_name(self.role_id),
                "written": bool(mine),
                "confirmed": bool(mine) and self.viewer["linking_id"] in self._confirmations(mine),
            },
            "roles": [
                {**role, "written": role["id"] in written, "staff": in_use.get(role["id"], 0),
                 "can_edit": self._can_write(role["id"])}
                for role in self.roles.values() if self._is_over(role["id"])
            ],
        }

    def get(self, role_id: str) -> Dict[str, Any]:
        """One role's description, or what's needed to write it if there isn't one yet."""
        found = self._find(role_id)
        can_edit = self._can_write(role_id)
        result: Dict[str, Any] = {
            "role_id": role_id,
            "role_name": self._role_name(role_id),
            "company_name": self.viewer.get("company_name") or "",
            "is_mine": role_id == self.role_id,
            "can_edit": can_edit,
            "description": self._to_dict(found) if found else None,
        }
        confirmed = self._confirmations(found) if found else {}
        if result["is_mine"]:
            result["my_name"] = _name(self.viewer)
            result["confirmed_at"] = confirmed.get(self.viewer["linking_id"])
        if can_edit:
            result["job_types"] = list(JOB_TYPES)
            result["starters"] = self._starters(role_id)
            people = self.db[USERS_COLLECTION].find(
                {"company_id": self.company_id, "role_id": role_id, **ACTIVE}, STAFF_FIELDS)
            result["staff"] = sorted(
                ({"name": _name(p), "confirmed_at": confirmed.get(p.get("linking_id"))} for p in people),
                key=lambda p: p["name"].lower())
        return result

    def _find(self, role_id: str) -> Optional[JobDescription]:
        if role_id != self.role_id and not self._is_over(role_id):
            # The same answer whether or not the role exists
            raise LookupError("There's no job description here that you can see")
        return JobDescription.objects(company_id=self.company_id, role_id=role_id).first()

    def _starters(self, role_id: str) -> List[Dict[str, Any]]:
        """Descriptions to copy from: the samples, and others the viewer can see."""
        samples = json.loads(STARTERS.read_text(encoding="utf-8"))
        others = JobDescription.objects(company_id=self.company_id, role_id__ne=role_id).order_by("job_title")
        return [{**s, "name": f"Sample: {s['job_title']}"} for s in samples] + [
            {**self._content_of(d), "name": d.job_title}
            for d in others if d.role_id == self.role_id or self._is_over(d.role_id)]

    # ----- Changing -----
    def save(self, role_id: str, data: Any) -> Dict[str, Any]:
        found = self._find(role_id)
        if not self._can_write(role_id):
            raise NotAllowedError("You can't change this job description")
        content = self._check(data)
        # Someone else may have saved since this person opened the form
        if data.get("version") != (found.version if found else None):
            raise ValueError("Someone else has changed this job description. Copy your changes and reload the page.")
        if found and content == self._content_of(found):
            return self.get(role_id)
        details = {**content, "updated_by": _name(self.viewer), "updated_at": datetime.utcnow()}
        if not found:
            try:
                JobDescription(company_id=self.company_id, role_id=role_id, **details).save()
            except NotUniqueError:
                raise ValueError("Someone else has just written this job description. Reload the page.") from None
        elif not JobDescription.objects(id=found.id, version=found.version).update_one(
                inc__version=1, **{f"set__{k}": v for k, v in details.items()}):
            raise ValueError("Someone else has changed this job description. Copy your changes and reload the page.")
        return self.get(role_id)

    def confirm(self, role_id: str, data: Any) -> Dict[str, Any]:
        """The viewer confirms they've read and understood their own role's description."""
        found = self._find(role_id)
        if role_id != self.role_id:
            raise NotAllowedError("You can only confirm the job description for your own role")
        if not found:
            raise LookupError("There's no job description for your role yet")
        if not isinstance(data, dict) or data.get("version") != found.version:
            raise ValueError("This job description has changed. Reload the page and read it again.")
        try:
            JobDescriptionConfirmation(
                company_id=self.company_id, linking_id=self.viewer["linking_id"], role_id=role_id,
                version=found.version, content=self._content_of(found)).save()
        except NotUniqueError:
            pass  # already confirmed, for example in another tab
        return self.get(role_id)

    @staticmethod
    def _check(data: Any) -> Dict[str, Any]:
        if not isinstance(data, dict):
            raise ValueError("Missing job description")
        content: Dict[str, Any] = {
            "job_title": _text(data.get("job_title"), "The job title", 100),
            "job_type": data.get("job_type"),
            "job_description": _text(data.get("job_description"), "The summary", MAX_SUMMARY),
            **{field: _text(data.get(field), label) for field, label in TEXTS.items()},
        }
        if not content["job_title"]:
            raise ValueError("Enter a job title")
        if content["job_type"] not in JOB_TYPES:
            raise ValueError("Choose a job type")
        if not content["job_description"]:
            raise ValueError("Enter a summary of the role")
        for field, label in LISTS.items():
            lines = data.get(field) or []
            if not isinstance(lines, list) or len(lines) > MAX_LINES:
                raise ValueError(f"List up to {MAX_LINES} {label}")
            content[field] = [line for line in (_text(line, "Each line") for line in lines) if line]
        if not content["main_duties"]:
            raise ValueError("List at least one duty")
        return content

    # ----- Rules -----
    def _is_over(self, role_id: str) -> bool:
        """Whether the viewer looks after this role, so can read its description."""
        if role_id not in self.roles:
            return False
        if self.whole_company:
            return True
        department, level = _parts(role_id)
        return department == self.department and RANKS.get(self.level, 0) > RANKS.get(level, 0)

    def _can_write(self, role_id: str) -> bool:
        return self._is_over(role_id) and (self.whole_company or self.level in WRITERS)

    # ----- Output -----
    def _role_name(self, role_id: str) -> str:
        if role_id in self.roles:
            return self.roles[role_id]["name"]
        return self.viewer.get("role_name") or "" if role_id == self.role_id else ""

    @staticmethod
    def _confirmations(description: JobDescription) -> Dict[str, str]:
        """When each person confirmed the current version, by linking ID."""
        return {c.linking_id: f"{c.confirmed_at.isoformat()}Z" for c in JobDescriptionConfirmation.objects(
            company_id=description.company_id, role_id=description.role_id, version=description.version)}

    @staticmethod
    def _content_of(description: JobDescription) -> Dict[str, Any]:
        return {f: list(description[f]) if f in LISTS else description[f] for f in CONTENT}

    def _to_dict(self, description: JobDescription) -> Dict[str, Any]:
        return {
            **self._content_of(description),
            "version": description.version,
            "updated_by": description.updated_by,
            "updated_at": f"{description.updated_at.isoformat()}Z",
        }


SERVICE_EXPORTS = {"JobDescriptionService": JobDescriptionService}
