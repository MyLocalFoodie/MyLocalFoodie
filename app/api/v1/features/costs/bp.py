"""Costs API. The rules are in app/services/costs/costs_services.py."""
from functools import wraps

from flask import Blueprint, g, jsonify, request

from app.services.costs.costs_services import CostsService
from app.services.takings.spreadsheets import MAX_BYTES
from app.services.takings.takings_services import NotAllowedError
from app.utils.auth.decorators import require_auth

__bpname__ = "feature_costs"
__bpprefix__ = "/api/v1/costs"
__bptag__ = "Costs"
__bpdescription__ = "What each venue spends, against its targets"

costs_bp = blueprint = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)


def get_blueprint() -> Blueprint:
    return costs_bp


@costs_bp.after_request
def do_not_store(response):
    """Keep costs out of the browser's cache, for shared computers."""
    response.headers["Cache-Control"] = "no-store"
    return response


def costs_view(view):
    """Pass the view a CostsService for the signed-in person, and report errors as JSON."""
    @wraps(view)
    @require_auth
    def wrapper(**kwargs):
        try:
            return jsonify(view(CostsService(g.user.get("payroll_id")), **kwargs))
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        except NotAllowedError as e:
            return jsonify({"error": str(e)}), 403
        except LookupError as e:
            if type(e) is not LookupError:  # a KeyError or IndexError is a bug
                raise
            return jsonify({"error": str(e)}), 404
    return wrapper


@costs_bp.get("")
@costs_view
def get_overview(costs):
    return costs.get_overview(request.args.get("date"), request.args.get("venue_id"))


@costs_bp.post("/entries")
@costs_view
def enter_cost(costs):
    return costs.enter(request.get_json(silent=True))


@costs_bp.put("/entries/<cost_id>")
@costs_view
def change_cost(costs, cost_id):
    return costs.change(cost_id, request.get_json(silent=True))


@costs_bp.delete("/entries/<cost_id>")
@costs_view
def remove_cost(costs, cost_id):
    return costs.remove(cost_id)


@costs_bp.post("/spreadsheet")
@costs_view
def read_spreadsheet(costs):
    """Without save=1, only shows what the file would add."""
    file = request.files.get("file")
    if not file:
        raise ValueError("Choose a file")
    return costs.read_spreadsheet(
        file.filename or "", file.read(MAX_BYTES + 1), request.form.to_dict(), request.form.get("save") == "1")


@costs_bp.delete("/imports/<import_id>")
@costs_view
def remove_import(costs, import_id):
    return costs.remove_import(import_id, request.args.get("venue_id"))


@costs_bp.put("/targets")
@costs_view
def set_targets(costs):
    return costs.set_targets(request.get_json(silent=True))
