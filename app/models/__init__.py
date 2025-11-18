"""
Models package auto-registration.

This module provides auto-registration for all models in the application.
"""

def auto_register_models(app):
    """
    Auto-register all models with the ModelRegistry.

    This function is called during app initialization to register
    all MongoEngine models that have a register_models() function.

    Args:
        app: Flask application instance
    """
    # Register Event model
    try:
        from app.models.events import register_models as register_events
        register_events(app)
    except Exception as e:
        app.logger.debug(f"Event model registration skipped: {e}")

    # Register Tag model
    try:
        from app.models.tags.tags_models import register_models as register_tags
        register_tags(app)
    except Exception as e:
        app.logger.debug(f"Tag model registration skipped: {e}")

    # Add other model registrations here as needed
    # Example:
    # try:
    #     from app.models.recipe.recipe_models import register_models as register_recipes
    #     register_recipes(app)
    # except Exception as e:
    #     app.logger.debug(f"Recipe model registration skipped: {e}")

__all__ = ["auto_register_models"]
