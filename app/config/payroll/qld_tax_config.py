# app/config/payroll/qld_tax_config.py
"""
Queensland Payroll Configuration Stub

This module provides placeholder payroll and workers' compensation rates
for Queensland. It conforms to the expected STATE_CONFIG schema so that
the registry can safely import and extend it later.
"""

from decimal import Decimal

__state_code__ = "QLD"
__version__ = "1.0.0"

STATE_CONFIG = {
    "payroll_tax": {
        "threshold": Decimal("1300000"),
        "rate": Decimal("0.045"),
        "note": "Placeholder values – update when official 2025–26 figures are released."
    },
    "workers_comp": {
        "base_rate": Decimal("0.016"),
        "note": "Approximate industry average rate."
    },
    "long_service_leave": {
        "accrual_rate": Decimal("0.013"),
        "note": "Default continuous accrual; confirm with Fair Work QLD."
    }
}


def get_state_tax_config():
    """Return the QLD STATE_CONFIG dict."""
    return STATE_CONFIG


__all__ = ["STATE_CONFIG", "get_state_tax_config", "__state_code__", "__version__"]
