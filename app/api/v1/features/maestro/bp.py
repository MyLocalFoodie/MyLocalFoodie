"""Maestro chat API. The agents and rules are in app/services/maestro/."""
import json
from functools import wraps

from flask import Blueprint, Response, g, jsonify, request, stream_with_context

from app.services.maestro.maestro_access_services import MaestroAccessService, NotAllowedError
from app.services.maestro.maestro_services import MaestroService, available_providers
from app.utils.auth.decorators import require_auth

bp = Blueprint("maestro", __name__, url_prefix="/api/v1/maestro")


def view_with(service):
    """Pass the view this service for the signed-in person, and report errors as JSON."""
    def decorator(view):
        @wraps(view)
        @require_auth
        def wrapper(**kwargs):
            try:
                return view(service(g.user.get("payroll_id")), **kwargs)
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


maestro_view = view_with(MaestroService)
access_view = view_with(MaestroAccessService)


@bp.get("/health")
def health():
    return jsonify({"ok": True, "feature": "maestro", "ready": bool(available_providers())})


@bp.post("/chat")
@maestro_view
def chat(maestro):
    """
    JSON: message, agent, and chat_id to continue a chat.

    Streams one JSON object per line: "text" (a piece of the answer), "status",
    "sources", then "done" (with chat_id) or "error".
    """
    events = maestro.send(request.get_json(silent=True))
    return Response(
        stream_with_context(json.dumps(event) + "\n" for event in events),
        mimetype="application/x-ndjson",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@bp.get("/chats")
@maestro_view
def list_chats(maestro):
    return jsonify({"chats": maestro.list_chats(), "access": maestro.access.status()})


@bp.get("/chats/<chat_id>")
@maestro_view
def get_chat(maestro, chat_id):
    return jsonify(maestro.get_chat(chat_id))


@bp.delete("/chats/<chat_id>")
@maestro_view
def delete_chat(maestro, chat_id):
    maestro.delete_chat(chat_id)
    return jsonify({"deleted": True})


@bp.get("/access")
@access_view
def get_access(access):
    """Query: optionally venue_id, for people who manage more than one venue."""
    return jsonify(access.overview(request.args.get("venue_id")))


@bp.put("/access/people/<person_id>")
@access_view
def change_person(access, person_id):
    """JSON: enabled (true or false), limit (US dollars a month), or both."""
    return jsonify(access.change_person(person_id, request.get_json(silent=True)))


@bp.put("/access/budget")
@access_view
def change_budget(access):
    """JSON: venue_id and limit (US dollars a month)."""
    return jsonify(access.change_budget(request.get_json(silent=True)))
