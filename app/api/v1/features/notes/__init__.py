"""Notes: private notes, and venue and work area notice boards."""
from .bp import __bpdescription__, __bpname__, __bpprefix__, __bptag__, blueprint, get_blueprint, notes_bp

__all__ = [
    "get_blueprint", "notes_bp", "blueprint",
    "__bpname__", "__bpprefix__", "__bptag__", "__bpdescription__",
]
