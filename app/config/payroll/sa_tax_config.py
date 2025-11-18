# app/config/payroll/sa_tax_config.py
"""
South Australia Payroll Configuration Stub
"""

from decimal import Decimal

__state_code__ = "SA"
__version__ = "1.0.0"

STATE_CONFIG = {
    "payroll_tax": {
        "threshold": Decimal("1500000"),
        "rate": Decimal("0.048"),
        "note": "Indicative values pending SA Treasury publication."
    },
    "workers_comp": {
        "base_rate": Decimal("0.017"),
        "note": "SA industry average."
    },
    "long_service_leave": {
        "accrual_rate": Decimal("0.0135")
    }
}


def get_state_tax_config():
    """Return the SA STATE_CONFIG dict."""
    return STATE_CONFIG


__all__ = ["STATE_CONFIG", "get_state_tax_config", "__state_code__", "__version__"]
