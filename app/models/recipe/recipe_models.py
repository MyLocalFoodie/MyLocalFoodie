# models/recipe/recipe_models.py
"""
Recipe and Ingredient models for MyCookBook application (MongoEngine version).

This module provides:
- Recipe: Main recipe document with ingredients, instructions, and metadata
- Ingredient: Ingredient document with cost and conversion tracking
- Full integration with app.registries.models.models_registry

Models support:
- MongoEngine Document patterns
- Auto-registration via MODEL_CLASSES
- Dual-write to 'recipes' and 'global_recipes' collections
- My, venue and global lists (in_list)
- Comprehensive search and query methods
"""

from __future__ import annotations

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
    IntField,
    Q,
    signals,
)

from app.models.tags.tags_models import lower_case_tags

logger = logging.getLogger(__name__)

# Registry metadata for auto-discovery
MODEL_NAMESPACE = "kitchen"
__version__ = "1.0.0"
__models_pkg__ = "app.models.recipe"
__models_tag__ = "recipe"


# -----------------------------
# Ingredient (Document)
# -----------------------------
class Ingredient(Document):
    """
    Ingredient document for storing ingredient data with cost tracking.

    Supports:
    - Purchase unit (pu) and recipe unit (ru) tracking
    - Unit cost calculations
    - Conversion ratios between purchase and recipe units
    - Yield percentage adjustments

    Attributes:
        ingredient_id: Unique identifier (UUID)
        name: Ingredient name (required)
        supplier: Supplier name
        pu: Purchase unit (e.g., "kg", "box")
        puc: Purchase unit cost
        ru: Recipe unit (e.g., "g", "ml")
        ruc: Recipe unit cost
        conversion_ratio: Ratio between purchase and recipe units
        yield_percentage: Yield after preparation (default: 100)
    """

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
        """
        Create Ingredient instance from dictionary.

        Args:
            data: Dictionary with ingredient fields

        Returns:
            Ingredient instance or None if data is invalid
        """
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
        """
        Convert ingredient to dictionary representation.

        Returns:
            Dictionary with all ingredient fields
        """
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

    def to_public_dict(self) -> Dict[str, Any]:
        """
        Return public-safe representation (same as to_dict for ingredients).

        Returns:
            Dictionary with all ingredient fields
        """
        return self.to_dict()

    # Original API compatibility
    def save(self, *args: Any, **kwargs: Any) -> str:
        """
        Save ingredient and return ingredient_id.

        Returns:
            ingredient_id string
        """
        super().save(*args, **kwargs)
        return self.ingredient_id

    @staticmethod
    def find_by_id(ingredient_id: str) -> Optional["Ingredient"]:
        """
        Find ingredient by ID.

        Args:
            ingredient_id: Unique ingredient identifier

        Returns:
            Ingredient instance or None if not found
        """
        try:
            return Ingredient.objects(ingredient_id=ingredient_id).first()
        except Exception as e:
            logger.error(
                f"Error finding ingredient by ID",
                extra={"ingredient_id": ingredient_id, "error": str(e)},
                exc_info=True
            )
            return None

    @staticmethod
    def find_all() -> List["Ingredient"]:
        """
        Retrieve all ingredients.

        Returns:
            List of all Ingredient instances
        """
        try:
            return list(Ingredient.objects)
        except Exception as e:
            logger.error(f"Error retrieving ingredients: {e}", exc_info=True)
            return []

    @staticmethod
    def search(query: Optional[str] = None, supplier: Optional[str] = None) -> List["Ingredient"]:
        """
        Search ingredients by name or supplier.

        Args:
            query: Ingredient name search term
            supplier: Supplier name filter

        Returns:
            List of matching Ingredient instances
        """
        try:
            q = Ingredient.objects
            if query:
                q = q.filter(name__icontains=query)
            if supplier:
                q = q.filter(supplier__icontains=supplier)
            return list(q)
        except Exception as e:
            logger.error(f"Error searching ingredients: {e}", exc_info=True)
            return []


# -----------------------------
# Recipe (Document)
# -----------------------------
class Recipe(Document):
    """
    Recipe document for MyCookBook application.

    Stores complete recipe data with ingredients, instructions, and metadata.
    Supports dual-write to 'recipes' (primary) and 'global_recipes' collections.

    Features:
    - My, venue and global lists via in_list(); who may change a recipe is
      decided in app/services/recipes/recipes_services.py
    - User context population from Flask g or session
    - Comprehensive search with multiple filters
    - Automatic timestamp management

    Attributes:
        recipe_id: Unique identifier (UUID)
        name: Recipe name (interchangeable with title)
        title: Recipe title (interchangeable with name)
        description: Recipe description
        ingredients: List of ingredient dictionaries
        sub_recipes: List of sub-recipe dictionaries
        instructions: List of instruction dictionaries
        cuisine: Cuisine type
        dietary: List of dietary requirements
        cookery_method: Cooking method
        storage: Storage instructions
        shelf_life: Shelf life duration
        created_at: Creation timestamp
        updated_at: Last update timestamp
        display_url: Display URL for recipe
        img_url: Image URL
        tags: List of tags
        linking_id: Organisation/linking identifier
        payroll_id: Creator payroll ID
        venue_id: Venue identifier
        venue_name: Venue name
        created_by: Creator name
    """

    meta = {
        "collection": "recipes",
        "indexes": [
            # Unique identifiers
            {"fields": ["recipe_id"], "unique": True},

            # Text search index (CRITICAL: enables $text search in queries)
            {
                "fields": ["$title", "$description"],
                "default_language": "english",
            },

            # Individual field indexes
            "title",
            "name",
            "cuisine",
            "meal_type",
            "created_at",  # NEW: for sorting performance
            "venue_id",
            "payroll_id",
            {"fields": ["tags"]},

            # Compound indexes for common query patterns (optimizes venue/user + sort queries)
            {"fields": ["venue_id", "-created_at"]},
            {"fields": ["payroll_id", "-created_at"]},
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
    cuisine = StringField()              # Cuisine type: Italian, French, Chinese, etc.
    meal_type = StringField()            # Meal category: appetizer, main, dessert, beverage, side
    dietary = ListField(StringField())
    cookery_method = StringField()
    difficulty = StringField()

    # yield / timing (minutes)
    servings = IntField()
    prep_time = IntField()
    cook_time = IntField()
    nutrition = DictField()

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
    work_area_id = StringField()
    work_area_name = StringField()
    preffered_name = StringField()
    preferred_name = StringField()
    costing = DictField()

    # lists: one record is shared by the author's, venue's and global lists
    removed_by_author = BooleanField()    # no longer in the author's My recipes
    removed_from_venue = BooleanField()   # no longer in the venue's list
    personal_copy = BooleanField()        # the author's own version, only in My recipes
    edited_by = StringField()             # payroll ID of the last person to edit it
    edited_by_name = StringField()

    # ---------- parity helpers ----------
    @staticmethod
    def from_dict(data: Optional[Dict[str, Any]]) -> Optional["Recipe"]:
        """
        Create Recipe instance from dictionary.

        Args:
            data: Dictionary with recipe fields

        Returns:
            Recipe instance or None if data is invalid
        """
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
            meal_type=data.get("meal_type"),
            dietary=data.get("dietary") or [],
            cookery_method=data.get("cookery_method") or data.get("method"),
            difficulty=data.get("difficulty"),
            servings=data.get("servings"),
            prep_time=data.get("prep_time"),
            cook_time=data.get("cook_time"),
            nutrition=data.get("nutrition") or {},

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
            work_area_id=data.get("work_area_id"),
            work_area_name=data.get("work_area_name"),
            preffered_name=data.get("preffered_name") or data.get("preferred_name"),
            preferred_name=data.get("preferred_name") or data.get("preffered_name"),
            costing=data.get("costing") or {},
        )

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert recipe to dictionary representation.

        Returns:
            Dictionary with all recipe fields
        """
        return {
            "recipe_id": self.recipe_id,
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "ingredients": self.ingredients,
            "sub_recipes": self.sub_recipes,
            "instructions": self.instructions,
            "cuisine": self.cuisine,
            "meal_type": self.meal_type,
            "dietary": lower_case_tags(self.dietary),  # recipes saved before this rule may have capitals
            "cookery_method": self.cookery_method,
            "difficulty": self.difficulty,
            "servings": self.servings,
            "prep_time": self.prep_time,
            "cook_time": self.cook_time,
            "nutrition": self.nutrition or {},
            "storage": self.storage,
            "shelf_life": self.shelf_life,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "display_url": self.display_url,
            "img_url": self.img_url,
            "tags": lower_case_tags(self.tags),
            "linking_id": self.linking_id,
            "payroll_id": self.payroll_id,
            "venue_id": self.venue_id,
            "venue_name": self.venue_name,
            "created_by": self.created_by,
            "work_area_id": self.work_area_id,
            "work_area_name": self.work_area_name,
            "preffered_name": self.preffered_name or self.preferred_name,
            "preferred_name": self.preferred_name or self.preffered_name,
            "costing": self.costing or {},
            "personal_copy": bool(self.personal_copy),
            "edited_by_name": self.edited_by_name,
        }

    def to_public_dict(self) -> Dict[str, Any]:
        """
        Return public-safe representation.

        Excludes sensitive fields: linking_id, payroll_id, venue_id.
        Preserves venue_name for display purposes.

        Returns:
            Dictionary with public-safe recipe fields
        """
        data = self.to_dict()
        # keep venue_name visible; hide sensitive attribution fields
        for field in ("linking_id", "payroll_id", "venue_id"):
            data.pop(field, None)
        return data

    # ---------- persistence ----------
    def save(self, *args: Any, **kwargs: Any) -> str:
        """
        Save recipe and return recipe_id.

        Performs:
        - Auto-generates recipe_id if missing
        - Applies system admin overrides
        - Updates modified timestamp
        - Dual-writes to global_recipes collection

        Returns:
            recipe_id string
        """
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

        if self.personal_copy:
            return self.recipe_id

        # Dual-write to global_recipes for compatibility
        try:
            col = self._get_collection().database["global_recipes"]
            result = col.update_one({"recipe_id": self.recipe_id}, {"$set": self.to_dict()}, upsert=True)
            if hasattr(result, "acknowledged") and not result.acknowledged:
                raise RuntimeError("global_recipes dual-write was not acknowledged")
        except Exception as e:
            logger.warning(
                f"global_recipes dual-write failed",
                extra={"recipe_id": self.recipe_id, "error": str(e)},
                exc_info=True
            )

        return self.recipe_id

    # ---------- auth / context ----------
    def _is_system_admin(self) -> bool:
        """
        Check if current user is system admin.

        Returns:
            True if user has system_admin role, False otherwise
        """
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
        """
        Populate user attribution fields from Flask context.

        Attempts to get user from g.user first, then falls back to session.
        Sets linking_id, payroll_id, venue_id, venue_name, and created_by.
        """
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

            # Someone editing another person's recipe doesn't become part of its attribution
            if user and self.payroll_id in (None, "", user.get("payroll_id")):
                self.linking_id = self.linking_id or user.get("linking_id")
                self.payroll_id = self.payroll_id or user.get("payroll_id")
                self.venue_id = self.venue_id or user.get("venue_id")
                self.venue_name = self.venue_name or user.get("venue_name")
                self.work_area_id = self.work_area_id or user.get("work_area_id")
                self.work_area_name = self.work_area_name or user.get("work_area_name")
                resolved_preferred = user.get("preffered_name") or user.get("preferred_name")
                self.preffered_name = self.preffered_name or resolved_preferred
                self.preferred_name = self.preferred_name or user.get("preferred_name") or resolved_preferred
                if not self.created_by:
                    self.created_by = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip()
        except Exception as e:
            logger.warning(f"Could not populate user details: {e}")

    # ---------- lists ----------
    @staticmethod
    def in_list(name: str, owner_id: Optional[str] = None) -> Q:
        """
        Filter for one of the three recipe lists: "global", "venue" (owner_id is the
        venue_id) or "mine" (owner_id is the payroll_id).
        """
        if name == "mine":
            return Q(payroll_id=owner_id, removed_by_author__ne=True)
        shared = Q(personal_copy__ne=True)
        if name == "venue":
            return shared & Q(venue_id=owner_id, removed_from_venue__ne=True)
        return shared

    # ---------- queries (parity APIs) ----------
    @staticmethod
    def find_by_id(recipe_id: str) -> Optional["Recipe"]:
        """
        Find recipe by ID.

        Args:
            recipe_id: Unique recipe identifier

        Returns:
            Recipe instance or None if not found
        """
        try:
            return Recipe.objects(recipe_id=recipe_id).first()
        except Exception as e:
            logger.error(
                f"Error finding recipe by ID",
                extra={"recipe_id": recipe_id, "error": str(e)},
                exc_info=True
            )
            return None

    @staticmethod
    def find_all() -> List["Recipe"]:
        """
        Retrieve all recipes.

        Returns:
            List of all Recipe instances
        """
        try:
            return list(Recipe.objects)
        except Exception as e:
            logger.error(f"Error retrieving recipes: {e}", exc_info=True)
            return []

    @staticmethod
    def find_by_payroll_id(payroll_id: str) -> List["Recipe"]:
        """
        Find all recipes created by a specific user.

        Args:
            payroll_id: User payroll identifier

        Returns:
            List of Recipe instances for user
        """
        try:
            return list(Recipe.objects(payroll_id=payroll_id))
        except Exception as e:
            logger.error(
                f"Error finding recipes by payroll_id",
                extra={"payroll_id": payroll_id, "error": str(e)},
                exc_info=True
            )
            return []

    @staticmethod
    def find_by_venue_id(venue_id: str) -> List["Recipe"]:
        """
        Find all recipes for a specific venue.

        Args:
            venue_id: Venue identifier

        Returns:
            List of Recipe instances for venue
        """
        try:
            return list(Recipe.objects(venue_id=venue_id))
        except Exception as e:
            logger.error(
                f"Error finding recipes by venue_id",
                extra={"venue_id": venue_id, "error": str(e)},
                exc_info=True
            )
            return []

    @staticmethod
    def search(
        query: Optional[str] = None,
        cuisine: Optional[str] = None,
        meal_type: Optional[str] = None,
        dietary: Optional[Union[str, List[str]]] = None,
        method: Optional[str] = None,
        tags: Optional[Union[str, List[str]]] = None,
        venue_id: Optional[str] = None,
        payroll_id: Optional[str] = None,
    ) -> List["Recipe"]:
        """
        Search recipes with multiple filters.

        Args:
            query: Text search in title/description
            cuisine: Cuisine type filter (Italian, French, Chinese, etc.)
            meal_type: Meal category filter (appetizer, main, dessert, beverage, side)
            dietary: Dietary requirement(s) filter
            method: Cookery method filter
            tags: Tag(s) filter
            venue_id: Venue identifier filter
            payroll_id: User identifier filter

        Returns:
            List of matching Recipe instances
        """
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

            if meal_type:
                q = q.filter(meal_type__icontains=meal_type)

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
            logger.error(f"Error searching recipes: {e}", exc_info=True)
            return []


# -----------------------------
# Signals (MongoEngine hooks)
# -----------------------------

def _recipe_pre_save(sender, document, **kwargs):
    """
    Pre-save hook for Recipe documents.

    Ensures name/title compatibility, puts tags in lower case and populates user details.

    Args:
        sender: The Recipe class triggering the signal
        document: The Recipe instance being saved
        **kwargs: Additional signal arguments
    """
    if not document.name and document.title:
        document.name = document.title
    if not document.title and document.name:
        document.title = document.name
    document.tags = lower_case_tags(document.tags)
    document.dietary = lower_case_tags(document.dietary)
    document._populate_user_details()


# Connect signal ONLY to Recipe (prevents global hook)
signals.pre_save.connect(_recipe_pre_save, sender=Recipe)


# -----------------------------
# Auto-register hooks
# -----------------------------

__models__ = [Recipe, Ingredient]

MODEL_CLASSES = {
    "Ingredient": Ingredient,
    "Recipe": Recipe,
}


def get_models() -> List[type]:
    """
    Return all model classes for registry discovery.

    Returns:
        List of model class types
    """
    return __models__


def register_models(app, registry) -> None:
    """
    Registry hook for model registration and index creation.

    Called by auto-loader during application initialization.
    Ensures indexes and registers classes into the global ModelRegistry.

    Args:
        app: Flask application instance
        registry: ModelRegistry instance
    """
    try:
        Ingredient.ensure_indexes()
        Recipe.ensure_indexes()
    except Exception as e:
        logger.warning(f"ensure_indexes failed: {e}", exc_info=True)

    registry.register("Ingredient", Ingredient)
    registry.register("Recipe", Recipe)


# -----------------------------
# Exports
# -----------------------------

__all__ = [
    "Recipe",
    "Ingredient",
    "MODEL_CLASSES",
    "register_models",
    "get_models",
    "__models__",
]
