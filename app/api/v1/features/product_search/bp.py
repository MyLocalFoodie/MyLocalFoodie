# ============================================================================ #
#        app/api/v1/feature/product_search/bp.py
#   Production-ready blueprint (auto-registered by blueprint_registry)
#   MongoEngine implementation aligned to product_list_schema.json
# ============================================================================ #
"""
Product Search API (v1) — MongoEngine

Exports (required by blueprint_registry):
- get_blueprint(): returns the Blueprint instance
- __bpname__: registry name for this blueprint
- __bpprefix__: URL prefix (registry may override)
- __bptag__: logical tag used by registry/search UIs
- __bpdescription__: human-readable description

Notes:
- No I/O at import time. Assumes MongoEngine connection is created in app factory.
- Runtime-selectable collection via switch_collection if app config overrides default.
- Response contracts:
    - /search, /suppliers, /categories, /bulk return JSON objects with "items".
    - /details returns a single full document (JSON).
"""

from __future__ import annotations

import logging
import math
import re
from typing import Any, Dict, List, Tuple

from flask import Blueprint, current_app, jsonify, request
from mongoengine import (
    Document,
    StringField,
    ListField,
    FloatField,
    DateTimeField,
    Q,
    DoesNotExist,
    ValidationError,
)
from mongoengine.context_managers import switch_collection
from app.utils.validation import sanitize_request_args, sanitize_request_json  # NoSQL injection prevention

logger = logging.getLogger(__name__)

# -------------------------------------------------------------------
# Registry metadata (aligned with the project's blueprint registry)
# -------------------------------------------------------------------
__bpname__ = "feature_product_search"
__bpprefix__ = "/api/v1/product-search"
__bptag__ = "product_search"
__bpdescription__ = "Endpoints for searching products, suppliers, categories, and bulk lookups."
__version__ = "2.0.0-mongoengine"

bp = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)

# -----------------------------------------------------------------------------
# MongoEngine Document (schema-aligned)
# -----------------------------------------------------------------------------
DEFAULT_COLLECTION = "products_list"  # stable default used across the project


def _get_collection_name() -> str:
    """
    Resolve collection name (runtime). Keeps compatibility with prior configs.
    """
    return (
        current_app.config.get("COLLECTION_PRODUCT_LIST")
        or current_app.config.get("PRODUCT_LIST_COLLECTION")
        or DEFAULT_COLLECTION
    )


class Product(Document):
    meta = {
        "collection": DEFAULT_COLLECTION,
        "strict": False,  # CRITICAL FIX: Allow extra fields from MongoDB
        "indexes": [
            {"fields": ["INGREDIENT", "SUPPLIER"]},
            {"fields": ["category"]},
            {"fields": ["name"]},
        ],
    }

    # Canonical fields (subset used by search)
    name = StringField()
    category = ListField(StringField())  # array-of-strings per schema
    INGREDIENT = StringField()
    SUPPLIER = StringField()
    supplier_id = StringField(required=False)
    supplierId = StringField(required=False)
    supplier_name = StringField(required=False)
    PU = StringField()
    SU = StringField()
    SUC = FloatField()  # Sale Unit Cost (schema)
    RU = StringField()
    RUC = FloatField()  # Recipe Unit Cost (schema)
    common_units = ListField(StringField())
    currency = StringField()

    created_at = DateTimeField()
    updated_at = DateTimeField()

    # Additional fields present in the database (optional, but defined for clarity)
    aliases = ListField(StringField(), required=False)
    allergens = ListField(StringField(), required=False)
    description = StringField(required=False)
    metadata = StringField(required=False)  # or DictField() if structured
    is_active = StringField(required=False)  # or BooleanField()
    origin = StringField(required=False)
    tags = ListField(StringField(), required=False)
    storage_info = StringField(required=False)
    organic = StringField(required=False)  # or BooleanField()
    seasonal = StringField(required=False)  # or DictField() if structured
    last_updated = StringField(required=False)  # or DateTimeField()
    nutritional_info = StringField(required=False)  # or DictField() if structured

    def to_minimal(self) -> Dict[str, Any]:
        """Minimal list result for grids/search pickers."""
        return {
            "_id": str(self.id),
            "name": self.name,
            "category": list(self.category or []),
            "INGREDIENT": self.INGREDIENT,
            "SUPPLIER": self.SUPPLIER,
            "PU": self.PU,
            "SU": self.SU,
            "SUC": float(self.SUC) if self.SUC is not None else None,
            "RU": self.RU,
            "RUC": float(self.RUC) if self.RUC is not None else None,
            "currency": self.currency,
        }

    def to_full(self) -> Dict[str, Any]:
        """Full document for details/bulk (avoid guessing extra fields)."""
        doc = self.to_mongo().to_dict()
        doc["_id"] = str(self.id)
        return doc


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------
def _parse_pagination(default_per_page: int = 20, max_per_page: int = 50) -> Tuple[int, int]:
    try:
        page = int(request.args.get("page", 1))
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(request.args.get("limit") or request.args.get("per_page", default_per_page))
    except (TypeError, ValueError):
        per_page = default_per_page

    page = 1 if page < 1 else page
    per_page = 1 if per_page < 1 else min(per_page, max_per_page)
    return page, per_page


def _paginate(qs, page: int, per_page: int):
    total = qs.count()
    pages = max(1, math.ceil(total / per_page)) if per_page else 1
    items = list(qs.skip((page - 1) * per_page).limit(per_page))
    return items, total, pages


def _normalize_search_term(raw_query: str) -> str:
    """Normalize and bound free text search terms for safe predictable lookups."""
    normalized = re.sub(r"\s+", " ", raw_query or "").strip()
    return normalized[:100]


def _is_supplier_id_value(value: str) -> bool:
    """Heuristic to treat supplier parameter as id (ObjectId-like or prefixed id)."""
    if not value:
        return False
    return bool(re.fullmatch(r"[a-fA-F0-9]{24}", value) or re.fullmatch(r"[A-Za-z]{2,8}-[A-Za-z0-9_-]{2,64}", value))


def _build_search_query(q_text: str) -> Q:
    """Build escaped, bounded search predicate for ingredient/name/supplier text."""
    escaped = re.escape(q_text)
    return (
        Q(INGREDIENT__iregex=escaped)
        | Q(SUPPLIER__iregex=escaped)
        | Q(name__iregex=escaped)
    )

# -----------------------------------------------------------------------------
# Routes
# -----------------------------------------------------------------------------
@bp.get("/search")
@sanitize_request_args(['query', 'q', 'supplier', 'page', 'per_page', 'limit'])  # SECURITY: NoSQL injection prevention
def search_products():
    """
    GET /api/v1/product-search/search
    Query params:
      - q/query: search text (escaped regex match on INGREDIENT/SUPPLIER/name)
      - supplier: optional exact supplier filter (case-insensitive)
      - page, per_page/limit
    Returns: { items, page, per_page, pages, total }
    """
    q_text = _normalize_search_term(request.args.get("q") or request.args.get("query") or "")
    supplier = _normalize_search_term(request.args.get("supplier") or "")
    page, per_page = _parse_pagination(default_per_page=20, max_per_page=50)

    if q_text and len(q_text) < 2:
        return jsonify({"error": "q/query must be at least 2 characters"}), 400

    if not q_text and not supplier:
        return jsonify({"error": "q/query is required"}), 400

    logger.info(
        "product_search request",
        extra={"query_len": len(q_text), "supplier": supplier or None, "page": page, "limit": per_page},
    )

    try:
        coll_name = _get_collection_name()
        with switch_collection(Product, coll_name):
            qs = Product.objects

            if q_text:
                qs = qs.filter(_build_search_query(q_text))

            if supplier:
                if _is_supplier_id_value(supplier):
                    qs = qs.filter(Q(supplier_id__iexact=supplier) | Q(supplierId__iexact=supplier))
                else:
                    qs = qs.filter(Q(SUPPLIER__iexact=supplier) | Q(supplier_name__iexact=supplier))

            qs = qs.order_by("INGREDIENT", "SUPPLIER")

            items, total, pages = _paginate(qs, page, per_page)
            return (
                jsonify(
                    {
                        "items": [p.to_minimal() for p in items],
                        "page": page,
                        "per_page": per_page,
                        "limit": per_page,
                        "pages": pages,
                        "total": total,
                    }
                ),
                200,
            )
    except Exception as exc:
        logger.exception("Error in product search: %s", exc)
        return jsonify({"error": "Internal server error"}), 500


@bp.get("/suppliers")
def get_all_suppliers():
    """
    GET /api/v1/product-search/suppliers
    Optional query param:
      - search: case-insensitive contains filter
    Returns: { items: [supplier_a, ...] }
    """
    search = (request.args.get("search") or "").strip()
    try:
        coll_name = _get_collection_name()
        with switch_collection(Product, coll_name):
            if search:
                qs = Product.objects(SUPPLIER__icontains=search).only("SUPPLIER")
            else:
                qs = Product.objects.only("SUPPLIER")

            # MongoEngine distinct on a field
            values = sorted({v for v in qs.distinct("SUPPLIER") if v})
            return jsonify({"items": values, "total": len(values)}), 200
    except Exception as exc:
        logger.exception("Error fetching suppliers: %s", exc)
        return jsonify({"error": "Internal server error"}), 500


@bp.get("/categories")
def get_product_categories():
    """
    GET /api/v1/product-search/categories
    Returns: { items: ["cat1", "cat2", ...] }
    """
    try:
        coll_name = _get_collection_name()
        with switch_collection(Product, coll_name):
            # category is an array -> flatten distinct
            cats = Product.objects.distinct("category")
            flat = sorted(
                {
                    c
                    for sub in cats
                    for c in (sub if isinstance(sub, list) else [sub])
                    if c
                }
            )
            return jsonify({"items": flat, "total": len(flat)}), 200
    except Exception as exc:
        logger.exception("Error fetching categories: %s", exc)
        return jsonify({"error": "Internal server error"}), 500


@bp.get("/details/<id>")
def get_product_details(id: str):
    """
    GET /api/v1/product-search/details/<id>
    Returns: Full product document (JSON)
    """
    try:
        coll_name = _get_collection_name()
        with switch_collection(Product, coll_name):
            p = Product.objects(id=id).first()
            if not p:
                return jsonify({"error": "Product not found"}), 404
            return jsonify(p.to_full()), 200
    except (ValidationError, DoesNotExist):
        return jsonify({"error": "Invalid product id"}), 400
    except Exception as exc:
        logger.exception("Error fetching product details: %s", exc)
        return jsonify({"error": "Internal server error"}), 500


@bp.post("/bulk")
def bulk_product_lookup():
    """
    POST /api/v1/product-search/bulk
    Body: { "product_ids": ["...", "..."] }
    Returns: { items: [ full docs... ] }
    """
    try:
        data = request.get_json(silent=True) or {}
        ids = data.get("product_ids") or data.get("ids") or []
        if not isinstance(ids, list) or not ids:
            return jsonify({"items": []}), 200

        coll_name = _get_collection_name()
        with switch_collection(Product, coll_name):
            # MongoEngine will coerce valid ObjectId strings; invalid ones are ignored by the query
            items = list(Product.objects(id__in=ids))
            return jsonify({"items": [p.to_full() for p in items]}), 200
    except Exception as exc:
        logger.exception("Error in bulk product lookup: %s", exc)
        return jsonify({"error": "Internal server error"}), 500


# --------------------------- Feature-level errors ----------------------------

@bp.errorhandler(404)
def _not_found(_error):
    return jsonify({"error": "Resource not found"}), 404


@bp.errorhandler(500)
def _internal(_error):
    return jsonify({"error": "Internal server error"}), 500


def register_blueprint(app):
    """
    Optional hook invoked by the registry after app.register_blueprint(bp).
    Keep it lightweight; no network/disk I/O here.
    """
    logger.info("Blueprint '%s' registered (v%s)", __bpname__, __version__)


# --------------------------- Registry interface ------------------------------

def get_blueprint():
    """Expose blueprint for the registry auto-discovery system."""
    return bp


__all__ = [
    "get_blueprint",
    "__bpname__",
    "__bpprefix__",
    "__bptag__",
    "__bpdescription__",
    "__version__",
    "bp",
    "register_blueprint",
]
