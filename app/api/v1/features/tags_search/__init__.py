# Export for direct import OR for registries that look for module-level blueprints
from .bp import bp as tags_search_bp, bp  # 'bp' present; also expose 'tags_search_bp' name

__all__ = ["bp", "tags_search_bp"]
