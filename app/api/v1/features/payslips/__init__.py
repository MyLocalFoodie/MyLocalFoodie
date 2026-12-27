"""Payslips: view your own, and issue them for your company."""
from .bp import __bpdescription__, __bpname__, __bpprefix__, __bptag__, blueprint, get_blueprint, payslips_bp

__all__ = [
    "get_blueprint", "payslips_bp", "blueprint",
    "__bpname__", "__bpprefix__", "__bptag__", "__bpdescription__",
]
