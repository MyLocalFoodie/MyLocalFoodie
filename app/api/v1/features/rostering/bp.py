"""Rostering API. The rules are in app/services/rostering/rostering_services.py."""
import logging
from functools import wraps

from flask import Blueprint, g, jsonify, request

from app.services.rostering.rostering_services import NotAllowedError, RosterService
from app.utils.auth.decorators import require_auth

__bpname__ = "feature_rostering"
__bpprefix__ = "/api/v1/rostering"
__bptag__ = "Rostering"
__bpdescription__ = "Weekly rosters, shifts and days off"

logger = logging.getLogger(__name__)
rostering_bp = blueprint = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)


def get_blueprint() -> Blueprint:
    return rostering_bp


def roster_view(view):
    """Pass the view a RosterService for the signed-in person, and report errors as JSON."""
    @wraps(view)
    @require_auth
    def wrapper(**kwargs):
        try:
            return jsonify(view(RosterService(g.user.get("payroll_id")), **kwargs))
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        except NotAllowedError as e:
            return jsonify({"error": str(e)}), 403
        except LookupError as e:
            if type(e) is not LookupError:  # a KeyError or IndexError is a bug
                raise
            return jsonify({"error": str(e)}), 404
    return wrapper


@rostering_bp.get("/week")
@roster_view
def week(roster):
    """Query: start=YYYY-MM-DD, and optionally venue_id and work_area_id."""
    args = request.args
    return roster.get_week(args.get("start"), args.get("venue_id"), args.get("work_area_id"))


@rostering_bp.get("/my-week")
@roster_view
def my_week(roster):
    """Query: start=YYYY-MM-DD."""
    return roster.get_my_week(request.args.get("start"))


@rostering_bp.post("/shifts")
@roster_view
def create_shift(roster):
    """
    JSON: linking_id (or venue_id and work_area_id for an open shift), date, is_rdo,
    start_time, end_time, break_minutes, notes, status ("draft" or "published").
    """
    return roster.create_shift(request.get_json(silent=True))


@rostering_bp.put("/shifts/<shift_id>")
@roster_view
def update_shift(roster, shift_id):
    """JSON: the whole shift, as for POST /shifts."""
    return roster.update_shift(shift_id, request.get_json(silent=True))


@rostering_bp.delete("/shifts/<shift_id>")
@roster_view
def delete_shift(roster, shift_id):
    roster.delete_shift(shift_id)
    return {"success": True}
