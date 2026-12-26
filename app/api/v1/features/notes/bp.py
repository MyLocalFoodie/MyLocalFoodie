"""Notes API. The rules are in app/services/notes/notes_services.py."""
from functools import wraps

from flask import Blueprint, g, jsonify, request

from app.services.notes.notes_services import NotAllowedError, NotesService
from app.utils.auth.decorators import require_auth

__bpname__ = "feature_notes"
__bpprefix__ = "/api/v1/notes"
__bptag__ = "Notes"
__bpdescription__ = "Private notes, and venue and work area notice boards"

notes_bp = blueprint = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)


def get_blueprint() -> Blueprint:
    return notes_bp


def notes_view(view):
    """Pass the view a NotesService for the signed-in person, and report errors as JSON."""
    @wraps(view)
    @require_auth
    def wrapper(**kwargs):
        try:
            return jsonify(view(NotesService(g.user.get("payroll_id")), **kwargs))
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        except NotAllowedError as e:
            return jsonify({"error": str(e)}), 403
        except LookupError as e:
            if type(e) is not LookupError:  # a KeyError or IndexError is a bug
                raise
            return jsonify({"error": str(e)}), 404
    return wrapper


@notes_bp.get("")
@notes_view
def get_notes(notes):
    """Query: optionally venue_id, for people who can see more than one venue."""
    return notes.get_notes(request.args.get("venue_id"))


@notes_bp.post("")
@notes_view
def create_note(notes):
    """
    JSON: title, text, and scope: "personal", "venue" (with venue_id) or
    "work_area" (with venue_id and work_area_id).
    """
    return notes.create_note(request.get_json(silent=True))


@notes_bp.put("/<note_id>")
@notes_view
def update_note(notes, note_id):
    """JSON: title and text."""
    return notes.update_note(note_id, request.get_json(silent=True))


@notes_bp.delete("/<note_id>")
@notes_view
def delete_note(notes, note_id):
    notes.delete_note(note_id)
    return {"success": True}
