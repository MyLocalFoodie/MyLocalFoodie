from __future__ import annotations

import re
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Iterable, List, Optional

from mongoengine import Document, StringField, DateTimeField, signals

# ============================================================================
# Domain
# ============================================================================

class TagType(str, Enum):
    DIETARY = "Dietary"
    CUISINE = "Cuisine"
    COOKERY_METHOD = "Cookery Method"
    SUPPLIER = "Supplier"

_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9\s\-\(\)\/&\.\,']{0,63}$")  # 1..64 chars

def lower_case_tags(values: Optional[Iterable[Any]]) -> List[Any]:
    """Tags and dietary labels as they are saved: lower case, without blanks or repeats."""
    tags: List[Any] = []
    for value in values or []:
        if isinstance(value, str):
            value = " ".join(value.split()).lower()
        if value and value not in tags:
            tags.append(value)
    return tags

# ============================================================================
# Model
# ============================================================================

class Tag(Document):
    meta = {
        "collection": "tags",
        "indexes": [
            {"fields": ["name", "type"], "unique": True},
            {"fields": ["$name", "$type"], "default_language": "english"},
        ],
        "strict": False,
    }

    name = StringField(required=True, max_length=64)
    type = StringField(required=True, choices=[t.value for t in TagType])
    created_at = DateTimeField(default=lambda: datetime.now(UTC))
    updated_at = DateTimeField(default=lambda: datetime.now(UTC))

    def clean(self):
        if self.name:
            self.name = " ".join(self.name.split()).lower()
            if not _NAME_RE.match(self.name):
                raise ValueError("Invalid tag name format.")
        if self.type:
            self.type = str(self.type).strip()

    @classmethod
    def pre_save(cls, sender, document, **kwargs):
        document.updated_at = datetime.now(UTC)

signals.pre_save.connect(Tag.pre_save, sender=Tag)

# ============================================================================
# Registry integration (models_registry)  :contentReference[oaicite:4]{index=4}
# ============================================================================

def register_models(app) -> None:
    """
    Register Tag with the global ModelRegistry.
    Call this once during app startup after MongoEngine init.
    """
    from app.registries.models.models_registry import get_registry
    reg = get_registry(app)
    reg.register("Tag", Tag)
