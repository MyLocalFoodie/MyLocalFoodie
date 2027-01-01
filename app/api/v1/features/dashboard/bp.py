"""Dashboard API. What it shows is in app/services/dashboard/dashboard_services.py."""
from flask import Blueprint, g, jsonify, request

from app.services.dashboard.dashboard_services import DashboardService, NotAllowedError
from app.utils.auth.decorators import require_auth

__bpname__ = "feature_dashboard"
__bpprefix__ = "/api/v1/dashboard"
__bptag__ = "Dashboard"
__bpdescription__ = "To-dos, who's working, the viewer's shifts and notices"

dashboard_bp = blueprint = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)


def get_blueprint() -> Blueprint:
    return dashboard_bp


@dashboard_bp.get("")
@require_auth
def get_dashboard():
    """Query: date=YYYY-MM-DD, today where the viewer is."""
    try:
        return jsonify(DashboardService(g.user.get("payroll_id")).get(request.args.get("date")))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except NotAllowedError as e:
        return jsonify({"error": str(e)}), 403
