"""Rostering and timesheets API. The rules are in app/services/rostering."""
import logging
from functools import wraps

from flask import Blueprint, g, jsonify, request

from app.services.rostering.rostering_services import NotAllowedError, RosterService
from app.services.rostering.timesheets_services import TimesheetService
from app.utils.auth.decorators import require_auth

__bpname__ = "feature_rostering"
__bpprefix__ = "/api/v1/rostering"
__bptag__ = "Rostering"
__bpdescription__ = "Weekly rosters, shifts, days off and timesheets"

logger = logging.getLogger(__name__)
rostering_bp = blueprint = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)


def get_blueprint() -> Blueprint:
    return rostering_bp


def view_with(service):
    """Pass the view this service for the signed-in person, and report errors as JSON."""
    def decorator(view):
        @wraps(view)
        @require_auth
        def wrapper(**kwargs):
            try:
                return jsonify(view(service(g.user.get("payroll_id")), **kwargs))
            except ValueError as e:
                return jsonify({"error": str(e)}), 400
            except NotAllowedError as e:
                return jsonify({"error": str(e)}), 403
            except LookupError as e:
                if type(e) is not LookupError:  # a KeyError or IndexError is a bug
                    raise
                return jsonify({"error": str(e)}), 404
        return wrapper
    return decorator


roster_view = view_with(RosterService)
timesheet_view = view_with(TimesheetService)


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


@rostering_bp.get("/timesheets")
@timesheet_view
def timesheets_week(timesheets):
    """Query: start=YYYY-MM-DD."""
    return timesheets.get_week(request.args.get("start"))


@rostering_bp.post("/timesheets")
@timesheet_view
def send_timesheet(timesheets):
    """JSON: shift_id (or date, if it wasn't rostered), start_time, end_time, break_minutes, notes."""
    return timesheets.send(request.get_json(silent=True))


@rostering_bp.put("/timesheets/<timesheet_id>")
@timesheet_view
def update_timesheet(timesheets, timesheet_id):
    """JSON: the whole timesheet, as for POST /timesheets."""
    return timesheets.update(timesheet_id, request.get_json(silent=True))


@rostering_bp.delete("/timesheets/<timesheet_id>")
@timesheet_view
def delete_timesheet(timesheets, timesheet_id):
    timesheets.delete(timesheet_id)
    return {"success": True}


@rostering_bp.post("/timesheets/approve")
@timesheet_view
def approve_timesheets(timesheets):
    """JSON: timesheets, a list of {id, version} as they were shown."""
    return timesheets.approve(request.get_json(silent=True))


@rostering_bp.post("/timesheets/<timesheet_id>/send-back")
@timesheet_view
def send_back_timesheet(timesheets, timesheet_id):
    """JSON: version and reason."""
    return timesheets.send_back(timesheet_id, request.get_json(silent=True))
