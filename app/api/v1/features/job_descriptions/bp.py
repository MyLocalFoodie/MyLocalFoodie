"""Job descriptions API. The rules are in app/services/job_descriptions/job_descriptions_services.py."""
from functools import wraps

from flask import Blueprint, g, jsonify, request

from app.services.job_descriptions.job_descriptions_services import JobDescriptionService, NotAllowedError
from app.utils.auth.decorators import require_auth

__bpname__ = "feature_job_descriptions"
__bpprefix__ = "/api/v1/job-descriptions"
__bptag__ = "Job descriptions"
__bpdescription__ = "Read, write and confirm the job descriptions for a company's roles"

job_descriptions_bp = blueprint = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)


def get_blueprint() -> Blueprint:
    return job_descriptions_bp


def job_descriptions_view(view):
    """Pass the view a JobDescriptionService for the signed-in person, and report errors as JSON."""
    @wraps(view)
    @require_auth
    def wrapper(**kwargs):
        try:
            return jsonify(view(JobDescriptionService(g.user.get("payroll_id")), **kwargs))
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        except NotAllowedError as e:
            return jsonify({"error": str(e)}), 403
        except LookupError as e:
            if type(e) is not LookupError:  # a KeyError or IndexError is a bug
                raise
            return jsonify({"error": str(e)}), 404
    return wrapper


@job_descriptions_bp.get("")
@job_descriptions_view
def get_overview(job_descriptions):
    return job_descriptions.get_overview()


@job_descriptions_bp.get("/<role_id>")
@job_descriptions_view
def get_one(job_descriptions, role_id):
    return job_descriptions.get(role_id)


@job_descriptions_bp.put("/<role_id>")
@job_descriptions_view
def save(job_descriptions, role_id):
    """
    JSON: job_title, job_type, location, supervisor, job_description, experience_summary,
    main_duties [], qualifications [], skills [], performance_goals [], and the version being
    changed (null for a new one).
    """
    return job_descriptions.save(role_id, request.get_json(silent=True))


@job_descriptions_bp.post("/<role_id>/confirm")
@job_descriptions_view
def confirm(job_descriptions, role_id):
    """JSON: the version that was read."""
    return job_descriptions.confirm(role_id, request.get_json(silent=True))
