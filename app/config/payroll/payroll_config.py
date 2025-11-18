# app/config/payroll/payroll_config.py
"""
Static payroll configuration for Australian payroll calculations.

- Pure constants/module-level helpers (no I/O at import time).
- Compatible with auto-discovery/auto-registration via __registry_exports__.
- Provides optional dynamic loading of state tax configs (e.g., VIC / NSW).

Notes:
- State-specific thresholds/rates are maintained in sibling modules
  (e.g., vic_tax_config.py, nsw_tax_config.py). This module exposes a safe
  loader that degrades gracefully if a state file is absent.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, Optional

# -----------------------------
# Defaults / national settings
# -----------------------------

DEFAULT_PAYMENT_REFERENCE_PREFIX = "PAY"

SUPERANNUATION = {
    "rate": Decimal("0.12"),
    "max_quarterly_base": Decimal("62500"),
    "minimum_employee_earnings": Decimal("0"),
}

MEDICARE = {
    "levy_rate": Decimal("0.02"),
    "low_income_thresholds": {
        "single": Decimal("27222"),
        "single_upper": Decimal("34027"),
        "family": Decimal("45907"),
        "family_upper": Decimal("57383"),
        "child_additional": Decimal("4216"),
        "sapto_single": Decimal("43020"),
        "sapto_single_upper": Decimal("53775"),
        "sapto_family": Decimal("59886"),
        "sapto_family_upper": Decimal("74857"),
        "sapto_child_additional": Decimal("5270"),
    },
    "surcharge": {
        "tiers": {
            "base": {"threshold": Decimal("101000"), "rate": Decimal("0")},
            "tier1": {"threshold": Decimal("101001"), "end": Decimal("118000"), "rate": Decimal("0.01")},
            "tier2": {"threshold": Decimal("118001"), "end": Decimal("158000"), "rate": Decimal("0.0125")},
            "tier3": {"threshold": Decimal("158001"), "rate": Decimal("0.015")},
        },
        "family_threshold_base": Decimal("202000"),
        "family_tier1_end": Decimal("236000"),
        "family_tier2_end": Decimal("316000"),
        "family_tier3_start": Decimal("316001"),
        "family_child_additional": Decimal("1500"),
    },
}

STANDARD_HOURS = {
    "weekly": Decimal("38"),
    "fortnightly": Decimal("76"),
    "monthly": Decimal("164.67"),
    "annual": Decimal("1976"),
}

LEAVE_ENTITLEMENTS = {
    "annual_leave": {"hours": Decimal("152"), "accrual_type": "continuous", "loading_rate": Decimal("0.175")},
    "personal_carers_leave": {"hours": Decimal("76"), "accrual_type": "continuous"},
    "compassionate_leave": {"hours": Decimal("15.2"), "accrual_type": "per_instance"},
    "long_service_leave": {"accrual_rate": Decimal("0.013"), "accrual_type": "annual"},
    "parental_leave": {"weeks": Decimal("24"), "superannuation_paid": True},
}

TAX_BRACKETS = {
    "resident": [
        {"threshold": Decimal("0"), "rate": Decimal("0"), "base": Decimal("0")},
        {"threshold": Decimal("18201"), "rate": Decimal("0.16"), "base": Decimal("0")},
        {"threshold": Decimal("45001"), "rate": Decimal("0.30"), "base": Decimal("4288")},
        {"threshold": Decimal("135001"), "rate": Decimal("0.37"), "base": Decimal("31288")},
        {"threshold": Decimal("190001"), "rate": Decimal("0.45"), "base": Decimal("51638")},
    ],
    "non_resident": [
        {"threshold": Decimal("0"), "rate": Decimal("0.30"), "base": Decimal("0")},
        {"threshold": Decimal("135001"), "rate": Decimal("0.37"), "base": Decimal("40500")},
        {"threshold": Decimal("190001"), "rate": Decimal("0.45"), "base": Decimal("60850")},
    ],
}

STUDENT_LOANS = {
    "system_type": "marginal",
    "repayment_threshold": Decimal("67000"),
    "marginal_tiers": [
        {"lower": Decimal("67001"), "upper": Decimal("125000"), "rate": Decimal("0.15"), "base": Decimal("0")},
        {"lower": Decimal("125001"), "upper": Decimal("179285"), "rate": Decimal("0.17"), "base": Decimal("8700")},
        {"lower": Decimal("179286"), "upper": None, "rate": Decimal("0.10"), "base": Decimal("0"), "applies_to_total": True},
    ],
    "legacy_thresholds": {"hecs_help": Decimal("54435"), "note": "Replaced by marginal system from July 1, 2025"},
    "debt_reduction_2025": {"percentage": Decimal("0.20"), "applicable_date": "2025-06-01", "note": "Applied on 2025-06-01"},
}

TAX_OFFSETS = {
    "LITO": {
        "max_offset": Decimal("700"),
        "min_threshold": Decimal("37500"),
        "phase_out_threshold": Decimal("45000"),
        "phase_out_rate_1": Decimal("0.05"),
        "phase_out_rate_2": Decimal("0.015"),
        "cutout_threshold": Decimal("66667"),
    },
    "SAPTO": {
        "max_single": Decimal("2230"),
        "max_couple_each": Decimal("1602"),
        "max_illness_separated": Decimal("2040"),
        "single_threshold": Decimal("34919"),
        "single_cutout": Decimal("52759"),
        "couple_threshold": Decimal("30994"),
        "couple_cutout": Decimal("43810"),
        "shade_out_rate": Decimal("0.125"),
        "transferable": True,
    },
}

PAYROLL_TAX = {
    "note": "State-specific values maintained in state configuration files",
    "vic_threshold": Decimal("1000000"),
    "nsw_threshold": Decimal("1200000"),
}

PERIOD_DIVISORS = {"weekly": Decimal("52"), "fortnightly": Decimal("26"), "monthly": Decimal("12"), "quarterly": Decimal("4")}

WORKERS_COMPENSATION = {
    "note": "State-specific rates maintained in state configuration files",
    "vic_average_rate": Decimal("0.018"),
}

REPORTABLE_SUPER_THRESHOLD = Decimal("0")

FAIR_WORK = {
    "high_income_threshold": Decimal("183100"),
    "national_minimum_wage": {"hourly": Decimal("24.95"), "weekly": Decimal("948.00")},
}

PAYG_WITHHOLDING = {
    "formula_type": "linear",
    "rounding": "nearest_dollar",
    "rounding_rule_50c": "round_up",
    "cents_addition": Decimal("0.99"),
    "scales": {
        "1": "No TFN - no tax-free threshold",
        "2": "Resident - with tax-free threshold",
        "3": "Resident - no tax-free threshold",
        "4": "No TFN withholding",
        "5": "Working holiday maker",
        "6": "Foreign resident",
    },
    "unchanged_2025_26": True,
    "next_change_year": "2026-27",
}

TAX_OFFSET_WITHHOLDING_RATES = {
    "weekly": Decimal("0.019"),
    "fortnightly": Decimal("0.038"),
    "monthly": Decimal("0.083"),
    "quarterly": Decimal("0.25"),
}

LEAVE_MAPPING = {
    "annual_leave_balance": "annual_leave",
    "annual_leave_used": "annual_leave_taken",
    "sick_leave_balance": "sick_leave",
    "sick_leave_used": "sick_leave_taken",
    "personal_leave_balance": "personal_leave",
    "personal_leave_used": "personal_leave_taken",
    "carers_leave_balance": "carers_leave",
    "carers_leave_used": "carers_leave_taken",
    "long_service_leave_balance": "long_service_leave",
    "long_service_leave_used": "long_service_leave_taken",
    "parental_leave_balance": "parental_leave",
    "parental_leave_used": "parental_leave_taken",
}

MEDICARE_LEVY_ADJUSTMENT = {
    "weekly_family_threshold_base": Decimal("843.19"),
    "additional_per_child": Decimal("4027"),
    "shade_in_rate": Decimal("0.1"),
    "shade_out_divisor": Decimal("0.08"),
    "applicable_scales": [2, 6],
}

FINANCIAL_YEAR = {"start": "2025-07-01", "end": "2026-06-30", "label": "2025-26", "tax_year": 2026}

CONFIG_METADATA = {
    "version": "2025-26.1",
    "effective_date": "2025-07-01",
    "last_updated": "2025-10-08",
    "compliance_standards": [
        "Income Tax Assessment Act 1997",
        "Superannuation Guarantee (Administration) Act 1992",
        "Fair Work Act 2009",
        "Higher Education Support Act 2003 (as amended 2025)",
        "National Employment Standards",
        "ATO PAYG Withholding Schedule 1",
    ],
    "major_changes_2025_26": [
        "Superannuation Guarantee increased to 12%",
        "HELP/HECS restructured to marginal rate system",
        "Paid Parental Leave extended to 24 weeks",
        "Medicare Levy Surcharge thresholds indexed",
        "Maximum super contribution base reduced to $62,500/quarter",
        "PAYG tax scales unchanged (no tax cuts until 2026-27)",
    ],
}

# -----------------------------------
# State config dynamic loading helper
# -----------------------------------

_STATE_MODULES = {
    "VIC": "app.config.payroll.vic_tax_config",
    "NSW": "app.config.payroll.nsw_tax_config",
    # Future state files can be added here (QLD, WA, SA, TAS, NT, ACT)
}


def load_state_tax_config(state_code: str) -> Optional[Dict[str, Any]]:
    """
    Try to import a state-specific tax config module and return its PUBLIC export.

    Expected contract of state module:
      - Expose a dict named STATE_TAX (recommended)
        OR expose get_state_tax_config() -> dict

    Returns None if module or export isn't available.
    """
    if not state_code:
        return None

    module_name = _STATE_MODULES.get(state_code.strip().upper())
    if not module_name:
        return None

    try:
        mod = __import__(module_name, fromlist=["*"])
    except Exception:
        return None

    # Preferred: function accessor
    getter = getattr(mod, "get_state_tax_config", None)
    if callable(getter):
        try:
            data = getter()
            return data if isinstance(data, dict) else None
        except Exception:
            return None

    # Fallback: dict constant
    data = getattr(mod, "STATE_TAX", None)
    return data if isinstance(data, dict) else None


def get_config() -> Dict[str, Any]:
    """
    Snapshot all top-level configuration blocks as a single dict.

    Useful for debugging or for registry consumers that want one payload.
    """
    return {
        "DEFAULT_PAYMENT_REFERENCE_PREFIX": DEFAULT_PAYMENT_REFERENCE_PREFIX,
        "SUPERANNUATION": SUPERANNUATION,
        "MEDICARE": MEDICARE,
        "STANDARD_HOURS": STANDARD_HOURS,
        "LEAVE_ENTITLEMENTS": LEAVE_ENTITLEMENTS,
        "TAX_BRACKETS": TAX_BRACKETS,
        "STUDENT_LOANS": STUDENT_LOANS,
        "TAX_OFFSETS": TAX_OFFSETS,
        "PAYROLL_TAX": PAYROLL_TAX,
        "PERIOD_DIVISORS": PERIOD_DIVISORS,
        "WORKERS_COMPENSATION": WORKERS_COMPENSATION,
        "REPORTABLE_SUPER_THRESHOLD": REPORTABLE_SUPER_THRESHOLD,
        "FAIR_WORK": FAIR_WORK,
        "PAYG_WITHHOLDING": PAYG_WITHHOLDING,
        "TAX_OFFSET_WITHHOLDING_RATES": TAX_OFFSET_WITHHOLDING_RATES,
        "LEAVE_MAPPING": LEAVE_MAPPING,
        "MEDICARE_LEVY_ADJUSTMENT": MEDICARE_LEVY_ADJUSTMENT,
        "FINANCIAL_YEAR": FINANCIAL_YEAR,
        "CONFIG_METADATA": CONFIG_METADATA,
    }


# -----------------------------------
# Registry exports (auto-discovery)
# -----------------------------------

REGISTRY_NAMESPACE = "config.payroll"

__registry_exports__ = {
    "get_config": get_config,
    "load_state_tax_config": load_state_tax_config,
    "CONFIG_METADATA": CONFIG_METADATA,
}

def get_registry_exports() -> Dict[str, Any]:
    """Explicit export surface for the config registry."""
    return dict(__registry_exports__)

__all__ = [
    # Blocks
    "SUPERANNUATION",
    "MEDICARE",
    "STANDARD_HOURS",
    "LEAVE_ENTITLEMENTS",
    "TAX_BRACKETS",
    "STUDENT_LOANS",
    "TAX_OFFSETS",
    "PAYROLL_TAX",
    "PERIOD_DIVISORS",
    "WORKERS_COMPENSATION",
    "REPORTABLE_SUPER_THRESHOLD",
    "FAIR_WORK",
    "PAYG_WITHHOLDING",
    "TAX_OFFSET_WITHHOLDING_RATES",
    "LEAVE_MAPPING",
    "MEDICARE_LEVY_ADJUSTMENT",
    "FINANCIAL_YEAR",
    "CONFIG_METADATA",
    # Helpers
    "get_config",
    "load_state_tax_config",
    # Registry
    "REGISTRY_NAMESPACE",
    "get_registry_exports",
]
