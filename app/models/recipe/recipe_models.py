# models/kitchen/recipe_models.py
"""
Recipe and Ingredient models for MyCookBook application (MongoEngine version).
- Preserves original behavior and method names
- Keeps 'recipes' main collection and dual-writes to 'global_recipes'
- Provides to_public_dict, can_edit, search, find_* helpers
- Auto-register ready (MODEL_CLASSES + register_models)
"""

import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Union

from flask import g
from mongoengine import (
    Document,
    StringField,
    ListField,
    DictField,
    DateTimeField,
    BooleanField,
    signals,
)

logger = logging.getLogger(__name__)


# -----------------------------
# Ingredient (Document)
# -----------------------------
class Ingredient(Document):
    meta = {
        "collection": "ingredients",
        "indexes": [
            {"fields": ["ingredient_id"], "unique": True},
            "name",
            "supplier",
        ],
    }

    ingredient_id = StringField(required=True, default=lambda: str(uuid.uuid4()), unique=True)
    name = StringField(required=True)
    supplier = StringField()
    pu = StringField()    # purchase unit
    puc = StringField()   # purchase unit cost
    ru = StringField()    # recipe unit
    ruc = StringField()   # recipe unit cost
    conversion_ratio = StringField()
    yield_percentage = StringField(default="100")

    # ---------- parity helpers ----------
    @staticmethod
    def from_dict(data: Optional[Dict[str, Any]]) -> Optional["Ingredient"]:
        if not data:
            return None
        return Ingredient(
            ingredient_id=data.get("ingredient_id") or str(uuid.uuid4()),
            name=data.get("name"),
            supplier=data.get("supplier"),
            pu=data.get("pu"),
            puc=data.get("puc"),
            ru=data.get("ru"),
            ruc=data.get("ruc"),
            conversion_ratio=data.get("conversion_ratio"),
            yield_percentage=str(data.get("yield_percentage", "100")),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ingredient_id": self.ingredient_id,
            "name": self.name,
            "supplier": self.supplier,
            "pu": self.pu,
            "puc": self.puc,
            "ru": self.ru,
            "ruc": self.ruc,
            "conversion_ratio": self.conversion_ratio,
            "yield_percentage": self.yield_percentage,
        }

    # Original API compatibility
    def save(self, *args, **kwargs):  # type: ignore[override]
        super().save(*args, **kwargs)
        return self.ingredient_id

    @staticmethod
    def find_by_id(ingredient_id: str) -> Optional["Ingredient"]:
        try:
            return Ingredient.objects(ingredient_id=ingredient_id).first()
        except Exception as e:
            logger.error(f"Error finding ingredient: {e}")
            return None

    @staticmethod
    def find_all() -> List["Ingredient"]:
        try:
            return list(Ingredient.objects)
        except Exception as e:
            logger.error(f"Error retrieving ingredients: {e}")
            return []


# -----------------------------
# Recipe (Document)
# -----------------------------
class Recipe(Document):
    meta = {
        "collection": "recipes",
        "indexes": [
            {"fields": ["recipe_id"], "unique": True},
            "title",
            "name",
            "cuisine",
            "venue_id",
            "payroll_id",
            {"fields": ["tags"]},
        ],
    }

    # identifiers / naming
    recipe_id = StringField(required=True, default=lambda: str(uuid.uuid4()), unique=True)
    name = StringField()
    title = StringField()
    description = StringField()

    # structured content
    ingredients = ListField(DictField())      # keep original list-of-dict shape
    sub_recipes = ListField(DictField())
    instructions = ListField(DictField())

    # classification
    cuisine = StringField()
    dietary = ListField(StringField())
    cookery_method = StringField()

    # storage / meta
    storage = StringField()
    shelf_life = StringField()
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField()
    display_url = StringField()
    img_url = StringField()
    tags = ListField(StringField())

    # attribution / permissions (hidden in public output except venue_name)
    linking_id = StringField()
    payroll_id = StringField()
    venue_id = StringField()
    venue_name = StringField()
    created_by = StringField()

    # ---------- parity helpers ----------
    @staticmethod
    def from_dict(data: Optional[Dict[str, Any]]) -> Optional["Recipe"]:
        if not data:
            return None

        ingredients = data.get("ingredients") or []
        if isinstance(ingredients, list) and ingredients and isinstance(ingredients[0], str):
            ingredients = [{"name": ing} for ing in ingredients]

        return Recipe(
            recipe_id=data.get("recipe_id") or str(uuid.uuid4()),
            name=data.get("name") or data.get("title"),
            title=data.get("title") or data.get("name"),
            description=data.get("description"),

            ingredients=ingredients,
            sub_recipes=data.get("sub_recipes") or [],
            instructions=data.get("instructions") or [],

            cuisine=data.get("cuisine"),
            dietary=data.get("dietary") or [],
            cookery_method=data.get("cookery_method") or data.get("method"),

            storage=data.get("storage"),
            shelf_life=data.get("shelf_life"),
            created_at=data.get("created_at") or datetime.utcnow(),
            display_url=data.get("display_url"),
            img_url=data.get("img_url"),
            tags=data.get("tags") or [],

            linking_id=data.get("linking_id"),
            payroll_id=data.get("payroll_id"),
            venue_id=data.get("venue_id"),
            venue_name=data.get("venue_name"),
            created_by=data.get("created_by"),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "recipe_id": self.recipe_id,
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "ingredients": self.ingredients,
            "sub_recipes": self.sub_recipes,
            "instructions": self.instructions,
            "cuisine": self.cuisine,
            "dietary": self.dietary,
            "cookery_method": self.cookery_method,
            "storage": self.storage,
            "shelf_life": self.shelf_life,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "display_url": self.display_url,
            "img_url": self.img_url,
            "tags": self.tags,
            "linking_id": self.linking_id,
            "payroll_id": self.payroll_id,
            "venue_id": self.venue_id,
            "venue_name": self.venue_name,
            "created_by": self.created_by,
        }

    def to_public_dict(self) -> Dict[str, Any]:
        data = self.to_dict()
        # keep venue_name visible; hide sensitive attribution fields
        for field in ("linking_id", "payroll_id", "venue_id"):
            data.pop(field, None)
        return data

    # ---------- persistence ----------
    def save(self, *args, **kwargs):  # type: ignore[override]
        # Preserve the original semantics:
        # - auto recipe_id if missing
        # - set updated_at if present
        if not self.recipe_id:
            self.recipe_id = str(uuid.uuid4())

        # Apply system admin override if needed
        if self._is_system_admin():
            self.linking_id = self.linking_id or "Le_Repertoire"
            self.venue_name = self.venue_name or "Le Repertoire"

        # update modified timestamp
        self.updated_at = datetime.utcnow()

        # Persist to primary collection via MongoEngine
        super().save(*args, **kwargs)

        # Dual-write to global_recipes for compatibility
        try:
            col = self._get_collection().database["global_recipes"]
            col.update_one({"recipe_id": self.recipe_id}, {"$set": self.to_dict()}, upsert=True)
        except Exception as e:
            logger.warning(f"global_recipes dual-write failed for {self.recipe_id}: {e}")

        return self.recipe_id

    # ---------- auth / context ----------
    def _is_system_admin(self) -> bool:
        try:
            if hasattr(g, "user") and g.user:
                return g.user.get("role_id") == "system_admin"
            # session fallback (safe import)
            try:
                from flask import session  # lazy import to avoid circulars
                if "user" in session:
                    return session["user"].get("role_id") == "system_admin"
            except Exception:
                pass
        except Exception:
            pass
        return False

    def _populate_user_details(self) -> None:
        try:
            user = None
            if hasattr(g, "user") and g.user:
                user = g.user
            else:
                try:
                    from flask import session
                    if "user" in session:
                        user = session["user"]
                except Exception:
                    pass

            if user:
                self.linking_id = self.linking_id or user.get("linking_id")
                self.payroll_id = self.payroll_id or user.get("payroll_id")
                self.venue_id = self.venue_id or user.get("venue_id")
                self.venue_name = self.venue_name or user.get("venue_name")
                if not self.created_by:
                    self.created_by = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip()
        except Exception as e:
            logger.warning(f"Could not populate user details: {e}")

    # ---------- permissions ----------
    def can_edit(self, user: Optional[Dict[str, Any]]) -> bool:
        if not user:
            return False
        if user.get("role_id") == "system_admin":
            return True
        if user.get("payroll_id") == self.payroll_id:
            return True
        if self.venue_id and user.get("venue_id") == self.venue_id:
            role_id = user.get("role_id", "") or ""
            if "MGT" in role_id or "management" in role_id.lower():
                return True
        return False

    # ---------- queries (parity APIs) ----------
    @staticmethod
    def find_by_id(recipe_id: str) -> Optional["Recipe"]:
        try:
            return Recipe.objects(recipe_id=recipe_id).first()
        except Exception as e:
            logger.error(f"Error finding recipe: {e}")
            return None

    @staticmethod
    def find_all() -> List["Recipe"]:
        try:
            return list(Recipe.objects)
        except Exception as e:
            logger.error(f"Error retrieving recipes: {e}")
            return []

    @staticmethod
    def find_by_payroll_id(payroll_id: str) -> List["Recipe"]:
        try:
            return list(Recipe.objects(payroll_id=payroll_id))
        except Exception as e:
            logger.error(f"Error finding recipes by payroll_id: {e}")
            return []

    @staticmethod
    def find_by_venue_id(venue_id: str) -> List["Recipe"]:
        try:
            return list(Recipe.objects(venue_id=venue_id))
        except Exception as e:
            logger.error(f"Error finding recipes by venue_id: {e}")
            return []

    @staticmethod
    def search(
        query: Optional[str] = None,
        cuisine: Optional[str] = None,
        dietary: Optional[Union[str, List[str]]] = None,
        method: Optional[str] = None,
        tags: Optional[Union[str, List[str]]] = None,
        venue_id: Optional[str] = None,
        payroll_id: Optional[str] = None,
    ) -> List["Recipe"]:
        try:
            q = Recipe.objects  # base queryset

            if query:
                q = q.filter(__raw__={
                    "$or": [
                        {"title": {"$regex": query, "$options": "i"}},
                        {"description": {"$regex": query, "$options": "i"}},
                    ]
                })

            if cuisine:
                q = q.filter(cuisine__icontains=cuisine)

            if dietary:
                if isinstance(dietary, str):
                    q = q.filter(dietary__icontains=dietary)
                else:
                    q = q.filter(dietary__in=list(dietary))

            if method:
                q = q.filter(cookery_method__icontains=method)

            if tags:
                if isinstance(tags, str):
                    q = q.filter(tags__icontains=tags)
                else:
                    q = q.filter(tags__in=list(tags))

            if venue_id:
                q = q.filter(venue_id=venue_id)

            if payroll_id:
                q = q.filter(payroll_id=payroll_id)

            return list(q)
        except Exception as e:
            logger.error(f"Error searching recipes: {e}")
            return []


# -----------------------------
# Auto-register hooks
# -----------------------------
MODEL_CLASSES = {
    "Ingredient": Ingredient,
    "Recipe": Recipe,
}

def register_models(app, registry):
    """
    Optional explicit hook (the auto-loader will also discover these classes).
    Ensures indexes and registers classes into the global ModelRegistry.
    """
    try:
        Ingredient.ensure_indexes()
        Recipe.ensure_indexes()
    except Exception as e:
        logger.warning(f"ensure_indexes failed: {e}")

    registry.register("Ingredient", Ingredient)
    registry.register("Recipe", Recipe)


# -----------------------------
# Signals (optional but useful)
# -----------------------------
@signals.pre_save.connect
def _populate_user_before_save(sender, document, **kwargs):
    # Only for our Recipe model
    if sender is Recipe and isinstance(document, Recipe):
        # Backfill missing name/title compatibility and user details
        if not document.name and document.title:
            document.name = document.title
        if not document.title and document.name:
            document.title = document.name
        document._populate_user_details()
