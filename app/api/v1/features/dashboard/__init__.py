"""The dashboard: to-dos, who's working, the viewer's shifts and notices."""
from .bp import __bpdescription__, __bpname__, __bpprefix__, __bptag__, blueprint, dashboard_bp, get_blueprint

__all__ = [
    "get_blueprint", "dashboard_bp", "blueprint",
    "__bpname__", "__bpprefix__", "__bptag__", "__bpdescription__",
]
