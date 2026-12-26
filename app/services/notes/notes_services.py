"""
Notes: private notes, and notice boards for venues and work areas.

Private notes are only ever visible to the person who wrote them.

| Role level                             | Reads and posts on                               |
|----------------------------------------|--------------------------------------------------|
| Executive (EXE)                        | every board in the company                       |
| Senior management (SRM)                | their venue's board and all its work areas       |
| Management (MGT)                       | their venue's board and their own work area      |
| Dept. and sub-dept. managers (DPM/SDM) | their own work area; their venue's is read only  |
| Everyone else                          | reads their venue's and their own work area's    |

Anyone who can post on a board can also edit and delete the notices on it.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from bson import ObjectId
from bson.errors import InvalidId

from app.models.business_entities.companies_models import BusinessEntity
from app.models.business_entities.venues_models import Venue
from app.models.notes.notes_models import PERSONAL, VENUE, WORK_AREA, Note
from app.utils.auth.auth_utils import USERS_COLLECTION, _get_db

SERVICE_NAMESPACE = "notes"
SERVICE_PRIORITY = 100

VENUE_EDITORS = {"SRM", "MGT"}
WORK_AREA_EDITORS = {"MGT", "DPM", "SDM"}
MAX_TITLE, MAX_TEXT = 100, 5000

STAFF_FIELDS = {
    "_id": 0, "payroll_id": 1, "linking_id": 1, "first_name": 1, "last_name": 1, "preferred_name": 1,
    "role_id": 1, "company_id": 1, "venue_id": 1, "venue_name": 1, "work_area_id": 1, "work_area_name": 1,
}


class NotAllowedError(Exception):
    """The signed-in user may not do this."""


class NotesService:
    """Notes for one signed-in person."""

    def __init__(self, payroll_id: Optional[str]):
        self.db = _get_db()
        # Loaded each time, so a role change or deactivation applies straight away
        viewer = self.db[USERS_COLLECTION].find_one(
            {"payroll_id": payroll_id, "status": {"$ne": "inactive"}}, STAFF_FIELDS) if payroll_id else None
        if not viewer or not viewer.get("linking_id") or not viewer.get("company_id"):
            raise NotAllowedError("Your account isn't linked to an active staff record")
        self.viewer = viewer
        self.level = ((viewer.get("role_id") or "").split("-") + [""])[1]
        self.name = " ".join(filter(None, [
            viewer.get("preferred_name") or viewer.get("first_name"), viewer.get("last_name")]))

    # ----- Reading -----
    def get_notes(self, venue_id: Optional[str] = None) -> Dict[str, Any]:
        """The viewer's private notes, and the boards they can see at one venue."""
        venues, areas = self._places()
        venue_id = venue_id or self.viewer.get("venue_id") or next(iter(venues), None)
        if venue_id and venue_id not in venues:
            raise NotAllowedError("You can't see that venue's notice board")

        boards = []
        if venue_id:
            boards.append(self._board(VENUE, venues[venue_id], venue_id))
            boards += [
                self._board(WORK_AREA, name, venue_id, area_id)
                for (area_venue, area_id), name in areas.items() if area_venue == venue_id
            ]
        personal = Note.objects(scope=PERSONAL, author_id=self.viewer["linking_id"])
        return {
            "personal": [self._to_dict(n) for n in personal.order_by("-updated_at")],
            "venue_id": venue_id,
            "venues": [{"id": k, "name": v} for k, v in venues.items()],
            "boards": boards,
        }

    def _board(self, scope: str, name: str, venue_id: str, work_area_id: Optional[str] = None) -> Dict[str, Any]:
        notes = Note.objects(
            scope=scope, company_id=self.viewer["company_id"], venue_id=venue_id, work_area_id=work_area_id)
        return {
            "scope": scope, "name": name, "venue_id": venue_id, "work_area_id": work_area_id,
            "can_edit": self._can_edit_board(scope, venue_id, work_area_id),
            "notes": [self._to_dict(n) for n in notes.order_by("-created_at")],
        }

    # ----- Changing -----
    def create_note(self, data: Any) -> Dict[str, Any]:
        content = self._content(data)
        scope = data.get("scope")
        place: Dict[str, Any] = {}
        if scope in (VENUE, WORK_AREA):
            venue_id = data.get("venue_id")
            area_id = data.get("work_area_id") if scope == WORK_AREA else None
            venues, areas = self._places()
            # Compared as lists, because what was sent might not be a string
            known = (venue_id, area_id) in list(areas) if scope == WORK_AREA else venue_id in list(venues)
            if not known or not self._can_edit_board(scope, venue_id, area_id):
                raise NotAllowedError("You can't post on that notice board")
            place = {"venue_id": venue_id, "work_area_id": area_id}
        elif scope != PERSONAL:
            raise ValueError("Choose where to put the note")
        note = Note(
            scope=scope, author_id=self.viewer["linking_id"], author_name=self.name,
            company_id=self.viewer["company_id"], **place, **content).save()
        return self._to_dict(note)

    def update_note(self, note_id: str, data: Any) -> Dict[str, Any]:
        note = self._get_editable(note_id)
        for field, value in self._content(data).items():
            setattr(note, field, value)
        note.editor_name = self.name
        note.updated_at = datetime.utcnow()
        note.save()
        return self._to_dict(note)

    def delete_note(self, note_id: str) -> None:
        self._get_editable(note_id).delete()

    def _get_editable(self, note_id: str) -> Note:
        try:
            note = Note.objects(id=ObjectId(note_id)).first()
        except InvalidId:
            note = None
        # Someone else's private note gets the same answer as one that doesn't exist
        if not note or not self._can_see(note):
            raise LookupError("This note no longer exists. Reload the page.")
        if note.scope != PERSONAL and not self._can_edit_board(note.scope, note.venue_id, note.work_area_id):
            raise NotAllowedError("You can't change this notice")
        return note

    @staticmethod
    def _content(data: Any) -> Dict[str, str]:
        if not isinstance(data, dict):
            raise ValueError("Missing note details")
        title, text = data.get("title"), data.get("text") or ""
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Enter a title")
        if len(title.strip()) > MAX_TITLE:
            raise ValueError(f"Titles can be up to {MAX_TITLE} characters")
        if not isinstance(text, str) or len(text.strip()) > MAX_TEXT:
            raise ValueError(f"Notes can be up to {MAX_TEXT} characters")
        return {"title": title.strip(), "text": text.strip()}

    # ----- Rules -----
    def _can_see(self, note: Note) -> bool:
        if note.scope == PERSONAL:
            return note.author_id == self.viewer["linking_id"]
        return note.company_id == self.viewer["company_id"] and self._sees_board(note.venue_id, note.work_area_id)

    def _sees_board(self, venue_id: str, work_area_id: Optional[str]) -> bool:
        if self.level == "EXE":
            return True
        if not venue_id or venue_id != self.viewer.get("venue_id"):
            return False
        return not work_area_id or self.level == "SRM" or work_area_id == self.viewer.get("work_area_id")

    def _can_edit_board(self, scope: str, venue_id: str, work_area_id: Optional[str]) -> bool:
        """Only for boards in the viewer's own company."""
        if not self._sees_board(venue_id, work_area_id):
            return False
        if self.level in ("EXE", "SRM"):
            return True
        return self.level in (VENUE_EDITORS if scope == VENUE else WORK_AREA_EDITORS)

    # ----- Places -----
    def _places(self) -> Tuple[Dict[str, str], Dict[Tuple[str, str], str]]:
        """The venues and work areas in the viewer's company whose boards they can see."""
        venues: Dict[str, str] = {}
        areas: Dict[Tuple[str, str], str] = {}

        def add(venue_id: Any, venue_name: Any, work_area_id: Any, work_area_name: Any) -> None:
            if venue_id and self._sees_board(venue_id, None):
                venues.setdefault(venue_id, venue_name or venue_id)
                if work_area_id and self._sees_board(venue_id, work_area_id):
                    areas.setdefault((venue_id, work_area_id), work_area_name or work_area_id)

        for venue in self._company_venues():
            add(venue.get("venue_id"), venue.get("venue_name"), None, None)
            for area in venue.get("workareas") or []:
                add(venue.get("venue_id"), venue.get("venue_name"), area.get("work_area_id"), area.get("work_area_name"))
        # Staff records too, as not every company was set up through onboarding
        for person in self.db[USERS_COLLECTION].find({"company_id": self.viewer["company_id"]}, STAFF_FIELDS):
            add(*(person.get(f) for f in ("venue_id", "venue_name", "work_area_id", "work_area_name")))
        return (
            dict(sorted(venues.items(), key=lambda v: v[1])),
            dict(sorted(areas.items(), key=lambda a: a[1])),
        )

    def _company_venues(self) -> List[Dict[str, Any]]:
        company = self.db[BusinessEntity._get_collection_name()].find_one(
            {"company_id": self.viewer["company_id"]}, {"venues": 1})
        references = [getattr(v, "id", v) for v in (company or {}).get("venues") or []]
        if not references:
            return []
        return list(self.db[Venue._get_collection_name()].find({"_id": {"$in": references}}))

    @staticmethod
    def _to_dict(note: Note) -> Dict[str, Any]:
        return {
            "id": str(note.id),
            "title": note.title,
            "text": note.text,
            "author": note.author_name,
            "editor": note.editor_name,
            "created_at": f"{note.created_at.isoformat()}Z",
            "updated_at": f"{note.updated_at.isoformat()}Z",
        }


SERVICE_EXPORTS = {"NotesService": NotesService}
