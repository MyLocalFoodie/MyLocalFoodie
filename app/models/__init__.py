"""Register the models that expose application registry hooks."""


def auto_register_models(app):
    from app.models.events import register_models as register_events
    from app.models.tags.tags_models import register_models as register_tags

    register_events(app)
    register_tags(app)
