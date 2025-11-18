# ---------------------------------------------------------------------------------#
#                app/config/payroll/nsw_tax_config.py (MongoEngine-ready)          #
#                                                                                  #
#   New South Wales payroll & related state settings for the 2025–26 FY.           #
#   Import-time safe. Designed for MongoEngine usage and registry auto-discovery.  #
#                                                                                  #
#   Migration Notes                                                                #
#   - Preserved all keys/structure from the provided draft; removed inline         #
#     contentReference[...] markers and placeholder commas.                        #
#   - Added BSON-safe Decimal handling (optional Decimal128) for MongoEngine.      #
#     Default remains permissive (string-serialized Decimals when requested).      #
#   - Added optional registry exports/hooks matching our VIC module for symmetry.  #
#   - Validators are intentionally light and non-fatal for production startup.     #
#                                                                                  #
#   Assumptions                                                                    #
#   - Your config registry auto-discovers *_config.py and can read CONFIGS,        #
#     validate_config, and register_config, as in the VIC file.                    #
#   - No I/O at import; helpers are pure and read-only.                            #
# ---------------------------------------------------------------------------------#

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, Mapping
import os

try:
    # Optional, available via bson (PyMongo). Used only if explicitly requested.
    from bson.decimal128 import Decimal128
except Exception:  # pragma: no cover - environments without bson
    Decimal128 = None  # type: ignore

# ---------------------------------------------------------------------------------#
#                                 STATE CONFIG (NSW)                                #
# ---------------------------------------------------------------------------------#

STATE_CONFIG: Dict[str, Any] = {
    "payroll_tax": {
        "threshold": Decimal("1200000"),            # Annual threshold $1.2M
        # NSW does not specify a fixed monthly threshold; it varies by month length.
        "rate": Decimal("0.0545"),                  # 5.45% tax rate (single statewide rate)
        # Grouping rules for related businesses:
        "grouping_rules": "Grouping of related businesses applies",
        "related_entity_test": True,
    },

    "workers_comp": {
        "average_rate": Decimal("0.0187"),          # ~1.87% scheme average
        "base_rate": Decimal("0.0187"),             # Base varies by industry; using scheme average
        "minimum_premium": Decimal("240"),          # Minimum premium $240
        "small_employer_threshold": Decimal("30000"),   # Small if APP < $30k (not experience-rated)
        "experience_rating_applies": True,
        "experience_rating_threshold": Decimal("30000"), # >$30k premium -> experience-rated
        "max_annual_increase": Decimal("0.30"),      # 30% cap on premium rate change
        "remuneration_index": Decimal("0.0370"),     # 3.70% wage indexation for 2025–26
        # Discounts and payment schedule:
        "early_payment_discount_1": {"rate": Decimal("0.05"), "due_date": "2025-07-31"},
        # (No second discount tier in NSW)
        "standard_due_date": "2025-07-31",          # Annual premium due date
        "annual_due": "2025-07-31",
        # Installment options: monthly/quarterly available (not explicitly listed here)
        # (large_employer_cert_date/small_employer_cert_date not applicable in NSW scheme)
        "industry_classifications": 538,            # Number of WIC classifications
        "gazette_reference": "NSW Govt Gazette No. TBD (Premium Rates 2025–26)",
        "gazette_date": "2025-06-01",               # Conservative placeholder date (safe string)
    },

    "long_service_leave": {
        "accrual_rate": Decimal("0.0166667"),       # 1/60 per year (~0.8667 weeks/yr)
        "accrual_weeks_per_year": Decimal("0.8667"),
        "accrual_basis": "ordinary_earnings",       # Accrued on ordinary pay (no overtime)
        "accrual_from_day_one": True,
        "minimum_service_entitlement": 5,           # Pro-rata possible after 5 yrs (special conditions)
        "minimum_service_take_leave": 10,           # Can take leave after 10 years
        "vesting_period": 10,                       # Fully vests at 10 years
        "payment_basis": "ordinary_weekly_pay",
        "payment_calculation_periods": [52, 260],   # Compare last 52 vs 260 weeks
        "payment_uses_highest": True,               # Use higher average pay rate
        "half_pay_double_duration": True,           # Allowed by agreement
        "double_pay_half_duration": False,          # Not permitted (no cash-out)
        "portable_schemes": {
            "construction": {
                "authority": "Long Service Corporation",
                "levy_rate": Decimal("0.0025"),     # 0.25% of project value
                "accrual_equivalent": Decimal("0.0167"),  # ~8.67 wks / 10 yrs
                "registration_deadline_days": 90,
            },
            "contract_cleaning": {
                "authority": "Long Service Corporation",
                "levy_rate": Decimal("0.01"),       # 1.0% of wages (since 2021)
                "accrual_equivalent": Decimal("0.0167"),
                "registration_deadline_days": 90,
            },
            "community_services": {
                "authority": "Long Service Corporation",
                "levy_rate": Decimal("0.017"),      # 1.7% of wages (starting 2025)
                "accrual_equivalent": Decimal("0.0167"),
                "registration_deadline_days": 90,
            },
        },
        "quarterly_returns": True,                  # Portable schemes require quarterly returns
        "levy_payment_days_after_invoice": 14,      # ~14 days after invoice for levy payment
    },

    "other_levies": {
        "emergency_services_levy": {
            "name": "Emergency Services Levy (Insurance)",
            "commencement": "ongoing (insurance-based)",
            "property_based": False,                # Still on insurance policies
            "covers": ["fire", "rescue", "SES"],
            "note": "Planned transition to property-based levy (date TBA)",
        },
        "waste_levy": {
            "metropolitan": Decimal("171.20"),     # $171.20 per tonne metro
            "regional": Decimal("99.00"),          # ~$99 per tonne regional
            "purpose": "Incentivize waste reduction (landfill disposal levy)",
        },
        "land_tax": {
            "general_threshold": Decimal("1075000"), # $1,075,000 fixed from 2025
            "premium_threshold": Decimal("6571000"), # $6,571,000 premium threshold
            "surcharge_absentee": Decimal("0.02"),   # 2% foreign owner surcharge
            "primary_residence_exemption": True,     # Principal home exempt in NSW
        },
        "business_insurance_duty": {
            "rate": Decimal("0.09"),               # 9% duty on general insurance
            "small_business_exemption": True,      # Exemption for <= $2M turnover
            "effective_date": "2018-01-01",
        },
        # (No metro planning levy or apprenticeship levy in NSW)
    },

    "compliance_dates": {
        "payroll_monthly_return": 7,                   # 7th of each month (next bus. day if weekend)
        "payroll_annual_reconciliation": "2026-07-28", # Annual return due 28 July 2026
        "workcover_renewal_available": "2025-05-14",   # icare sends renewals from 14 May 2025
        "workcover_early_discount_1": "2025-07-31",    # 5% discount if paid by 31 July 2025
        "workcover_standard_due": "2025-07-31",        # Standard premium due date
        "lsl_quarterly_return_frequency": "quarterly", # Portable returns each quarter
        "lsl_levy_payment_days": 14,                   # ~14 days after quarter (cleaning levy due)
        "payroll_registration_required_when": "Exceeds monthly threshold in any month",
        "workcover_registration_required": "All employers with workers (>$7,500 wages)",
        "portable_lsl_registration_days": 90,          # Register workers within 3 months
    },

    "state_metadata": {
        "state": "New South Wales",
        "state_code": "NSW",
        "effective_date": "2025-07-01",
        "financial_year": "2025-26",
        "last_updated": "2025-10-27",
        "sources": [
            "Revenue NSW – Payroll Tax, Land Tax, ESL",
            "icare NSW – Workers Compensation Premiums",
            "Long Service Corporation – Portable LSL schemes",
            "NSW Industrial Relations – Long Service Leave Act 1955",
            "NSW Budget 2025–26 papers",
        ],
        "major_changes_2025_26": [
            "Bulk-Billing Support Initiative: payroll tax rebate for GP contractors (from Sept 2024)",
            "Workers comp average premium +8%, minimum premium up to $240",
            "New portable long service scheme for Community Services (7-yr vesting, 1.7% levy)",
            "Land tax threshold fixed at $1.075M (was indexed; more landowners liable)",
            "Insurance duty: small business (<= $2M) duty exemption continued past June 2025",
            "Emergency Services Levy on insurance retained (no property levy yet), insurer ESL rates rose",
        ],
    },
}

# Optional version block (for parity with other states/modules)
NSW_CONFIG_VERSION: Dict[str, str] = {
    "version": "2025-26.1",
    "release_date": "2025-10-27",
    "compatibility": "Requires payroll_config.py v2025-26.1 or higher",
}

# ---------------------------------------------------------------------------------#
#                         MongoEngine/Storage Helpers                               #
# ---------------------------------------------------------------------------------#

def _decimal_transform(value: Any, *, as_strings: bool, as_decimal128: bool) -> Any:
    """
    Convert Decimal values to safe JSON/BSON representations.

    - as_strings=True  -> Decimal -> string (lossless human-friendly)
    - as_decimal128=True -> Decimal -> bson.decimal128.Decimal128 (if available)

    Notes
    -----
    When both flags are False, values are returned unchanged (Decimal instances
    remain as Decimal). Use this when your MongoEngine fields are DecimalField
    configured for Decimal128 at the ODM level.
    """
    if isinstance(value, Decimal):
        if as_decimal128 and Decimal128 is not None:
            return Decimal128(value)
        if as_strings:
            return format(value, "f")
        return value

    if isinstance(value, list):
        return [_decimal_transform(v, as_strings=as_strings, as_decimal128=as_decimal128) for v in value]
    if isinstance(value, tuple):
        return tuple(_decimal_transform(v, as_strings=as_strings, as_decimal128=as_decimal128) for v in value)
    if isinstance(value, dict):
        return {k: _decimal_transform(v, as_strings=as_strings, as_decimal128=as_decimal128) for k, v in value.items()}
    return value


def as_state_config(*, serializable: bool = False, bson_decimal128: bool = False) -> Dict[str, Any]:
    """
    Return the NSW state configuration.

    Parameters
    ----------
    serializable : bool
        If True, Decimal values are converted to strings (safe for JSON).
    bson_decimal128 : bool
        If True, Decimal -> bson.decimal128.Decimal128 (if available). Ignored if serializable=True.

    Recommended
    -----------
    - Use bson_decimal128=True when persisting via MongoEngine Decimal128.
    - Keep default (False/False) when simply reading values inside Python code.
    """
    if serializable:
        return _decimal_transform(STATE_CONFIG, as_strings=True, as_decimal128=False)  # type: ignore[return-value]
    if bson_decimal128:
        return _decimal_transform(STATE_CONFIG, as_strings=False, as_decimal128=True)  # type: ignore[return-value]
    return STATE_CONFIG


def as_metadata() -> Dict[str, Any]:
    """Return simple metadata dict for display/health endpoints."""
    return {
        "state": STATE_CONFIG.get("state_metadata", {}).get("state", "New South Wales"),
        "state_code": STATE_CONFIG.get("state_metadata", {}).get("state_code", "NSW"),
        "financial_year": STATE_CONFIG.get("state_metadata", {}).get("financial_year", "2025-26"),
        "version": NSW_CONFIG_VERSION.get("version"),
    }

# ---------------------------------------------------------------------------------#
#                              Registry Exports                                     #
# ---------------------------------------------------------------------------------#

# Namespace & mounting for the project's config registry (parity with VIC module)
CONFIG_NAMESPACE = "payroll.nsw"
CONFIG_PRIORITY = 120

CONFIGS: Dict[str, Dict[str, Any]] = {
    "state": STATE_CONFIG,
    "version": NSW_CONFIG_VERSION,
}

def validate_config(merged: Dict[str, Any]) -> None:
    """
    Lightweight non-fatal validator. Keep permissive; expand later if needed.
    """
    key = f"{CONFIG_NAMESPACE}.state"
    state = merged.get(key, {})
    pt = state.get("payroll_tax", {})
    thr = pt.get("threshold")
    if isinstance(thr, (int, float, Decimal)) and thr <= 0:
        raise ValueError(f"{key}.payroll_tax.threshold must be > 0")


def register_config(app, registry) -> None:  # pragma: no cover - executed at boot
    """
    Optional hook recognized by the project's config registry.
    """
    registry.register_dicts(CONFIGS, priority=CONFIG_PRIORITY, namespace=CONFIG_NAMESPACE)
    registry.register_dict(f"{CONFIG_NAMESPACE}.health", as_metadata(), priority=CONFIG_PRIORITY)

# Back-compat surface (if other parts of the app expect a legacy registry API)
REGISTRY_NAMESPACE = "config.payroll.nsw"
__registry_exports__ = {
    # Data
    "STATE_CONFIG": STATE_CONFIG,
    "NSW_CONFIG_VERSION": NSW_CONFIG_VERSION,
    # Helpers
    "as_state_config": as_state_config,
    "as_metadata": as_metadata,
    # Namespace for discovery
    "__namespace__": REGISTRY_NAMESPACE,
}
def get_registry_exports() -> Mapping[str, Any]:
    """Explicit export surface for the legacy config registry (import-time safe)."""
    return dict(__registry_exports__)

__all__ = [
    # Data
    "STATE_CONFIG",
    "NSW_CONFIG_VERSION",
    # Helpers
    "as_state_config",
    "as_metadata",
    # Registry (new system)
    "CONFIG_NAMESPACE",
    "CONFIG_PRIORITY",
    "CONFIGS",
    "validate_config",
    "register_config",
    # Registry (legacy/back-compat)
    "get_registry_exports",
    "REGISTRY_NAMESPACE",
]
