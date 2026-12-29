from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from flask import Blueprint, jsonify, request, session

from app.models.recipe.recipe_models import Recipe

logger = logging.getLogger(__name__)

__bpname__ = "feature_recipe_coster"
__bpprefix__ = "/api/v1/recipes/costing"
__bptag__ = "recipe_coster"
__bpdescription__ = "Save costed recipes with user metadata."
__version__ = "1.0.0"

bp = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)




def _normalize_instructions(raw: Any) -> List[Dict[str, Any]]:
    if isinstance(raw, list):
        return raw
    if isinstance(raw, str) and raw.strip():
        return [{"content": raw.strip()}]
    return []

def _get_current_user() -> Optional[Dict[str, Any]]:
    user = session.get("user") if hasattr(session, "get") else None
    return user if isinstance(user, dict) else None


@bp.post("")
def save_costed_recipe():
    payload = request.get_json(silent=True) or {}
    logger.info("recipe_coster save request received")

    title = (payload.get("title") or "").strip()
    description = (payload.get("description") or "").strip()
    ingredients = payload.get("ingredients") or []

    if not title or not description:
        return jsonify({"error": "title and description are required"}), 400

    if not isinstance(ingredients, list) or not ingredients:
        return jsonify({"error": "at least one ingredient is required"}), 400

    user = _get_current_user()
    if not user:
        return jsonify({"error": "authentication required"}), 401

    preferred_name = user.get("preffered_name") or user.get("preferred_name") or ""

    metadata_fields = {
        "venue_id": user.get("venue_id"),
        "venue_name": user.get("venue_name"),
        "work_area_id": user.get("work_area_id"),
        "work_area_name": user.get("work_area_name"),
        "payroll_id": user.get("payroll_id"),
        "preffered_name": preferred_name,
        "preferred_name": user.get("preferred_name") or preferred_name,
    }

    missing = [key for key in ("venue_id", "venue_name", "work_area_id", "work_area_name", "payroll_id") if not metadata_fields.get(key)]
    if missing:
        return jsonify({"error": f"missing profile metadata: {', '.join(missing)}"}), 400

    recipe = Recipe.from_dict(
        {
            "title": title,
            "description": description,
            "ingredients": ingredients,
            "instructions": _normalize_instructions(payload.get("instructions")),
            # The tag box sends each tag's name and type; recipes keep the names
            "tags": [tag.get("name") if isinstance(tag, dict) else tag for tag in payload.get("tags") or []],
            "costing": payload.get("costing") or {},
            **metadata_fields,
        }
    )

    try:
        recipe_id = recipe.save()
        persisted = Recipe.find_by_id(recipe_id)
        if not persisted:
            logger.error("recipe_coster write not confirmed", extra={"recipe_id": recipe_id})
            return jsonify({"error": "failed to verify recipe persistence"}), 500

        logger.info(
            "recipe_coster save success",
            extra={
                "recipe_id": recipe_id,
                "payroll_id": metadata_fields["payroll_id"],
                "collection": Recipe._get_collection().name,
            },
        )
        return jsonify({"ok": True, "recipe_id": recipe_id, "data": persisted.to_dict()}), 201
    except Exception as exc:
        logger.exception("recipe_coster save failed: %s", exc)
        return jsonify({"error": "failed to save recipe"}), 500


@bp.get("/health")
def health():
    return jsonify({"ok": True, "feature": __bpname__, "version": __version__}), 200


def get_blueprint() -> Blueprint:
    return bp
