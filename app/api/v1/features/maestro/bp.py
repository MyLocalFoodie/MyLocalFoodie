"""Maestro chat API. The agents and rules are in app/services/maestro/."""
import json
from functools import wraps

from flask import Blueprint, Response, g, jsonify, request, stream_with_context

from app.services.maestro.maestro_services import MaestroService, available_providers
from app.utils.auth.decorators import require_auth

bp = Blueprint("maestro", __name__, url_prefix="/api/v1/maestro")


def maestro_view(view):
    """Pass the view a MaestroService for the signed-in person, and report errors as JSON."""
    @wraps(view)
    @require_auth
    def wrapper(**kwargs):
        payroll_id = g.user.get("payroll_id")
        if not payroll_id:
            return jsonify({"error": "Your account isn't linked to a staff record"}), 403
        try:
            return view(MaestroService(payroll_id), **kwargs)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        except LookupError as e:
            if type(e) is not LookupError:  # a KeyError or IndexError is a bug
                raise
            return jsonify({"error": str(e)}), 404
    return wrapper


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
    return jsonify({"chats": maestro.list_chats()})


@bp.get("/chats/<chat_id>")
@maestro_view
def get_chat(maestro, chat_id):
    return jsonify(maestro.get_chat(chat_id))


@bp.delete("/chats/<chat_id>")
@maestro_view
def delete_chat(maestro, chat_id):
    maestro.delete_chat(chat_id)
    return jsonify({"deleted": True})
