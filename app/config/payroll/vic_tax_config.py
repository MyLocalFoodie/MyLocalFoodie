# ---------------------------------------------------------------------------------#
#                app/config/payroll/vic_tax_config.py (MongoEngine-ready)          #
#                                                                                  #
#   Victoria-specific payroll configurations for the 2025–26 financial year.       #
#   Import-time safe. Designed for MongoEngine usage and registry auto-discovery.  #
#                                                                                  #
#   Migration Notes                                                                #
#   - Kept all prior keys/shapes verbatim (STATE_CONFIG, etc.).                    #
#   - Added CONFIG_NAMESPACE/CONFIGS for your config registry to mount under       #
#     app.config["FEATURE_CONFIGS"].                                               #
#   - Added BSON-safe decimal handling (optional Decimal128) for MongoEngine.      #
#     Default remains permissive (string-serialized Decimals).                     #
#   - Light validator provided; non-fatal and safe for production startup.         #
#                                                                                  #
#   Assumptions                                                                    #
#   - Registry auto-discovers *_config.py and understands CONFIGS.                 #
#   - No I/O at import; all helpers are pure/readonly.                             #
# ---------------------------------------------------------------------------------#

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, Mapping
import os

try:
    # Available in PyMongo; used only when explicitly requested.
    from bson.decimal128 import Decimal128
except Exception:  # pragma: no cover - environment without bson
    Decimal128 = None  # type: ignore


# ---------------------------------------------------------------------------------#
#                               STATE CONFIG (VIC)                                  #
#   All values below mirror your current configuration; structure is unchanged.     #
# ---------------------------------------------------------------------------------#

STATE_CONFIG: Dict[str, Any] = {
    "payroll_tax": {
        # Thresholds (annual & monthly)
        "threshold": Decimal("1000000"),
        "monthly_threshold": Decimal("83333"),

        # Base rates (metropolitan & regional)
        "rate": Decimal("0.0485"),                 # 4.85% metro
        "regional_rate": Decimal("0.012125"),      # 1.2125% regional
        "regional_discount": Decimal("0.036375"),  # 4.85% - 1.2125%

        # Regional employer tests
        "regional_test_threshold": Decimal("0.85"),
        "regional_duty_threshold": Decimal("0.50"),

        # Threshold phase-out (for larger employers)
        "phase_out_lower": Decimal("3000000"),
        "phase_out_upper": Decimal("5000000"),
        "phase_out_rate": Decimal("0.50"),

        # Payroll tax surcharges (larger employers)
        "mental_health_levy": {
            "rate_tier1": Decimal("0.005"),
            "threshold_tier1": Decimal("10000000"),
            "monthly_threshold_tier1": Decimal("833333"),
            "rate_tier2": Decimal("0.005"),
            "threshold_tier2": Decimal("100000000"),
            "monthly_threshold_tier2": Decimal("8333333"),
            "total_tier1": Decimal("0.005"),
            "total_tier2": Decimal("0.01"),
            "commencement": "2022-01-01",
            "purpose": "Mental health services funding",
        },
        "covid19_debt_surcharge": {
            "rate_tier1": Decimal("0.005"),
            "threshold_tier1": Decimal("10000000"),
            "monthly_threshold_tier1": Decimal("833333"),
            "rate_tier2": Decimal("0.005"),
            "threshold_tier2": Decimal("100000000"),
            "monthly_threshold_tier2": Decimal("8333333"),
            "total_tier1": Decimal("0.005"),
            "total_tier2": Decimal("0.01"),
            "commencement": "2023-07-01",
            "end_date": "2033-06-30",
            "purpose": "COVID-19 pandemic debt repayment",
        },

        # Combined effective rates (base + surcharges)
        "effective_rates": {
            "under_1m": Decimal("0"),
            "1m_to_10m": Decimal("0.0485"),
            "10m_to_100m": Decimal("0.0585"),
            "over_100m": Decimal("0.0685"),
        },

        # Exemptions and concessions
        "gp_exemption": {
            "enabled": True,
            "effective_date": "2025-07-01",
            "description": "GP consultation services fully bulk-billed",
            "qualifying_criteria": "Medicare or government-funded consultations",
        },

        # Grouping
        "grouping_rules": "Economic entity grouping applies",
        "related_entity_test": True,
    },

    "workers_comp": {
        "average_rate": Decimal("0.018"),
        "base_rate": Decimal("0.018"),
        "minimum_premium": Decimal("380"),
        "small_employer_threshold": Decimal("200000"),
        "experience_rating_applies": True,
        "experience_rating_threshold": Decimal("200000"),
        "claims_period_start": "2022-01-01",
        "claims_period_end": "2024-12-31",
        "remuneration_period_start": "2021-07-01",
        "remuneration_period_end": "2024-06-30",
        "max_annual_increase": Decimal("0.30"),
        "max_claim_value": Decimal("501200"),
        "max_legal_costs": Decimal("93800"),
        "max_recovery_value": Decimal("501200"),
        "remuneration_index": Decimal("0.0475"),
        "early_payment_discount_1": {"rate": Decimal("0.05"), "due_date": "2025-08-18"},
        "early_payment_discount_2": {"rate": Decimal("0.03"), "due_date": "2025-10-01"},
        "standard_due_date": "2025-11-01",
        "annual_due": "2025-11-01",
        "monthly_due_day": 1,
        "quarterly_due_dates": ["2025-10-01", "2025-12-01", "2026-03-01", "2026-06-01"],
        "large_employer_cert_date": "2025-10-24",
        "small_employer_cert_date": "2026-03-20",
        "industry_classifications": 500,
        "gazette_reference": "Victoria Government Gazette Special No. S 275",
        "gazette_date": "2025-06-03",
    },

    "long_service_leave": {
        "accrual_rate": Decimal("0.0166667"),      # 1/60
        "accrual_weeks_per_year": Decimal("0.8667"),
        "accrual_basis": "ordinary_earnings",
        "accrual_from_day_one": True,
        "minimum_service_entitlement": 7,
        "minimum_service_take_leave": 10,
        "vesting_period": 10,
        "payment_basis": "ordinary_weekly_pay",
        "payment_calculation_periods": [52, 260, "entire_period"],
        "payment_uses_highest": True,
        "half_pay_double_duration": True,
        "double_pay_half_duration": False,
        "portable_schemes": {
            "construction": {
                "authority": "LeavePlus (formerly CoINVEST)",
                "levy_rate": Decimal("0.03"),
                "accrual_equivalent": Decimal("0.025"),
                "registration_deadline_days": 90,
            },
            "community_services": {
                "authority": "Portable Long Service Authority",
                "levy_rate": Decimal("0.0165"),
                "accrual_equivalent": Decimal("0.0166667"),
                "registration_deadline_days": 90,
            },
            "contract_cleaning": {
                "authority": "Portable Long Service Authority",
                "levy_rate": Decimal("0.018"),
                "accrual_equivalent": Decimal("0.0166667"),
                "registration_deadline_days": 90,
            },
            "security": {
                "authority": "Portable Long Service Authority",
                "levy_rate": Decimal("0.018"),
                "accrual_equivalent": Decimal("0.0166667"),
                "registration_deadline_days": 90,
            },
        },
        "quarterly_returns": True,
        "levy_payment_days_after_invoice": 14,
    },

    "other_levies": {
        "emergency_services_levy": {
            "name": "Emergency Services and Volunteers Fund (ESVF)",
            "commencement": "2025-07-01",
            "replaces": "Fire Services Property Levy",
            "property_based": True,
            "covers": ["fire", "flood", "storm", "emergency services"],
            "volunteer_rebate_available": True,
        },
        "metropolitan_planning_levy": {
            "rate": Decimal("0.0013"),
            "threshold": Decimal("1311000"),
            "applies_to": "development_permits",
            "area": "Metropolitan Melbourne",
            "certificate_validity_days": 180,
        },
        "growth_areas_contribution": {
            "type_a_rate": Decimal("118830"),
            "type_b_c_rate": Decimal("141150"),
            "excluded_building_threshold": Decimal("1485650"),
            "deferred_rate": Decimal("0.050871"),
            "applies_to": "Designated growth areas",
        },
        "waste_levy": {
            "metropolitan_municipal": Decimal("169.79"),
            "metropolitan_industrial": Decimal("169.79"),
            "rural_municipal": Decimal("84.78"),
            "rural_industrial": Decimal("149.33"),
            "purpose": "Incentivize waste reduction and recycling",
        },
        "land_tax": {
            "general_threshold": Decimal("300000"),
            "trust_threshold": Decimal("25000"),
            "absentee_surcharge": Decimal("0.04"),
            "vacant_residential_tax": Decimal("0.01"),
        },
        "business_insurance_duty": {
            "rate": Decimal("0.08"),
            "previous_rate": Decimal("0.09"),
            "phase_out_complete": "2034-06-30",
            "annual_reduction": Decimal("0.01"),
        },
    },

    "compliance_dates": {
        "payroll_monthly_return": 7,
        "payroll_annual_reconciliation": "2025-07-21",
        "workcover_renewal_available": "2025-07-11",
        "workcover_early_discount_1": "2025-08-18",
        "workcover_early_discount_2": "2025-10-01",
        "workcover_standard_due": "2025-11-01",
        "lsl_quarterly_return_frequency": "quarterly",
        "lsl_levy_payment_days": 14,
        "payroll_registration_required_when": "Exceeds monthly threshold",
        "workcover_registration_required": "All employers with workers",
        "portable_lsl_registration_days": 90,
    },

    "state_metadata": {
        "state": "Victoria",
        "state_code": "VIC",
        "effective_date": "2025-07-01",
        "financial_year": "2025-26",
        "last_updated": "2025-10-08",
        "sources": [
            "Victorian Budget 2025-26",
            "State Revenue Office Victoria",
            "WorkSafe Victoria",
            "Portable Long Service Authority",
            "Long Service Leave Act 2018 (Vic)",
        ],
        "major_changes_2025_26": [
            "Payroll tax threshold increased to $1M",
            "Regional rate increased to 1.2125%",
            "GP bulk-billing exemption introduced",
            "WorkCover rates stable at 1.8% average",
            "Emergency Services levy replaced fire levy",
            "Waste levy significantly increased",
            "Metropolitan planning levy threshold indexed",
            "Threshold phase-out rate increased to 50%",
        ],
    },
}

REGIONAL_VICTORIA: Dict[str, Any] = {
    "definition": "All Victoria except Melbourne metropolitan area",
    "excluded_metro_postcodes": ["range_3000_3999", "range_8000_8999"],
    "regional_includes": [
        "Geelong", "Ballarat", "Bendigo", "Shepparton", "Wodonga",
        "Warrnambool", "Mildura", "Traralgon", "Wangaratta", "Sale",
        "All other Victorian areas outside Melbourne metro",
    ],
    "verification": "Refer to SRO Victoria postcode list",
}

VICTORIAN_RATES: Dict[str, Any] = {
    "tax_default_interest": Decimal("0.1178"),
    "market_rate_component": Decimal("0.0378"),
    "premium_component": Decimal("0.08"),
    "effective_date": "2025-07-01",
}

VIC_CONFIG_VERSION: Dict[str, str] = {
    "version": "2025-26.1",
    "release_date": "2025-10-08",
    "compatibility": "Requires payroll_config.py v2025-26.1 or higher",
}


# ---------------------------------------------------------------------------------#
#                         MongoEngine/Storage Helpers                               #
# ---------------------------------------------------------------------------------#

def _decimal_to_str_or_native(value: Any, *, as_strings: bool = True, as_decimal128: bool = False) -> Any:
    """
    Convert Decimal values for safe JSON/BSON storage.

    Defaults to string-serialization (lossless, human-friendly).
    Set as_decimal128=True to emit bson.decimal128.Decimal128 (if available).
    """
    if isinstance(value, Decimal):
        if as_decimal128 and Decimal128 is not None:
            return Decimal128(value)  # Mongo-native Decimal128
        return format(value, "f") if as_strings else value

    if isinstance(value, list):
        return [_decimal_to_str_or_native(v, as_strings=as_strings, as_decimal128=as_decimal128) for v in value]
    if isinstance(value, tuple):
        return tuple(_decimal_to_str_or_native(v, as_strings=as_strings, as_decimal128=as_decimal128) for v in value)
    if isinstance(value, dict):
        return {k: _decimal_to_str_or_native(v, as_strings=as_strings, as_decimal128=as_decimal128) for k, v in value.items()}
    return value


def as_state_config(serializable: bool = False, *, bson_decimal128: bool = False) -> Dict[str, Any]:
    """
    Return the VIC state configuration.

    Parameters
    ----------
    serializable : bool
        When True, Decimal values are converted to strings.
    bson_decimal128 : bool
        When True, convert Decimal to bson.decimal128.Decimal128 (if available).
        Ignored if serializable=True.

    Notes
    -----
    - Prefer bson_decimal128=True when persisting via PyMongo/MongoEngine Decimal128.
    - Defaults are permissive and avoid implicit type changes.
    """
    if serializable:
        return _decimal_to_str_or_native(STATE_CONFIG, as_strings=True, as_decimal128=False)  # type: ignore[return-value]
    if bson_decimal128:
        return _decimal_to_str_or_native(STATE_CONFIG, as_strings=False, as_decimal128=True)  # type: ignore[return-value]
    return STATE_CONFIG


def as_metadata() -> Dict[str, Any]:
    """Return simple metadata dict for display/health endpoints."""
    return {
        "state": STATE_CONFIG.get("state_metadata", {}).get("state", "Victoria"),
        "state_code": STATE_CONFIG.get("state_metadata", {}).get("state_code", "VIC"),
        "financial_year": STATE_CONFIG.get("state_metadata", {}).get("financial_year", "2025-26"),
        "version": VIC_CONFIG_VERSION.get("version"),
    }


# ---------------------------------------------------------------------------------#
#                              Registry Exports                                     #
# ---------------------------------------------------------------------------------#

# Namespace for discovery & mounting via the project's config registry
CONFIG_NAMESPACE = "payroll.vic"          # results like "payroll.vic.state", etc.
CONFIG_PRIORITY = 120                     # slightly above default (100), if merging

# What to mount into app.config["FEATURE_CONFIGS"]
CONFIGS: Dict[str, Dict[str, Any]] = {
    "state": STATE_CONFIG,
    "regional": REGIONAL_VICTORIA,
    "rates": VICTORIAN_RATES,
    "version": VIC_CONFIG_VERSION,
}

# Optional: lightweight validators (non-fatal; registry catches exceptions)
def _validate_positive_decimals(config: Dict[str, Any]) -> None:
    """Guardrail: ensure obviously positive numbers; intentionally minimal."""
    key = "payroll.vic.state"
    state = config.get(key, {})
    pt = state.get("payroll_tax", {})
    threshold = pt.get("threshold")
    if isinstance(threshold, (int, float, Decimal)) and threshold <= 0:
        raise ValueError(f"{key}.payroll_tax.threshold must be > 0")


def validate_config(merged: Dict[str, Any]) -> None:
    # Keep validators light to avoid blocking boot; expand later if needed.
    _validate_positive_decimals(merged)


# Back-compat registry surface (if other parts of the app import these)
REGISTRY_NAMESPACE = "config.payroll.vic"

__registry_exports__ = {
    # Data
    "STATE_CONFIG": STATE_CONFIG,
    "REGIONAL_VICTORIA": REGIONAL_VICTORIA,
    "VICTORIAN_RATES": VICTORIAN_RATES,
    "VIC_CONFIG_VERSION": VIC_CONFIG_VERSION,
    # Helpers
    "as_state_config": as_state_config,
    "as_metadata": as_metadata,
    # Namespace for discovery
    "__namespace__": REGISTRY_NAMESPACE,
}

def get_registry_exports() -> Mapping[str, Any]:
    """
    Explicit export surface for the legacy config registry.
    Import-time-safe: no IO.
    """
    return dict(__registry_exports__)


# Optional hook for custom registrations (registry will still read CONFIGS)
def register_config(app, registry) -> None:  # pragma: no cover - exercised at startup
    """
    Custom hook recognized by the project's config registry (optional).
    Keeps behavior explicit if you prefer hook-based registration.
    """
    registry.register_dicts(CONFIGS, priority=CONFIG_PRIORITY, namespace=CONFIG_NAMESPACE)
    registry.register_dict(f"{CONFIG_NAMESPACE}.health", as_metadata(), priority=CONFIG_PRIORITY)


__all__ = [
    # Data
    "STATE_CONFIG",
    "REGIONAL_VICTORIA",
    "VICTORIAN_RATES",
    "VIC_CONFIG_VERSION",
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
