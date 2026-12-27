"""Job descriptions: what each role is expected to do."""
from .bp import (
    __bpdescription__, __bpname__, __bpprefix__, __bptag__, blueprint, get_blueprint, job_descriptions_bp)

__all__ = [
    "get_blueprint", "job_descriptions_bp", "blueprint",
    "__bpname__", "__bpprefix__", "__bptag__", "__bpdescription__",
]
