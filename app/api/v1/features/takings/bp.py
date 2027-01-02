"""Takings API. The rules are in app/services/takings/takings_services.py."""
from functools import wraps

from flask import Blueprint, g, jsonify, request

from app.services.takings.spreadsheets import MAX_BYTES
from app.services.takings.takings_services import NotAllowedError, TakingsService
from app.services.takings.tills import TillError
from app.utils.auth.decorators import require_auth

__bpname__ = "feature_takings"
__bpprefix__ = "/api/v1/takings"
__bptag__ = "Takings"
__bpdescription__ = "What each venue took, and the till it's linked to"

takings_bp = blueprint = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)


def get_blueprint() -> Blueprint:
    return takings_bp


@takings_bp.after_request
def do_not_store(response):
    """Keep takings out of the browser's cache, for shared computers."""
    response.headers["Cache-Control"] = "no-store"
    return response


def takings_view(view):
    """Pass the view a TakingsService for the signed-in person, and report errors as JSON."""
    @wraps(view)
    @require_auth
    def wrapper(**kwargs):
        try:
            return jsonify(view(TakingsService(g.user.get("payroll_id")), **kwargs))
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        except NotAllowedError as e:
            return jsonify({"error": str(e)}), 403
        except TillError as e:
            return jsonify({"error": str(e)}), e.status
        except LookupError as e:
            if type(e) is not LookupError:  # a KeyError or IndexError is a bug
                raise
            return jsonify({"error": str(e)}), 404
    return wrapper


@takings_bp.get("")
@takings_view
def get_overview(takings):
    return takings.get_overview(request.args.get("date"), request.args.get("venue_id"))


@takings_bp.put("/days/<date>")
@takings_view
def enter_day(takings, date):
    return takings.enter(date, request.get_json(silent=True))


@takings_bp.delete("/days/<date>")
@takings_view
def remove_day(takings, date):
    return takings.remove(date, request.args.get("venue_id"))


@takings_bp.post("/spreadsheet")
@takings_view
def read_spreadsheet(takings):
    """Without save=1, only shows what the file would change."""
    file = request.files.get("file")
    if not file:
        raise ValueError("Choose a file")
    form = request.form
    return takings.read_spreadsheet(
        file.filename or "", file.read(MAX_BYTES + 1), form.get("venue_id"),
        form.get("date_column"), form.get("amount_column"), form.get("save") == "1",
        form.get("food_columns"), form.get("drinks_columns"))


@takings_bp.post("/till/start")
@takings_view
def start_link(takings):
    return takings.start_link(request.get_json(silent=True))


@takings_bp.post("/till/finish")
@takings_view
def finish_link(takings):
    return takings.finish_link(request.get_json(silent=True))


@takings_bp.post("/till/update")
@takings_view
def update_from_till(takings):
    return takings.update_from_till(request.get_json(silent=True))


@takings_bp.put("/till")
@takings_view
def choose_location(takings):
    return takings.choose_location(request.get_json(silent=True))


@takings_bp.delete("/till")
@takings_view
def unlink(takings):
    return takings.unlink(request.args.get("venue_id"))
