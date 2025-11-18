# app/config/payroll/act_tax_config.py
"""
Australian Capital Territory Payroll Configuration Stub
"""

from decimal import Decimal

__state_code__ = "ACT"
__version__ = "1.0.0"

STATE_CONFIG = {
    "payroll_tax": {
        "threshold": Decimal("2200000"),
        "rate": Decimal("0.065"),
        "note": "Placeholder until official 2025–26 ACT Revenue Office update."
    },
    "workers_comp": {
        "base_rate": Decimal("0.018"),
        "note": "Approximate rate for white-collar averages."
    },
    "long_service_leave": {
        "accrual_rate": Decimal("0.013")
    }
}


def get_state_tax_config():
    """Return the ACT STATE_CONFIG dict."""
    return STATE_CONFIG


__all__ = ["STATE_CONFIG", "get_state_tax_config", "__state_code__", "__version__"]
