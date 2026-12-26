"""
Recipe Generator API (v1)

- POST /api/v1/recipes/generate       generate a recipe from ingredients
- POST /api/v1/recipes/generate/save  save a generated recipe

Both need a signed-in staff member (a session or token with a payroll_id).
"""

from __future__ import annotations

import logging
from functools import wraps

from flask import Blueprint, g, jsonify, request

from app.services.recipe_generator.recipe_generator_services import (
    RecipeGenerationError,
    RecipeGeneratorService,
    RecipeRequestError,
)
from app.utils.auth.decorators import require_auth

logger = logging.getLogger(__name__)

__bpname__ = "feature_recipe_generator"
__bpprefix__ = "/api/v1/recipes/generate"
__bptag__ = "recipe_generator"
__bpdescription__ = "Generate recipes with AI and save them."
__version__ = "1.0.0"

bp = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)


def _require_staff(view):
    """Require a payroll_id, so accounts with no staff record can't run up AI costs."""
    @wraps(view)
    @require_auth
    def wrapped(*args, **kwargs):
        if not g.user.get("payroll_id"):
            return jsonify({"error": "Your account isn't linked to a staff record."}), 403
        return view(*args, **kwargs)
    return wrapped


@bp.post("")
@_require_staff
def generate_recipe():
    try:
        return jsonify(RecipeGeneratorService.generate(request.get_json(silent=True))), 200
    except RecipeRequestError as exc:
        return jsonify({"error": str(exc)}), 400
    except RecipeGenerationError as exc:
        return jsonify({"error": str(exc)}), exc.status_code


@bp.post("/save")
@_require_staff
def save_recipe():
    payload = request.get_json(silent=True)
    try:
        recipe_id = RecipeGeneratorService.save(
            payload.get("recipe") if isinstance(payload, dict) else None, g.user)
        return jsonify({"ok": True, "recipe_id": recipe_id}), 201
    except RecipeRequestError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        logger.exception("Saving generated recipe failed: %s", exc)
        return jsonify({"error": "Failed to save recipe"}), 500


def get_blueprint() -> Blueprint:
    return bp
