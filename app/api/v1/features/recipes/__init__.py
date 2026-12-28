"""Recipes: editing, and removing from My recipes and the venue's list."""
from .bp import __bpdescription__, __bpname__, __bpprefix__, __bptag__, blueprint, get_blueprint, recipes_bp

__all__ = [
    "get_blueprint", "recipes_bp", "blueprint",
    "__bpname__", "__bpprefix__", "__bptag__", "__bpdescription__",
]
