# app/config/payroll/tas_tax_config.py
"""
Tasmania Payroll Configuration Stub
"""

from decimal import Decimal

__state_code__ = "TAS"
__version__ = "1.0.0"

STATE_CONFIG = {
    "payroll_tax": {
        "threshold": Decimal("1250000"),
        "rate": Decimal("0.065"),
        "note": "Placeholder values for FY2025–26."
    },
    "workers_comp": {
        "base_rate": Decimal("0.018"),
        "note": "Tasmanian average rate estimate."
    },
    "long_service_leave": {
        "accrual_rate": Decimal("0.013")
    }
}


def get_state_tax_config():
    """Return the TAS STATE_CONFIG dict."""
    return STATE_CONFIG


__all__ = ["STATE_CONFIG", "get_state_tax_config", "__state_code__", "__version__"]
