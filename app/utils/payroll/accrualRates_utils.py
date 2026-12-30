"""
Utility functions for leave accrual calculations and service period handling.
This module is auto-discovered by the Utils Registry (utils_registry.py) because
its filename ends with `_utils.py`. It exposes a concise namespace ("payroll")
for registry keys and explicit exports for stability.

Original functionality preserved:
- LEAVE_ACCRUAL_RATES and LONG_SERVICE_ACCRUAL_RATE constants
- calculate_service_period
- calculate_leave_accrual
- get_user_leave_summary
- get_leave_summary (legacy)
- map_user_leave_data (legacy)

Enhancements:
- Safer Decimal handling and consistent quantization (2 dp)
- Robust date parsing for ISO8601 and MongoDB extended JSON
- Optional state handling normalization
- Auto-registry integration via UTIL_NAMESPACE and UTIL_EXPORTS
"""

from __future__ import annotations

from app.clock import utc_naive
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import datetime, timedelta
from typing import Dict, Union, Any, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

# ---------------------------
# Auto-registry configuration
# ---------------------------
# Short, stable registry keys like: payroll.calculate_leave_accrual
UTIL_NAMESPACE = "payroll"

__all__ = [
    "LEAVE_ACCRUAL_RATES",
    "LONG_SERVICE_ACCRUAL_RATE",
    "calculate_service_period",
    "calculate_leave_accrual",
    "get_user_leave_summary",
    "get_leave_summary",
    "map_user_leave_data",
]

# ---------------------------
# Constants (original values)
# ---------------------------

# Standard leave accrual rates (hours per year for full-time employees)
LEAVE_ACCRUAL_RATES: Dict[str, Decimal] = {
    'holiday': Decimal('152'),       # 4 weeks (38 hours x 4)
    'sick': Decimal('76'),           # 2 weeks
    'carers': Decimal('38'),         # 1 week
    'bereavement': Decimal('15.2')   # 2 days
}

# Long service leave accrual rate (varies by state, using VIC as default)
LONG_SERVICE_ACCRUAL_RATE: Dict[str, Decimal] = {
    'vic': Decimal('60'),            # 1.67 weeks per year after 7 years
    'nsw': Decimal('43.3'),          # 1.14 weeks per year after 10 years
    'qld': Decimal('65'),            # 1.71 weeks per year after 10 years
    'sa': Decimal('43.3'),           # 1.14 weeks per year after 10 years
    'wa': Decimal('43.3'),           # 1.14 weeks per year after 10 years
    'tas': Decimal('50'),            # 1.32 weeks per year after 10 years
    'act': Decimal('60'),            # 1.67 weeks per year after 7 years
    'nt': Decimal('43.3')            # 1.14 weeks per year after 10 years
}

# --------------------------------
# Internal helpers (robust parsing)
# --------------------------------

_TWO_DP = Decimal("0.01")


def _to_decimal(value: Union[Decimal, float, int, str]) -> Decimal:
    """Convert numeric input to Decimal safely."""
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal("0")


def _q2(value: Decimal) -> Decimal:
    """Quantize to 2 decimal places using bankers/financial rounding."""
    return value.quantize(_TWO_DP, rounding=ROUND_HALF_UP)


def _parse_mongo_extended_date(maybe: Any) -> Optional[datetime]:
    """Parse MongoDB extended JSON date dicts like {'$date': '2024-01-02T03:04:05Z'} or millis."""
    if not isinstance(maybe, dict) or "$date" not in maybe:
        return None
    date_val = maybe["$date"]
    # String ISO or epoch millis
    if isinstance(date_val, str):
        s = date_val.rstrip("Z")
        try:
            return datetime.fromisoformat(s)
        except ValueError:
            return None
    if isinstance(date_val, (int, float)):
        try:
            return datetime.fromtimestamp(float(date_val) / 1000.0)
        except Exception:
            return None
    return None


def _parse_iso8601(value: str) -> Optional[datetime]:
    """Parse ISO 8601 string dates robustly."""
    try:
        return datetime.fromisoformat(value.rstrip("Z"))
    except Exception:
        return None


def _eligible_years_for_state(state: str) -> Decimal:
    """Return service years required for long service eligibility by state."""
    s = (state or "").lower()
    return Decimal('7') if s in {"vic", "act"} else Decimal('10')


# ---------------------------
# Public API (original funcs)
# ---------------------------

def calculate_service_period(hired_date: datetime) -> Decimal:
    """
    Calculate service period in years based on hired date.

    Args:
        hired_date: Date employee was hired

    Returns:
        Decimal: Years of service (2 dp)
    """
    # Calculate days since hired
    days_employed = (utc_naive() - hired_date).days
    # Convert to years (using 365.25 to account for leap years)
    years_employed = _to_decimal(days_employed) / Decimal('365.25')
    return _q2(years_employed)


def calculate_leave_accrual(
    fte: Union[Decimal, float, str, int],
    service_years: Union[Decimal, float, str, int],
    leave_type: str,
    state: str = 'vic'
) -> Decimal:
    """
    Calculate leave accrual based on FTE, service years, and leave type.

    Args:
        fte: Full-time equivalent (0.0 to 1.0)
        service_years: Years of service
        leave_type: Type of leave ('annual_leave', 'sick_leave', 'personal_leave', 'bereavement_leave', 'long_service')
        state: State/territory for long service leave calculations

    Returns:
        Decimal: Hours of leave accrued per year (2 dp)
    """
    # Convert to Decimal for precision
    fte_dec = _to_decimal(fte)
    service_years_dec = _to_decimal(service_years)

    # Cap FTE at [0, 1.0]
    if fte_dec < Decimal("0"):
        fte_dec = Decimal("0")
    if fte_dec > Decimal('1.0'):
        fte_dec = Decimal('1.0')

    # Map standard leave types to accrual rates
    leave_map = {
        'annual_leave': 'holiday',
        'sick_leave': 'sick',
        'personal_leave': 'carers',
        'bereavement_leave': 'bereavement'
    }

    # Get leave type key
    leave_key = leave_map.get(leave_type, leave_type)

    # Calculate accrual for standard leave types
    if leave_key in LEAVE_ACCRUAL_RATES:
        accrual = LEAVE_ACCRUAL_RATES[leave_key] * fte_dec
        return _q2(accrual)

    # Calculate accrual for long service leave (only if eligible)
    if leave_type == 'long_service':
        state_key = (state or "vic").lower()
        eligible_years = _eligible_years_for_state(state_key)
        if service_years_dec >= eligible_years:
            accrual_rate = LONG_SERVICE_ACCRUAL_RATE.get(state_key, LONG_SERVICE_ACCRUAL_RATE['vic'])
            accrual = accrual_rate * fte_dec
            return _q2(accrual)
        else:
            return Decimal('0')

    # Default case
    return Decimal('0')


def get_user_leave_summary(user: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """
    Get a user's leave summary from their record.

    Args:
        user: User document from database

    Returns:
        Dict: Dictionary with leave balances and other details
    """
    # Get leave entitlements
    entitlements = user.get('leave_entitlements', {}) or {}

    # Standard leave types
    leave_types = ['holiday', 'sick', 'carers', 'bereavement']

    # Build summary
    summary: Dict[str, Dict[str, Any]] = {}

    for leave_type in leave_types:
        accrued = _to_decimal(entitlements.get(f'{leave_type}_accrued', 0))
        taken = _to_decimal(entitlements.get(f'{leave_type}_taken', 0))
        balance = accrued - taken

        # Map internal leave type names to user-friendly names
        display_names = {
            'holiday': 'Annual Leave',
            'sick': 'Sick Leave',
            'carers': "Personal/Carer's Leave",
            'bereavement': 'Bereavement Leave'
        }

        summary[leave_type] = {
            'name': display_names.get(leave_type, leave_type.title()),
            'accrued': float(_q2(accrued)),
            'taken': float(_q2(taken)),
            'balance': float(_q2(balance)),
        }

    # Check for long service leave eligibility
    employment_details = user.get('employment_details', {}) or {}
    hired_date_raw = employment_details.get('hired_date') or employment_details.get('start_date')

    if hired_date_raw:
        # Parse multiple possible date formats
        hired_date: Optional[datetime] = None
        if isinstance(hired_date_raw, datetime):
            hired_date = hired_date_raw
        elif isinstance(hired_date_raw, dict):
            hired_date = _parse_mongo_extended_date(hired_date_raw)
        elif isinstance(hired_date_raw, str):
            hired_date = _parse_iso8601(hired_date_raw)

        if hired_date:
            service_years = calculate_service_period(hired_date)
            # Determine long service leave eligibility (using VIC default)
            eligible_years = Decimal('7')
            if service_years >= eligible_years:
                accrued_ls = (service_years - eligible_years) * LONG_SERVICE_ACCRUAL_RATE['vic']
                taken_ls = _to_decimal(entitlements.get('long_service_taken', 0))
                balance_ls = accrued_ls - taken_ls
                summary['long_service'] = {
                    'name': 'Long Service Leave',
                    'accrued': float(_q2(accrued_ls)),
                    'taken': float(_q2(taken_ls)),
                    'balance': float(_q2(balance_ls)),
                    'eligible': True
                }
            else:
                years_to_eligible = _q2(eligible_years - service_years)
                eligible_date = (hired_date + timedelta(days=int(eligible_years * Decimal("365.25")))).strftime('%Y-%m-%d')
                summary['long_service'] = {
                    'name': 'Long Service Leave',
                    'accrued': 0,
                    'taken': 0,
                    'balance': 0,
                    'eligible': False,
                    'years_to_eligible': float(years_to_eligible),
                    'eligible_date': eligible_date
                }

    return summary


# Legacy function for backward compatibility
def get_leave_summary(leave_data: List[Dict[str, Any]]) -> Dict[str, float]:
    """
    Calculate summary of leave balances from leave records.

    Args:
        leave_data: List of leave records with 'accrued' and 'taken' fields

    Returns:
        Dict: Dictionary with totals for accrued, taken, and balance
    """
    summary = {
        'total_accrued': 0.0,
        'total_taken': 0.0,
        'current_balance': 0.0
    }

    for record in leave_data:
        accrued = _to_decimal(record.get('accrued', 0))
        taken = _to_decimal(record.get('taken', 0))

        summary['total_accrued'] += float(accrued)
        summary['total_taken'] += float(taken)

    summary['current_balance'] = summary['total_accrued'] - summary['total_taken']

    return summary


# Legacy function for backward compatibility
def map_user_leave_data(user_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Map user data to leave data structure for legacy code.

    Args:
        user_data: User record from database

    Returns:
        Dict: Mapped leave data
    """
    employment = user_data.get('employment_details', {}) or {}
    return {
        'user_id': user_data.get('_id'),
        'start_date': employment.get('hired_date', employment.get('start_date')),
        'leave_records': user_data.get('leave_records', []),
        'leave_entitlement': employment.get('leave_entitlement', 20),
    }


# ---------------------------------
# Explicit exports for auto-registry
# ---------------------------------
# These stabilize what the registry exposes even if internal names change.
UTIL_EXPORTS = {
    "calculate_service_period": calculate_service_period,
    "calculate_leave_accrual": calculate_leave_accrual,
    "get_user_leave_summary": get_user_leave_summary,
    "get_leave_summary": get_leave_summary,
    "map_user_leave_data": map_user_leave_data,
}
