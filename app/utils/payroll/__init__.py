"""
Payroll utilities package for Le Repertoire application.

This package provides a backward-compatibility import facade for payroll utils,
re-exporting symbols from the concrete modules:

- Tax rate calculations (taxRates_utils.py)
- Leave accrual calculations (accrualRates_utils.py)
- Payroll processing helpers

NOTE:
With the new utils auto-registry (UTIL_NAMESPACE="payroll"), these functions
are also available through the registry (preferred for new code), e.g.:

    from flask import current_app
    from app.utils.utils_registry import get_utils_registry
    reg = get_utils_registry(current_app)
    calc_tax = reg.get_func("payroll.calculate_tax")
    result = calc_tax(85000)

This module remains to avoid breaking existing imports. You may remove it once
all call sites are migrated to the registry or direct module imports.
"""

from __future__ import annotations

import warnings

# --- One-time deprecation hint (does NOT break anything) ---
warnings.warn(
    "Importing payroll utils via 'app.utils.payroll' is deprecated. "
    "Prefer using the utils registry (e.g., reg.get_func('payroll.calculate_tax')) "
    "or import from the concrete modules "
    "'app.utils.payroll.taxRates_utils' / 'app.utils.payroll.accrualRates_utils'.",
    DeprecationWarning,
    stacklevel=2,
)

# Import tax utilities (preserve original surface)
from .taxRates_utils import (
    calculate_tax,
    calculate_period_amounts,
    calculate_period_amount,
    calculate_annual_tax,
    get_user_ytd_amounts,
    calculate_hourly_rate,
    calculate_annual_salary,
    calculate_superannuation,
    calculate_medicare_levy,
    calculate_lito,
    get_current_financial_year,
)

# Import leave and accrual utilities (preserve original surface)
from .accrualRates_utils import (
    calculate_service_period,
    calculate_leave_accrual,
    get_user_leave_summary,
    get_leave_summary,
    map_user_leave_data,
)

# Semantic version of this facade (not the underlying modules)
__version__ = "1.1.1"

# Explicit export list (unchanged, preserves compatibility)
__all__ = [
    # Tax calculation functions
    "calculate_tax",
    "calculate_period_amounts",
    "calculate_period_amount",
    "calculate_annual_tax",
    "get_user_ytd_amounts",
    "calculate_hourly_rate",
    "calculate_annual_salary",
    "calculate_superannuation",
    "calculate_medicare_levy",
    "calculate_lito",
    "get_current_financial_year",
    # Leave accrual functions
    "calculate_service_period",
    "calculate_leave_accrual",
    "get_user_leave_summary",
    "get_leave_summary",
    "map_user_leave_data",
]
