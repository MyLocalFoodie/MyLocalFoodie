# app/models/allergens/allergens_models.py
# =============================================================================
# MongoEngine models for the "allergens" collection
# -----------------------------------------------------------------------------
# - Mirrors the provided document structure (embedded objects & arrays)
# - Enforces case-insensitive uniqueness on `ingredient` via a normalized key
# - Uses a partial unique index to avoid duplicate `null` violations
# - Startup-safe (indexes in background), and normalization at save() time
# - Ready for auto-discovery by your models registry (filename *_models.py)
# - Registry metadata + hooks: __models__, get_models(), register_models()
# =============================================================================

from __future__ import annotations

import datetime
import logging
from typing import Optional, List, Sequence

from mongoengine import (
    Document,
    EmbeddedDocument,
    BooleanField,
    StringField,
    ListField,
    EmbeddedDocumentField,
    DateTimeField,
    URLField,
    signals,
)

logger = logging.getLogger(__name__)

# ============================================================================
# Registry metadata (discovery-friendly, no I/O at import time)
# ----------------------------------------------------------------------------
# Your models registry scans for:
#   - files matching *_models.py
#   - exported __models__ (list[Document]) OR get_models() -> list[Document]
#   - optional register_models(app) hook (idempotent), for ensure_indexes, etc.
# ============================================================================

__models_pkg__ = "app.models.resources"
__models_tag__ = "allergens"
__version__ = "1.0.0"

# -----------------------------------------------------------------------------
# Embedded Documents
# -----------------------------------------------------------------------------

class SymptomBasedClassification(EmbeddedDocument):
    """Classification of symptoms by severity buckets."""
    mild = ListField(StringField(), default=list)      # e.g. ["Itching ...", "Localized swelling ..."]
    moderate = ListField(StringField(), default=list)  # e.g. ["GI distress ...", "Mild respiratory ..."]
    severe = ListField(StringField(), default=list)    # e.g. ["Anaphylaxis ...", "Hypotension ..."]


class SymptomActions(EmbeddedDocument):
    """Action list wrapper for a severity bucket."""
    action = ListField(StringField(), default=list)    # e.g. ["Administer epinephrine ...", "Call emergency ..."]


class EmergencyActions(EmbeddedDocument):
    """Emergency actions by severity bucket."""
    mildSymptoms = EmbeddedDocumentField(SymptomActions)
    moderateSymptoms = EmbeddedDocumentField(SymptomActions)
    severeSymptoms = EmbeddedDocumentField(SymptomActions)


class SeverityMatrix(EmbeddedDocument):
    """Matrix describing severity semantics and linked actions."""
    severityLevel = StringField(choices=("LOW", "MODERATE", "HIGH"), required=False)
    symptomDescription = ListField(StringField(), default=list)
    symptomBasedClassification = EmbeddedDocumentField(SymptomBasedClassification)
    emergencyActions = EmbeddedDocumentField(EmergencyActions)


class AdditionalInformation(EmbeddedDocument):
    """Free-form supporting info for an allergen."""
    pollenRelatedAllergy = StringField()
    rawVsCooked = StringField()
    crossReactivity = StringField()
    processedFoods = StringField()
    heatResistance = StringField()


# -----------------------------------------------------------------------------
# Top-level Document
# -----------------------------------------------------------------------------

class Allergen(Document):
    """
    Allergen master document.

    Key design notes:
    - `ingredient` is the human-friendly name (e.g., "Almonds").
    - `ingredient_key` is a normalized, lowercase key used for case-insensitive uniqueness.
      We attach a partial unique index to `ingredient_key` so that "missing" values
      (docs without a key) do not violate uniqueness.
    """

    meta = {
        "collection": "allergens",
        "strict": False,
        "indexes": [
            # Unique index only when ingredient_key is a string (excludes missing/null)
            {
                "fields": ["ingredient_key"],
                "unique": True,
                "partialFilterExpression": {"ingredient_key": {"$type": "string"}},
                "background": True,
            },
            # Optional text index to help search (ingredient + symptoms)
            {
                "fields": ["$ingredient", "$symptoms"],
                "default_language": "english",
                "background": True,
            },
        ],
        # You can enable/disable auto_create_index globally in your MongoEngine init
        # This model is index-safe either way.
    }

    # ---- Identity / naming ----
    ingredient = StringField(required=False, null=True)   # human label (e.g., "Almonds")
    ingredient_key = StringField(required=False, null=True)  # normalized lowercase key for uniqueness

    # ---- Classifications ----
    reactionType = StringField(choices=("Direct", "Cross-Reactive", "Unknown"), required=False)
    severity = StringField(choices=("LOW", "MODERATE", "HIGH"), required=False)

    slug = StringField()                         # e.g. "brazil-nut"
    allergen_group = StringField()               # e.g. "tree-nut"
    category = ListField(StringField(), default=list)  # e.g. ["Tree Nuts"]
    aliases = ListField(StringField(), default=list)   # other names people search for
    source = StringField()                       # where the information came from
    is_active = BooleanField(default=True)       # the search page leaves out inactive ones

    # ---- Lists / details ----
    symptoms = ListField(StringField(), default=list)

    # ---- Embedded structures ----
    severityMatrix = EmbeddedDocumentField(SeverityMatrix)
    additionalInformation = EmbeddedDocumentField(AdditionalInformation)

    # ---- Media ----
    img_url = URLField(required=False)

    # ---- Timestamps ----
    createdAt = DateTimeField(default=datetime.datetime.utcnow)
    updatedAt = DateTimeField(default=datetime.datetime.utcnow)

    # -------------------------------------------------------------------------
    # Validation & Normalization
    # -------------------------------------------------------------------------

    def clean(self) -> None:
        """
        Model-level normalization prior to validation.
        - Normalize `ingredient` (strip whitespace)
        - Derive `ingredient_key` (lowercased) when `ingredient` is present and non-empty
        - Remove empty strings -> missing fields (prevents storing "")
        """
        now = datetime.datetime.utcnow()
        self.updatedAt = now
        if not self.createdAt:
            self.createdAt = now

        # Normalize ingredient
        ing = getattr(self, "ingredient", None)
        if isinstance(ing, str):
            stripped = ing.strip()
            if stripped == "":
                # Empty string -> treat as missing
                try:
                    del self.ingredient
                except Exception:
                    self.ingredient = None
                # Also clear the key
                try:
                    del self.ingredient_key
                except Exception:
                    self.ingredient_key = None
            else:
                # Valid string -> compute normalized key (lowercase)
                self.ingredient = stripped
                self.ingredient_key = stripped.lower()
        else:
            # If ingredient is None or not a string, remove the key so it doesn't hit unique index
            try:
                del self.ingredient_key
            except Exception:
                self.ingredient_key = None

    # -------------------------------------------------------------------------
    # Signals
    # -------------------------------------------------------------------------

    @classmethod
    def pre_save(cls, sender, document, **kwargs) -> None:  # noqa: D401
        """
        Ensure timestamps & normalized key are correct just before persist.
        This double-guards against partial updates that bypass clean().
        """
        document.updatedAt = datetime.datetime.utcnow()
        ing = getattr(document, "ingredient", None)
        if isinstance(ing, str):
            stripped = ing.strip()
            if stripped:
                document.ingredient = stripped
                document.ingredient_key = stripped.lower()
            else:
                if hasattr(document, "ingredient"):
                    delattr(document, "ingredient")
                if hasattr(document, "ingredient_key"):
                    delattr(document, "ingredient_key")
        else:
            if hasattr(document, "ingredient_key"):
                delattr(document, "ingredient_key")


# Connect signal (safe at import; no DB I/O)
signals.pre_save.connect(Allergen.pre_save, sender=Allergen)


# -----------------------------------------------------------------------------
# Optional: lightweight DAO-style helpers (purely convenience, safe to remove)
# -----------------------------------------------------------------------------

def create_allergen(
    *,
    ingredient: Optional[str],
    reaction_type: Optional[str] = None,
    severity: Optional[str] = None,
    symptoms: Optional[List[str]] = None,
    severity_matrix: Optional[SeverityMatrix] = None,
    additional_information: Optional[AdditionalInformation] = None,
    img_url: Optional[str] = None,
) -> Allergen:
    """
    Create & persist an Allergen with normalization that matches model.clean().
    Empty/whitespace `ingredient` is treated as missing (no unique index scope).
    """
    doc = Allergen(
        ingredient=(ingredient.strip() if isinstance(ingredient, str) else None),
        reactionType=reaction_type,
        severity=severity,
        symptoms=(symptoms or []),
        severityMatrix=severity_matrix,
        additionalInformation=additional_information,
        img_url=img_url,
    )
    doc.save()  # clean() + pre_save normalization + index rules enforced
    return doc


def get_allergen_by_ingredient(name: str) -> Optional[Allergen]:
    """Case-insensitive lookup using the normalized key."""
    if not isinstance(name, str) or not name.strip():
        return None
    key = name.strip().lower()
    return Allergen.objects(ingredient_key=key).first()


# -----------------------------------------------------------------------------
# Models registry integration
# -----------------------------------------------------------------------------

# Explicit list so your registry can import swiftly without introspection.
__models__: Sequence[type[Document]] = [Allergen]


def get_models() -> Sequence[type[Document]]:
    """
    Registry hook: return the models this module exports.
    No side effects (no DB access).
    """
    return __models__


def setup_indexes() -> None:
    """
    Optional helper for code paths that want to ensure indexes.
    Calling this is safe & idempotent; it relies on MongoEngine internals.
    """
    try:
        Allergen.ensure_indexes()
    except Exception as exc:  # pragma: no cover
        logger.warning("allergens_models.ensure_indexes: %s", exc, exc_info=True)


def register_models(app=None) -> None:
    """
    Registry hook (optional): invoked after the registry imports and attaches models.
    Do not perform blocking I/O here beyond ensure_indexes(); keep fast & idempotent.
    """
    setup_indexes()
    # Log via app.logger if available; else fallback to module logger.
    if app and hasattr(app, "logger"):
        app.logger.info("Models registered: resources/allergens (v%s)", __version__)
    else:
        logger.info("Models registered: resources/allergens (v%s)", __version__)


__all__ = [
    # models
    "Allergen",
    "SeverityMatrix",
    "EmergencyActions",
    "SymptomActions",
    "SymptomBasedClassification",
    "AdditionalInformation",
    # dao helpers
    "create_allergen",
    "get_allergen_by_ingredient",
    # registry exports
    "__models_pkg__",
    "__models_tag__",
    "__version__",
    "__models__",
    "get_models",
    "register_models",
    "setup_indexes",
]
