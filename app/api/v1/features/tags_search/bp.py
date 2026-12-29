# ============================================================================
#         app/api/v1/feature/tags_search/bp.py  (Primary API module)
# ============================================================================

from __future__ import annotations

import re

from flask import Blueprint, request, jsonify, current_app
from mongoengine.queryset.visitor import Q

from app.models.tags.tags_models import Tag  # aligned with tags_models.py
from app.utils.validation import sanitize_request_args  # NoSQL injection prevention

# NOTE:
# - No url_prefix here; the BlueprintRegistry can supply it at registration.
# - Blueprint name "tags_search" is used by the registry for validation.
bp = Blueprint("tags_search", __name__)


@bp.get("/suggest")
@sanitize_request_args(['query', 'limit', 'type'])  # SECURITY: NoSQL injection prevention
def suggest():
    """
    GET /<prefix>/suggest?query=...&limit=10[&type=Dietary]

    Returns a suggestion list of tags matching the query.

    Query params:
        query: str  - required, min length 2 (name/type search)
        limit: int  - optional, default 10, capped [1, 25]
        type:  str  - optional, case-insensitive Tag.type filter
                      (e.g. 'Dietary', 'Cuisine', 'Cookery Method', 'Supplier')

    Response:
        {
          "items": [
            {
              "_id": "<mongo_id>",
              "name": "<tag name>",
              "type": "<tag type>",
              "slug": "<tag slug>"
            },
            ...
          ]
        }
    """
    raw_q = (request.args.get("query") or "").strip()
    try:
        limit = int(request.args.get("limit", 10))
    except Exception:
        limit = 10
    limit = max(1, min(25, limit))

    if not raw_q or len(raw_q) < 2:
        return jsonify({"items": []})

    # Optional type filter (e.g. Dietary / Cuisine / Cookery Method / Supplier)
    raw_type = (request.args.get("type") or "").strip()

    # Base search: prefix + contains on name, plus prefix on type
    base_q = (
        Q(name__istartswith=raw_q)
        | Q(name__icontains=raw_q)
        | Q(type__istartswith=raw_q)
    )

    if raw_type:
        # Case-insensitive match against Tag.type
        base_q &= Q(type__iexact=raw_type)

    qs = (
        Tag.objects(base_q)
        .only("id", "name", "type")
        .order_by("+name")
        .limit(limit)
    )

    items = [
        {
            "_id": str(t.id),
            "name": t.name.lower(),
            "type": t.type,
        }
        for t in qs
    ]
    return jsonify(items)


@bp.get("/health")
def health():
    """
    Lightweight health check for the tags_search feature.
    """
    try:
        Tag.objects.first()
        return jsonify({"ok": True})
    except Exception as exc:
        current_app.logger.exception("tags_search health failed")
        return jsonify({"ok": False, "error": str(exc)}), 500
