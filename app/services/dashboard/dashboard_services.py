"""
The dashboard: what one signed-in person needs to know today.

Everything comes from the roster, notes, job description, takings and costs services, so what each person
sees follows the rules there. Nothing is estimated or filled in when there's no data.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.models.roster.roster_models import DRAFT, PUBLISHED
from app.services.costs.costs_services import CostsService
from app.services.job_descriptions.job_descriptions_services import JobDescriptionService
from app.services.notes.notes_services import NotAllowedError as NotesNotAllowed
from app.services.notes.notes_services import NotesService
from app.services.rostering.rostering_services import NotAllowedError, RosterService
from app.services.rostering.timesheets_services import TimesheetService
from app.services.takings.takings_services import NotAllowedError as TakingsNotAllowed
from app.services.takings.takings_services import TakingsService

SERVICE_NAMESPACE = "dashboard"
SERVICE_PRIORITY = 100

MAX_NOTICES, MAX_NOTICE_TEXT = 4, 160


class DashboardService:
    """The dashboard for one signed-in person."""

    def __init__(self, payroll_id: Optional[str]):
        self.payroll_id = payroll_id
        self.roster = RosterService(payroll_id)
        try:
            self.notes: Optional[NotesService] = NotesService(payroll_id)
            self.jobs: Optional[JobDescriptionService] = JobDescriptionService(payroll_id)
        except NotesNotAllowed:  # a staff record with no linking ID has only a roster
            self.notes = self.jobs = None

    def get(self, today: Any) -> Dict[str, Any]:
        """`today` is the viewer's own date, YYYY-MM-DD, as the server may be in another time zone."""
        my_shifts = self.roster.get_my_week(today)["shifts"]
        try:
            week: Optional[Dict[str, Any]] = self.roster.get_week(today)
        except NotAllowedError:  # no venue or work area, so no roster to see
            week = None
        return {
            "to_do": self._to_do(week, today),
            "working": self._working(week, today) if week else None,
            "my_shifts": [
                {key: shift[key] for key in ("date", "is_rdo", "start_time", "end_time", "notes")}
                for shift in my_shifts
            ],
            "notices": self._notices(),
            "takings": self._figures(TakingsService, today),
            "costs": self._figures(CostsService, today),
        }

    def _figures(self, service: Any, today: str) -> Optional[Dict[str, Any]]:
        """Takings or costs. None for people who can't see them, and for companies with no venues."""
        try:
            return service(self.payroll_id).get_summary(today)
        except TakingsNotAllowed:
            return None

    def _to_do(self, week: Optional[Dict[str, Any]], today: str) -> List[Dict[str, Any]]:
        shifts = [s for s in week["shifts"] if s["can_edit"]] if week else []
        counts = {
            "open_shifts": sum(not s["linking_id"] for s in shifts),
            "draft_shifts": sum(bool(s["linking_id"]) and s["status"] == DRAFT for s in shifts),
        }
        if self.roster.viewer.get("linking_id"):
            counts.update(TimesheetService(self.payroll_id).get_to_do(today))
        if self.jobs:
            jobs = self.jobs.get_overview()
            counts["confirm_job_description"] = int(jobs["mine"]["written"] and not jobs["mine"]["confirmed"])
            counts["write_job_descriptions"] = sum(
                role["can_edit"] and role["staff"] > 0 and not role["written"] for role in jobs["roles"])
        return [{"kind": kind, "count": count} for kind, count in counts.items() if count]

    def _working(self, week: Dict[str, Any], today: str) -> List[Dict[str, Any]]:
        people = {person["linking_id"]: person for person in week["staff"]}
        return [
            {
                "name": people[shift["linking_id"]]["name"],
                "work_area": people[shift["linking_id"]]["work_area_name"],
                "start_time": shift["start_time"],
                "end_time": shift["end_time"],
                "me": shift["linking_id"] == self.roster.viewer.get("linking_id"),
            }
            for shift in week["shifts"]  # earliest first
            if shift["date"] == today and shift["status"] == PUBLISHED and not shift["is_rdo"]
            and shift["linking_id"] in people
        ]

    def _notices(self) -> List[Dict[str, Any]]:
        if not self.notes:
            return []
        notices = [
            {
                "title": note["title"],
                "text": note["text"] if len(note["text"]) <= MAX_NOTICE_TEXT
                else f"{note['text'][:MAX_NOTICE_TEXT].rstrip()}…",
                "author": note["author"],
                "board": board["name"],
                "created_at": note["created_at"],
            }
            for board in self.notes.get_notes()["boards"] for note in board["notes"]
        ]
        return sorted(notices, key=lambda n: n["created_at"], reverse=True)[:MAX_NOTICES]


SERVICE_EXPORTS = {"DashboardService": DashboardService}
