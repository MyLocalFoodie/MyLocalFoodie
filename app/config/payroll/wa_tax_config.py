# app/config/payroll/wa_tax_config.py
"""
Western Australia Payroll Configuration Stub
"""

from decimal import Decimal

__state_code__ = "WA"
__version__ = "1.0.0"

STATE_CONFIG = {
    "payroll_tax": {
        "threshold": Decimal("1000000"),
        "rate": Decimal("0.055"),
        "note": "Placeholder values for FY2025–26."
    },
    "workers_comp": {
        "base_rate": Decimal("0.0175"),
        "note": "WA average premium rate."
    },
    "long_service_leave": {
        "accrual_rate": Decimal("0.0129")
    }
}


def get_state_tax_config():
    """Return the WA STATE_CONFIG dict."""
    return STATE_CONFIG


__all__ = ["STATE_CONFIG", "get_state_tax_config", "__state_code__", "__version__"]
