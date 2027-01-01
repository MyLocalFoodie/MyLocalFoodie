"""
Recipes: who can edit them, and take them off each list.

Everyone signed in can see every recipe in the global list. A new recipe appears in
its author's My recipes, their venue's list and the global list.

| Action                      | Who                                    | What changes                       |
|-----------------------------|----------------------------------------|------------------------------------|
| Edit                        | The author                             | All three lists                    |
| Edit                        | A manager of a more junior author      | Venue and global lists. The author |
|                             |                                        | keeps their own version, and gets  |
|                             |                                        | the edited one as a new copy       |
| Remove from My recipes      | The author                             | Only My recipes                    |
| Remove from the venue list  | Executive and senior management (EXE   | Only the venue's list              |
|                             | and SRM: sous chefs up), own venue and |                                    |
|                             | department                             |                                    |
| Remove from the global list | Nobody                                 |                                    |

A manager is someone at a higher role level than the author, in the same department: in
the recipe's work area for MGT and DPM, or anywhere in its venue for EXE and SRM.
Everyone else, including sub-department leads (SDM), edits only their own recipes.
Departments are the first part of the role ID (BOH kitchen, FOH front of house, GSH, ADM),
so a bar or restaurant manager can't edit or remove the kitchen's recipes, or the reverse.

The lists share one record, because the venue and global versions are always the same.
When a manager edits it, the author's version is first saved as a separate personal copy.
"""
from __future__ import annotations

import re
from html import escape
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional, Tuple

from mongoengine.errors import SaveConditionError

from app.models.recipe.recipe_models import Recipe
from app.models.tags.tags_models import lower_case_tags
from app.services.photos import photos_services as photos
from app.services.recipe_generator.recipe_generator_services import DIFFICULTIES, dietary_labels
from app.utils.auth.auth_utils import USERS_COLLECTION, _get_db

SERVICE_NAMESPACE = "recipes"
SERVICE_PRIORITY = 100

# Levels that manage other people's recipes, lowest to highest, from the permissions set
# for Le Repertoire (utils/permissions_system.py in beta.LeRepertoire). MGT was off there
# for recipes, but work area managers can edit their juniors' recipes here.
RANKS = {"DPM": 1, "MGT": 2, "SRM": 3, "EXE": 4}
SENIOR = RANKS["SRM"]
MAX_ROWS = 200
MAX_TAGS, MAX_TAG_LENGTH = 20, 64  # the longest name in the tag list (Tag model)

# field -> (label, longest)
TEXT_FIELDS = {
    "title": ("Name", 200), "description": ("Description", 5000), "cuisine": ("Cuisine", 100),
    "cookery_method": ("Cookery method", 200), "storage": ("Storage", 2000), "shelf_life": ("Shelf life", 200),
}
# field -> (label, lowest, highest)
NUMBER_FIELDS = {
    "prep_time": ("Prep time", 0, 10000), "cook_time": ("Cook time", 0, 10000), "servings": ("Servings", 1, 10000),
}
STAFF_FIELDS = {
    "_id": 0, "payroll_id": 1, "role_id": 1, "venue_id": 1, "work_area_id": 1,
    "first_name": 1, "last_name": 1, "preferred_name": 1,
}


# Saved as meal_type -> the tags that mean the same, for recipes with no category saved
CATEGORIES = {
    "appetizer": ("appetizer", "appetizers", "appetiser", "appetisers", "starter", "starters", "entree", "entrée", "canape", "canapé"),
    "main": ("main", "mains", "main course", "main dish"),
    "side": ("side", "sides", "side dish"),
    "dessert": ("dessert", "desserts"),
    "beverage": ("beverage", "beverages", "drink", "drinks", "cocktail", "cocktails"),
}


class NotAllowedError(Exception):
    """The signed-in user may not do this."""


class ChangedError(Exception):
    """Someone else changed the recipe after it was opened for editing."""

    def __init__(self):
        super().__init__("Someone else has changed this recipe. Reload the page and try again.")


class _LineExtractor(HTMLParser):
    """Collect the text of an HTML fragment, one line per block element."""
    BLOCKS = {"div", "p", "li", "br", "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text = ""

    def handle_starttag(self, tag, attrs):
        if tag in self.BLOCKS:
            self.text += "\n"

    def handle_endtag(self, tag):
        if tag in self.BLOCKS:
            self.text += "\n"

    def handle_data(self, data):
        self.text += data


def _lines(text: str) -> List[str]:
    # The Coster's editor adds zero-width spaces to hold the cursor
    lines = (" ".join(line.split()) for line in text.replace("\u200b", "").split("\n"))
    return [line for line in lines if line]


def html_to_lines(html: str) -> List[str]:
    """Turn the Recipe Coster's instruction HTML into plain text lines."""
    parser = _LineExtractor()
    parser.feed(html)
    parser.close()
    return _lines(parser.text)


def can_view(recipe: Recipe, payroll_id: Optional[str]) -> bool:
    """Everyone can see a recipe, except an author's own version of one."""
    return not recipe.personal_copy or bool(payroll_id and recipe.payroll_id == payroll_id)


def _rank(person: Dict[str, Any]) -> int:
    return RANKS.get(((person.get("role_id") or "").split("-") + [""])[1], 0)


def _department(person: Dict[str, Any]) -> str:
    return (person.get("role_id") or "").split("-")[0]


def _text(value: Any, label: str, longest: int) -> str:
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ValueError(f"{label} must be text")
    if len(value.strip()) > longest:
        raise ValueError(f"{label} can be up to {longest} characters")
    return value.strip()


def _whole_number(value: Any, label: str, lowest: int, highest: int) -> Optional[int]:
    if value is None:
        return None
    if type(value) is not int or not lowest <= value <= highest:
        raise ValueError(f"{label} must be a whole number from {lowest} to {highest}")
    return value


def _difficulties(saved: Optional[str]) -> List[str]:
    """The generator's choices, plus the saved one if it isn't among them."""
    return [*DIFFICULTIES, *([saved] if saved and saved not in DIFFICULTIES else [])]


def _version(recipe: Recipe) -> str:
    # MongoDB keeps milliseconds
    return recipe.updated_at.isoformat(timespec="milliseconds") if recipe.updated_at else ""


def to_steps(instructions: Any) -> Tuple[List[Dict[str, Any]], bool]:
    """
    A recipe's steps as {"text", "time"}, and whether the page should number them.

    Recipe Coster text is only numbered here if its author numbered every line in order.
    Otherwise it's shown as written, because it may have headings or its own numbering.
    """
    steps: List[Dict[str, Any]] = []
    as_written = False
    for item in instructions or []:
        if isinstance(item.get("content"), str):
            as_written = True
            steps += [{"text": line, "time": None} for line in html_to_lines(item["content"])]
        else:
            text = next((item[k] for k in ("step", "text", "instruction", "description") if item.get(k)), "")
            steps.append({"text": " ".join(str(text).split()), "time": item.get("time")})
    steps = [step for step in steps if step["text"]]
    if not as_written:
        return steps, True
    own_numbers = [re.match(r"(\d+)[.)]\s+(?=\S)", step["text"]) for step in steps]
    if not all(m and int(m[1]) == i for i, m in enumerate(own_numbers, 1)):
        return steps, False
    return [{**step, "text": step["text"][m.end():]} for step, m in zip(steps, own_numbers)], True


def _shown(ingredient: Dict[str, Any]) -> Dict[str, str]:
    """An ingredient as edited. The Recipe Coster saves qty, ru and comments."""
    def first(*keys: str) -> str:
        return next((str(ingredient[k]) for k in keys if ingredient.get(k) not in (None, "")), "")
    return {"name": first("name"), "quantity": first("quantity", "qty"),
            "unit": first("unit", "ru"), "notes": first("notes", "comments")}


class RecipesService:
    """Changing recipes, for one signed-in person."""

    def __init__(self, payroll_id: Optional[str]):
        self.users = _get_db()[USERS_COLLECTION]
        # Loaded each time, so a role change or deactivation applies straight away
        viewer = self.users.find_one(
            {"payroll_id": payroll_id, "status": {"$ne": "inactive"}}, STAFF_FIELDS) if payroll_id else None
        if not viewer:
            raise NotAllowedError("Your account isn't linked to an active staff record")
        self.viewer = viewer

    # ----- Rules -----
    def is_author(self, recipe: Recipe) -> bool:
        return recipe.payroll_id == self.viewer["payroll_id"]

    def can_edit(self, recipe: Recipe) -> bool:
        """Also decides who sees what the recipe costs."""
        return self.is_author(recipe) or self._manages(recipe)

    def permissions(self, recipe: Recipe) -> Dict[str, bool]:
        return {
            "edit": self.can_edit(recipe),
            "remove_mine": self.is_author(recipe) and not recipe.removed_by_author,
            "remove_venue": (_rank(self.viewer) >= SENIOR and self._in_venue_list(recipe)
                             and self._same_department(recipe, self._author(recipe))),
        }

    def _in_venue_list(self, recipe: Recipe) -> bool:
        """Whether the recipe is in the viewer's own venue's list."""
        return bool(recipe.venue_id and recipe.venue_id == self.viewer.get("venue_id")
                    and not recipe.removed_from_venue and not recipe.personal_copy)

    def _author(self, recipe: Recipe) -> Optional[Dict[str, Any]]:
        return self.users.find_one({"payroll_id": recipe.payroll_id}, STAFF_FIELDS) if recipe.payroll_id else None

    def _same_department(self, recipe: Recipe, author: Optional[Dict[str, Any]]) -> bool:
        if author:
            return bool(_department(author)) and _department(author) == _department(self.viewer)
        # The author's staff record is gone, so go by where the recipe was made
        return bool(recipe.work_area_id) and recipe.work_area_id == self.viewer.get("work_area_id")

    def _manages(self, recipe: Recipe) -> bool:
        rank = _rank(self.viewer)
        if not rank or not self._in_venue_list(recipe):
            return False
        if rank < SENIOR and (
                not recipe.work_area_id or recipe.work_area_id != self.viewer.get("work_area_id")):
            return False
        author = self._author(recipe)
        return bool(author) and self._same_department(recipe, author) and rank > _rank(author)

    def _get(self, recipe_id: str) -> Recipe:
        recipe = Recipe.objects(recipe_id=recipe_id).first()
        # Someone's own version gets the same answer as a recipe that doesn't exist
        if not recipe or not can_view(recipe, self.viewer["payroll_id"]):
            raise LookupError("This recipe no longer exists")
        return recipe

    # ----- Removing -----
    def remove_from_mine(self, recipe_id: str) -> None:
        recipe = self._get(recipe_id)
        if not self.is_author(recipe):
            raise NotAllowedError("You can only remove your own recipes from My recipes")
        Recipe.objects(pk=recipe.pk).update_one(set__removed_by_author=True)

    def remove_from_venue(self, recipe_id: str) -> None:
        recipe = self._get(recipe_id)
        if not self.permissions(recipe)["remove_venue"]:
            raise NotAllowedError("Only senior management in the same department can remove recipes from their venue's list")
        Recipe.objects(pk=recipe.pk).update_one(set__removed_from_venue=True)

    # ----- Editing -----
    def to_form(self, recipe: Recipe) -> Dict[str, Any]:
        """What the edit page shows, in the form that update_recipe takes back."""
        steps, numbered = to_steps(recipe.instructions)
        return {
            "recipe_id": recipe.recipe_id,
            "version": _version(recipe),
            **{field: getattr(recipe, field) or "" for field in TEXT_FIELDS},
            **{field: getattr(recipe, field) for field in NUMBER_FIELDS},
            "title": recipe.title or recipe.name or "",
            "tags": lower_case_tags(recipe.tags),
            "dietary": lower_case_tags(recipe.dietary),
            "difficulty": recipe.difficulty or "",
            "difficulty_options": _difficulties(recipe.difficulty),
            "meal_type": recipe.meal_type or "",
            "ingredients": [{"row": i, **_shown(item)} for i, item in enumerate(recipe.ingredients or [])],
            "instructions": [step["text"] for step in steps],
            "numbered": numbered,
        }

    def update_recipe(self, recipe_id: str, data: Any) -> Dict[str, Any]:
        recipe = self._get_to_edit(recipe_id)
        if not isinstance(data, dict):
            raise ValueError("Missing recipe details")
        # Ingredients are matched to the saved ones by position, so both must be the same version
        if data.get("version") != _version(recipe):
            raise ChangedError()

        changes: Dict[str, Any] = {
            field: _text(data[field], *limits) for field, limits in TEXT_FIELDS.items() if field in data}
        changes.update({field: _whole_number(data[field], *limits)
                        for field, limits in NUMBER_FIELDS.items() if field in data})
        if "title" in changes:
            if not changes["title"]:
                raise ValueError("Enter a name")
            changes["name"] = changes["title"]
        changes.update(self._labels(recipe, data))
        if "ingredients" in data:
            changes.update(self._ingredients(recipe, data["ingredients"]))
        if "instructions" in data:
            changes["instructions"] = self._instructions(recipe, data["instructions"])
        if recipe.costing and changes.get("servings", recipe.servings) != recipe.servings:
            changes["costing"] = {**recipe.costing, "out_of_date": True}
        return self._save(recipe, changes)

    def set_photo(self, recipe_id: str, data: Optional[bytes], version: Optional[str] = None) -> Dict[str, Any]:
        """Add or replace the photo, or remove it if data is None. Only checks the version if it's given."""
        recipe = self._get_to_edit(recipe_id)
        if version and version != _version(recipe):
            raise ChangedError()
        old, new = recipe.img_url, photos.save(data) if data is not None else None
        try:
            # display_url is the older field for the same picture
            result = self._save(recipe, {"img_url": new, "display_url": None})
        except Exception:
            photos.remove_quietly(new)
            raise
        if old and not Recipe.objects(img_url=old).first():  # the author's own version may still use it
            photos.remove_quietly(old)
        return {**result, "img_url": new}

    def _get_to_edit(self, recipe_id: str) -> Recipe:
        recipe = self._get(recipe_id)
        if not self.permissions(recipe)["edit"]:
            raise NotAllowedError("You can't edit this recipe")
        return recipe

    def _save(self, recipe: Recipe, changes: Dict[str, Any]) -> Dict[str, Any]:
        """Save someone's changes, first keeping the author's version if it's a manager's edit."""
        opened_at, own_version = recipe.updated_at, None
        # Nothing to keep if the author removed it, or if this is already someone else's version
        if (not self.is_author(recipe) and not recipe.removed_by_author
                and recipe.edited_by in (None, recipe.payroll_id)):
            own_version = self._keep_authors_version(recipe)
        for field, value in changes.items():
            setattr(recipe, field, value)
        recipe.edited_by = self.viewer["payroll_id"]
        recipe.edited_by_name = " ".join(filter(None, [
            self.viewer.get("preferred_name") or self.viewer.get("first_name"), self.viewer.get("last_name")]))
        try:
            # Checked again as part of the save, in case someone else has saved since the check above
            recipe.save(save_condition={"updated_at": opened_at})
        except SaveConditionError:
            if own_version:
                own_version.delete()
            raise ChangedError() from None
        return {"recipe_id": recipe.recipe_id, "version": _version(recipe)}

    @staticmethod
    def _keep_authors_version(recipe: Recipe) -> Recipe:
        saved = recipe.to_mongo().to_dict()
        copy = Recipe.from_dict({**saved, "recipe_id": None})
        copy.personal_copy = True
        copy.save()
        return copy

    @staticmethod
    def _labels(recipe: Recipe, data: Dict[str, Any]) -> Dict[str, Any]:
        """The new tags, dietary labels, difficulty and category."""
        changes: Dict[str, Any] = {}
        if "tags" in data:
            if not isinstance(data["tags"], list):
                raise ValueError("Tags must be a list")
            changes["tags"] = lower_case_tags(_text(tag, "Each tag", MAX_TAG_LENGTH) for tag in data["tags"])
            if len(changes["tags"]) > MAX_TAGS:
                raise ValueError(f"Recipes can have up to {MAX_TAGS} tags")
        if "dietary" in data:
            if not isinstance(data["dietary"], list):
                raise ValueError("Dietary labels must be a list")
            chosen = lower_case_tags(_text(label, "Each dietary label", 200) for label in data["dietary"])
            saved = lower_case_tags(recipe.dietary)  # can be kept, whatever their format
            new = dietary_labels([label for label in chosen if label not in saved])
            changes["dietary"] = [label for label in saved if label in chosen] + new
        if "difficulty" in data:
            difficulty = data["difficulty"] or None
            if difficulty and difficulty not in _difficulties(recipe.difficulty):
                raise ValueError("Choose a difficulty from the list")
            changes["difficulty"] = difficulty
        if "meal_type" in data:
            category = data["meal_type"] or None
            if category and category not in (*CATEGORIES, recipe.meal_type):
                raise ValueError("Choose a category from the list")
            changes["meal_type"] = category
        return changes

    @staticmethod
    def _ingredients(recipe: Recipe, rows: Any) -> Dict[str, Any]:
        """The new ingredients. Costs that no longer apply are dropped, and the costing marked."""
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise ValueError("Ingredients must be a list")
        if len(rows) > MAX_ROWS:
            raise ValueError(f"Recipes can have up to {MAX_ROWS} ingredients")
        saved = [dict(item) for item in recipe.ingredients or []]
        from_coster = any("qty" in item for item in saved)
        result, recost, used = [], False, set()
        for row in rows:
            new = {key: _text(row.get(key), f"Ingredient {key}", 500 if key == "notes" else 200)
                   for key in ("name", "quantity", "unit", "notes")}
            if not new["name"]:
                raise ValueError("Enter a name for each ingredient")
            index = row.get("row")
            known = type(index) is int and 0 <= index < len(saved) and index not in used
            if known:
                used.add(index)
            item = saved[index] if known else {}
            old = _shown(item)
            changed = {key for key in new if new[key] != old[key]}
            coster_keys = "qty" in item if known else from_coster
            names = dict(quantity="qty", unit="ru", notes="comments") if coster_keys else {}
            for key in changed:
                value: Any = new[key]
                if key == "quantity" and re.fullmatch(r"\d{1,9}(\.\d{1,6})?", value):
                    value = float(value) if "." in value else int(value)
                item[names.get(key, key)] = value
            if changed - {"notes"}:
                recost = True
                item.pop("cost", None)
                item.pop("subtotal", None)
                if changed & {"name", "unit"}:
                    for key in ("supplier", "pu", "su", "suc", "ruc"):
                        item.pop(key, None)
                elif isinstance(item.get("ruc"), (int, float)) and isinstance(item.get("qty"), (int, float)):
                    item["subtotal"] = round(item["ruc"] * item["qty"], 4)
            result.append(item)
        changes: Dict[str, Any] = {"ingredients": result}
        if recipe.costing and (recost or len(used) != len(saved)):
            changes["costing"] = {**recipe.costing, "out_of_date": True}
        return changes

    @staticmethod
    def _instructions(recipe: Recipe, rows: Any) -> List[Dict[str, Any]]:
        """The new steps, saved in the recipe's own format."""
        if not isinstance(rows, list) or len(rows) > MAX_ROWS:
            raise ValueError(f"Instructions must be a list of up to {MAX_ROWS} steps")
        texts = [text for text in (" ".join(_text(row, "Each step", 2000).split()) for row in rows) if text]
        saved = [dict(item) for item in recipe.instructions or []]
        steps, numbered = to_steps(saved)
        if texts == [step["text"] for step in steps]:
            return saved  # keeps the Recipe Coster's bold and headings
        if any("content" in item for item in saved):
            lines = [f"{i}. {text}" for i, text in enumerate(texts, 1)] if numbered else texts
            return [{"content": "".join(f"<div>{escape(line)}</div>" for line in lines)}] if lines else []
        times = {step["text"]: step["time"] for step in steps if step["time"]}
        return [{"step": text, **({"time": times[text]} if text in times else {})} for text in texts]


SERVICE_EXPORTS = {"RecipesService": RecipesService}
