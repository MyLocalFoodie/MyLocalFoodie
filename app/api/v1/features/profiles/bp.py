"""Profiles API. The rules are in app/services/profiles/profiles_services.py."""
from functools import wraps

from flask import Blueprint, Response, g, jsonify, request, session

from app.services.profiles.profiles_services import MAX_PHOTO_BYTES, NotAllowedError, ProfilesService
from app.utils.auth.decorators import require_auth

__bpname__ = "feature_profiles"
__bpprefix__ = "/api/v1/profiles"
__bptag__ = "Profiles"
__bpdescription__ = "Staff details and photos"

profiles_bp = blueprint = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)


def get_blueprint() -> Blueprint:
    return profiles_bp


def profiles_view(view):
    """Pass the view a ProfilesService for the signed-in person, and report errors as JSON."""
    @wraps(view)
    @require_auth
    def wrapper(**kwargs):
        try:
            result = view(ProfilesService(g.user.get("payroll_id")), **kwargs)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        except NotAllowedError as e:
            return jsonify({"error": str(e)}), 403
        except LookupError as e:
            if type(e) is not LookupError:  # a KeyError or IndexError is a bug
                raise
            return jsonify({"error": str(e)}), 404
        response = result if isinstance(result, Response) else jsonify(result)
        response.headers["Cache-Control"] = "private, no-store"
        return response
    return wrapper


@profiles_bp.get("/me")
@profiles_view
def get_own_profile(profiles):
    return profiles.get_profile()


@profiles_bp.get("/<payroll_id>")
@profiles_view
def get_profile(profiles, payroll_id):
    return profiles.get_profile(payroll_id)


@profiles_bp.patch("/<payroll_id>")
@profiles_view
def update_profile(profiles, payroll_id):
    """JSON: only the fields to change."""
    profile = profiles.update_profile(payroll_id, request.get_json(silent=True))
    user = session.get("user")
    if user and user.get("payroll_id") == payroll_id:  # the name shown at the top of each page
        session["user"] = {**user, **{f: profile[f] for f in ("first_name", "last_name", "preferred_name")}}
    return profile


@profiles_bp.get("/<payroll_id>/photo")
@profiles_view
def get_photo(profiles, payroll_id):
    data, kind = profiles.get_photo(payroll_id)
    return Response(data, mimetype=kind)


@profiles_bp.put("/<payroll_id>/photo")
@profiles_view
def save_photo(profiles, payroll_id):
    """The body is the JPEG or PNG file itself."""
    if (request.content_length or 0) > MAX_PHOTO_BYTES:
        raise ValueError("The photo must be smaller than 2 MB")
    return profiles.save_photo(payroll_id, request.get_data(cache=False))


@profiles_bp.delete("/<payroll_id>/photo")
@profiles_view
def delete_photo(profiles, payroll_id):
    return profiles.delete_photo(payroll_id)
