# app/config/payroll/nt_tax_config.py
"""
Northern Territory Payroll Configuration Stub
"""

from decimal import Decimal

__state_code__ = "NT"
__version__ = "1.0.0"

STATE_CONFIG = {
    "payroll_tax": {
        "threshold": Decimal("1500000"),
        "rate": Decimal("0.055"),
        "note": "Placeholder pending NT Treasury update for FY2025–26."
    },
    "workers_comp": {
        "base_rate": Decimal("0.019"),
        "note": "NT industry-wide average."
    },
    "long_service_leave": {
        "accrual_rate": Decimal("0.013")
    }
}


def get_state_tax_config():
    """Return the NT STATE_CONFIG dict."""
    return STATE_CONFIG


__all__ = ["STATE_CONFIG", "get_state_tax_config", "__state_code__", "__version__"]
