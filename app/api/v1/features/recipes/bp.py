"""Recipes API. The rules are in app/services/recipes/recipes_services.py."""
from functools import wraps

from flask import Blueprint, g, jsonify, request
from werkzeug.exceptions import RequestEntityTooLarge

from app.services.photos import photos_services as photos
from app.services.recipes.recipes_services import ChangedError, NotAllowedError, RecipesService
from app.utils.auth.decorators import require_auth

__bpname__ = "feature_recipes"
__bpprefix__ = "/api/v1/recipes"
__bptag__ = "Recipes"
__bpdescription__ = "Edit recipes and their photos, and remove them from My recipes or the venue's list"

recipes_bp = blueprint = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)


def get_blueprint() -> Blueprint:
    return recipes_bp


def recipes_view(view):
    """Pass the view a RecipesService for the signed-in person, and report errors as JSON."""
    @wraps(view)
    @require_auth
    def wrapper(**kwargs):
        try:
            return jsonify(view(RecipesService(g.user.get("payroll_id")), **kwargs))
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        except NotAllowedError as e:
            return jsonify({"error": str(e)}), 403
        except ChangedError as e:
            return jsonify({"error": str(e)}), 409
        except RequestEntityTooLarge:
            return jsonify({"error": "This photo is too big. Choose a smaller one."}), 413
        except photos.PhotoStorageError as e:
            return jsonify({"error": str(e)}), 503
        except LookupError as e:
            if type(e) is not LookupError:  # a KeyError or IndexError is a bug
                raise
            return jsonify({"error": str(e)}), 404
    return wrapper


@recipes_bp.put("/<recipe_id>")
@recipes_view
def update_recipe(recipes, recipe_id):
    """JSON: version, and any of the fields from RecipesService.to_form."""
    return recipes.update_recipe(recipe_id, request.get_json(silent=True))


@recipes_bp.put("/<recipe_id>/photo")
@recipes_view
def set_photo(recipes, recipe_id):
    """The request body is the picture itself. ?version= is the one from RecipesService.to_form."""
    request.max_content_length = photos.MAX_BYTES
    return recipes.set_photo(recipe_id, request.get_data(), request.args.get("version"))


@recipes_bp.delete("/<recipe_id>/photo")
@recipes_view
def remove_photo(recipes, recipe_id):
    return recipes.set_photo(recipe_id, None, request.args.get("version"))


@recipes_bp.delete("/<recipe_id>/mine")
@recipes_view
def remove_from_mine(recipes, recipe_id):
    recipes.remove_from_mine(recipe_id)
    return {"success": True}


@recipes_bp.delete("/<recipe_id>/venue")
@recipes_view
def remove_from_venue(recipes, recipe_id):
    recipes.remove_from_venue(recipe_id)
    return {"success": True}
