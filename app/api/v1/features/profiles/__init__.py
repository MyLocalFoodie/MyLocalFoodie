"""Profiles: seeing and changing staff details and photos."""
from .bp import __bpdescription__, __bpname__, __bpprefix__, __bptag__, blueprint, get_blueprint, profiles_bp

__all__ = [
    "get_blueprint", "profiles_bp", "blueprint",
    "__bpname__", "__bpprefix__", "__bptag__", "__bpdescription__",
]
