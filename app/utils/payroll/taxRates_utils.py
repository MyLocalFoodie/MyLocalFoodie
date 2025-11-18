"""
Utility functions for tax rate calculations and payroll processing.
This module is auto-discovered by the Utils Registry (utils_registry.py) because
its filename ends with `_utils.py`. It exposes a concise registry namespace
("payroll") and explicit exports for stability.

Original functionality preserved:
- TAX_BRACKETS_2024_25, MEDICARE_LEVY_RATE, MEDICARE_THRESHOLDS_2024_25
- LITO_2024_25, SUPER_RATE, STANDARD_WEEKLY_HOURS
- get_current_financial_year, get_tax_brackets, get_medicare_thresholds, get_lito_params
- calculate_hourly_rate, calculate_annual_salary, calculate_superannuation
- calculate_lito, calculate_medicare_levy, calculate_annual_tax
- calculate_period_amounts, get_user_ytd_amounts
- calculate_tax (back-compat), calculate_period_amount (back-compat)

Enhancements:
- Safer Decimal handling & consistent 2-dp financial rounding (ROUND_HALF_UP)
- Input normalization and clamping for robustness
- Auto-registry integration via UTIL_NAMESPACE and UTIL_EXPORTS
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Dict, Union, Any, Optional
from datetime import datetime, date
import logging

logger = logging.getLogger(__name__)

# ---------------------------
# Auto-registry configuration
# ---------------------------
UTIL_NAMESPACE = "payroll"

__all__ = [
    "TAX_BRACKETS_2024_25",
    "MEDICARE_LEVY_RATE",
    "MEDICARE_THRESHOLDS_2024_25",
    "LITO_2024_25",
    "SUPER_RATE",
    "STANDARD_WEEKLY_HOURS",
    "get_current_financial_year",
    "get_tax_brackets",
    "get_medicare_thresholds",
    "get_lito_params",
    "calculate_hourly_rate",
    "calculate_annual_salary",
    "calculate_superannuation",
    "calculate_lito",
    "calculate_medicare_levy",
    "calculate_annual_tax",
    "calculate_period_amounts",
    "get_user_ytd_amounts",
    "calculate_tax",
    "calculate_period_amount",
]

# ---------------------------
# Constants (original values)
# ---------------------------

# Tax rate brackets for 2024-25 (July 2024 - June 2025)
TAX_BRACKETS_2024_25 = [
    (0, 18200, 0, 0),                           # 0%
    (18201, 45000, 0.19, 0),                    # 19%
    (45001, 120000, 0.325, 5092),               # 32.5%
    (120001, 180000, 0.37, 29467),              # 37%
    (180001, float('inf'), 0.45, 51667)         # 45%
]

# Medicare levy rate
MEDICARE_LEVY_RATE = Decimal('0.02')  # 2%

# Medicare levy thresholds for 2024-25
MEDICARE_THRESHOLDS_2024_25 = {
    'individual': {
        'min': Decimal('24276'),  # No Medicare levy
        'max': Decimal('30399')   # Reduced Medicare levy up to this amount
    },
    'family': {
        'min': Decimal('40939'),  # Base threshold
        'max': Decimal('51166'),  # Upper threshold
        'per_child': Decimal('3760')  # Additional threshold per dependent child
    },
    'senior': {
        'min': Decimal('38271'),
        'max': Decimal('47847')
    }
}

# Low Income Tax Offset (LITO) for 2024-25
LITO_2024_25 = {
    'max_offset': Decimal('700'),
    'base_threshold': Decimal('37500'),
    'taper_rate_1': Decimal('0.05'),   # 5% reduction for income between $37,500 and $45,000
    'threshold_2': Decimal('45000'),
    'taper_rate_2': Decimal('0.015')   # 1.5% reduction for income between $45,000 and $66,667
}

# Super guarantee rate (as of 2024)
SUPER_RATE = Decimal('0.11')  # 11%

# Standard full-time hours per week
STANDARD_WEEKLY_HOURS = Decimal('38')

# ---------------------------
# Internal helpers
# ---------------------------

_TWO_DP = Decimal("0.01")


def _to_decimal(value: Union[Decimal, float, int, str, None]) -> Decimal:
    """Convert numeric input to Decimal safely."""
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal("0")


def _q2(value: Decimal) -> Decimal:
    """Quantize to 2 decimal places using financial rounding."""
    return value.quantize(_TWO_DP, rounding=ROUND_HALF_UP)


def _clamp_non_negative(d: Decimal) -> Decimal:
    return d if d >= Decimal("0") else Decimal("0")


# ---------------------------
# Public API (original funcs)
# ---------------------------

def get_current_financial_year() -> str:
    """
    Get the current financial year in YYYY-YY format.

    In Australia, financial year runs from July 1 to June 30.

    Returns:
        str: Current financial year (e.g., "2024-25")
    """
    today = date.today()
    if today.month >= 7:  # July to December
        return f"{today.year}-{str(today.year + 1)[-2:]}"
    else:  # January to June
        return f"{today.year - 1}-{str(today.year)[-2:]}"


def get_tax_brackets(financial_year: str = None) -> list:
    """
    Get tax brackets for the specified financial year.

    Args:
        financial_year: Financial year in YYYY-YY format (default: current)

    Returns:
        list: List of tax brackets
    """
    # Default to current financial year
    if financial_year is None:
        financial_year = get_current_financial_year()

    # Select tax brackets based on financial year
    if financial_year == "2024-25":
        return TAX_BRACKETS_2024_25
    # Future financial years can be added here
    # elif financial_year == "2025-26":
    #     return TAX_BRACKETS_2025_26

    # Default to latest known brackets
    return TAX_BRACKETS_2024_25


def get_medicare_thresholds(financial_year: str = None) -> Dict:
    """
    Get Medicare levy thresholds for the specified financial year.

    Args:
        financial_year: Financial year in YYYY-YY format (default: current)

    Returns:
        Dict: Medicare levy thresholds
    """
    # Default to current financial year
    if financial_year is None:
        financial_year = get_current_financial_year()

    # Select thresholds based on financial year
    if financial_year == "2024-25":
        return MEDICARE_THRESHOLDS_2024_25
    # Future financial years can be added here
    # elif financial_year == "2025-26":
    #     return MEDICARE_THRESHOLDS_2025_26

    # Default to latest known thresholds
    return MEDICARE_THRESHOLDS_2024_25


def get_lito_params(financial_year: str = None) -> Dict:
    """
    Get Low Income Tax Offset parameters for the specified financial year.

    Args:
        financial_year: Financial year in YYYY-YY format (default: current)

    Returns:
        Dict: LITO parameters
    """
    # Default to current financial year
    if financial_year is None:
        financial_year = get_current_financial_year()

    # Select parameters based on financial year
    if financial_year == "2024-25":
        return LITO_2024_25
    # Future financial years can be added here
    # elif financial_year == "2025-26":
    #     return LITO_2025_26

    # Default to latest known parameters
    return LITO_2024_25


def calculate_hourly_rate(
    annual_salary: Union[Decimal, float, str, int],
    hours_per_week: Union[Decimal, float, int, None] = None
) -> Decimal:
    """
    Calculate hourly rate from annual salary.

    Args:
        annual_salary: Annual salary amount
        hours_per_week: Weekly hours (default: 38)

    Returns:
        Decimal: Hourly rate
    """
    annual = _clamp_non_negative(_to_decimal(annual_salary))
    hours = _to_decimal(hours_per_week) if hours_per_week is not None else STANDARD_WEEKLY_HOURS
    if hours <= 0:
        hours = STANDARD_WEEKLY_HOURS
    hourly_rate = annual / (Decimal('52') * hours)
    return _q2(hourly_rate)


def calculate_annual_salary(
    hourly_rate: Union[Decimal, float, str, int],
    hours_per_week: Union[Decimal, float, int, None] = None
) -> Decimal:
    """
    Calculate annual salary from hourly rate.

    Args:
        hourly_rate: Hourly pay rate
        hours_per_week: Weekly hours (default: 38)

    Returns:
        Decimal: Annual salary
    """
    hourly = _clamp_non_negative(_to_decimal(hourly_rate))
    hours = _to_decimal(hours_per_week) if hours_per_week is not None else STANDARD_WEEKLY_HOURS
    if hours <= 0:
        hours = STANDARD_WEEKLY_HOURS
    annual_salary = hourly * hours * Decimal('52')
    return _q2(annual_salary)


def calculate_superannuation(gross_pay: Union[Decimal, float, str, int]) -> Decimal:
    """
    Calculate superannuation amount based on gross pay.

    Args:
        gross_pay: Gross pay amount

    Returns:
        Decimal: Superannuation amount
    """
    gross = _clamp_non_negative(_to_decimal(gross_pay))
    super_amount = gross * SUPER_RATE
    return _q2(super_amount)


def calculate_lito(annual_salary: Union[Decimal, float, str, int], financial_year: str = None) -> Decimal:
    """
    Calculate Low Income Tax Offset (LITO).

    Args:
        annual_salary: Annual salary amount
        financial_year: Financial year in YYYY-YY format (default: current)

    Returns:
        Decimal: LITO amount
    """
    annual = _clamp_non_negative(_to_decimal(annual_salary))
    lito_params = get_lito_params(financial_year)

    if annual <= lito_params['base_threshold']:
        return lito_params['max_offset']
    elif annual <= lito_params['threshold_2']:
        reduction = (annual - lito_params['base_threshold']) * lito_params['taper_rate_1']
        return _q2(max(Decimal('0'), lito_params['max_offset'] - reduction))
    else:
        reduction_1 = (lito_params['threshold_2'] - lito_params['base_threshold']) * lito_params['taper_rate_1']
        reduction_2 = (annual - lito_params['threshold_2']) * lito_params['taper_rate_2']
        return _q2(max(Decimal('0'), lito_params['max_offset'] - reduction_1 - reduction_2))


def calculate_medicare_levy(
    annual_salary: Union[Decimal, float, str, int],
    family_status: str = 'individual',
    num_dependents: int = 0,
    senior: bool = False,
    financial_year: str = None
) -> Decimal:
    """
    Calculate Medicare Levy based on income and family status.

    Args:
        annual_salary: Annual salary amount
        family_status: 'individual' or 'family'
        num_dependents: Number of dependent children (for family threshold)
        senior: Whether the taxpayer is a senior
        financial_year: Financial year in YYYY-YY format (default: current)

    Returns:
        Decimal: Medicare Levy amount
    """
    annual = _clamp_non_negative(_to_decimal(annual_salary))
    thresholds = get_medicare_thresholds(financial_year)

    # Determine applicable threshold
    if senior:
        min_threshold = thresholds['senior']['min']
        max_threshold = thresholds['senior']['max']
    elif (family_status or "").lower() == 'family':
        per_child = thresholds['family']['per_child']
        min_threshold = thresholds['family']['min'] + (per_child * _to_decimal(num_dependents))
        max_threshold = thresholds['family']['max'] + (per_child * _to_decimal(num_dependents))
    else:
        min_threshold = thresholds['individual']['min']
        max_threshold = thresholds['individual']['max']

    # Calculate Medicare Levy
    if annual <= min_threshold:
        return Decimal('0')
    elif annual <= max_threshold:
        # Reduced Medicare Levy: 10% of (income - min_threshold)
        return _q2((annual - min_threshold) * Decimal('0.10'))
    else:
        # Full Medicare Levy (2%)
        return _q2(annual * MEDICARE_LEVY_RATE)


def calculate_annual_tax(annual_salary: Union[Decimal, float, str, int], financial_year: str = None) -> Decimal:
    """
    Calculate annual tax based on Australian tax brackets.

    Args:
        annual_salary: Annual salary amount
        financial_year: Financial year in YYYY-YY format (default: current)

    Returns:
        Decimal: Annual tax amount
    """
    annual = _clamp_non_negative(_to_decimal(annual_salary))
    tax_brackets = get_tax_brackets(financial_year)

    # Find applicable tax bracket
    for min_income, max_income, rate, base_tax in tax_brackets:
        if annual >= _to_decimal(min_income) and annual <= _to_decimal(max_income):
            # base_tax + (income - min_income) * rate
            tax = _to_decimal(base_tax) + (annual - _to_decimal(min_income)) * _to_decimal(rate)
            # Apply Low Income Tax Offset (LITO)
            lito = calculate_lito(annual, financial_year)
            tax = max(Decimal('0'), tax - lito)
            return _q2(tax)

    # Default case (should not reach here with infinity in brackets)
    return Decimal('0')


def calculate_period_amounts(
    annual_salary: Union[Decimal, float, str, int],
    pay_frequency: str = 'fortnightly',
    include_medicare: bool = True,
    family_status: str = 'individual',
    num_dependents: int = 0,
    senior: bool = False,
    financial_year: str = None
) -> Dict[str, Decimal]:
    """
    Calculate payment amounts for different periods based on annual salary.

    Args:
        annual_salary: Annual salary amount
        pay_frequency: Pay frequency ('weekly', 'fortnightly', 'monthly')
        include_medicare: Whether to include Medicare levy in tax calculation
        family_status: 'individual' or 'family' for Medicare levy
        num_dependents: Number of dependent children for Medicare levy
        senior: Whether the taxpayer is a senior
        financial_year: Financial year in YYYY-YY format (default: current)

    Returns:
        Dict: Dictionary of payment amounts for the period
    """
    annual = _clamp_non_negative(_to_decimal(annual_salary))

    # Define period divisors
    divisors = {
        'weekly': Decimal('52'),
        'fortnightly': Decimal('26'),
        'monthly': Decimal('12')
    }

    # Get divisor for frequency
    divisor = divisors.get((pay_frequency or "").lower(), Decimal('26'))  # Default to fortnightly

    # Calculate gross for period
    gross = annual / divisor

    # Calculate annual tax
    annual_tax = calculate_annual_tax(annual, financial_year)

    # Calculate Medicare levy if included
    medicare_levy = Decimal('0')
    if include_medicare:
        medicare_levy = calculate_medicare_levy(
            annual,
            family_status,
            num_dependents,
            senior,
            financial_year
        )

    # Calculate total tax (income tax + Medicare levy)
    total_tax = annual_tax + medicare_levy

    # Calculate tax and net for period
    tax = total_tax / divisor
    net = gross - tax

    # Calculate super for period
    super_amount = gross * SUPER_RATE

    # Calculate hourly rate based on standard hours per period
    hours_per_period = {
        'weekly': Decimal('38'),          # 38 hours per week
        'fortnightly': Decimal('76'),     # 76 hours per fortnight
        'monthly': Decimal('165.33')      # Average hours per month
    }
    hours = hours_per_period.get((pay_frequency or "").lower(), Decimal('76'))
    hourly_rate = annual / (Decimal('52') * STANDARD_WEEKLY_HOURS)

    return {
        'gross': _q2(gross),
        'tax': _q2(tax),
        'medicare': _q2(medicare_levy / divisor),
        'net': _q2(net),
        'super': _q2(super_amount),
        'hourly_rate': _q2(hourly_rate),
        'hours': hours
    }


def get_user_ytd_amounts(user: Dict[str, Any]) -> Dict[str, Decimal]:
    """
    Get year-to-date amounts from user record.

    Args:
        user: User document from database

    Returns:
        Dict: Dictionary of YTD amounts
    """
    accrued = user.get('accrued_employment', {}) or {}

    salary_ytd = _clamp_non_negative(_to_decimal(accrued.get('salary_ytd', 0)))
    tax_ytd = _clamp_non_negative(_to_decimal(accrued.get('tax_withheld_ytd', accrued.get('tax_withheld', 0))))
    medicare_ytd = _clamp_non_negative(_to_decimal(accrued.get('medicare_ytd', 0)))

    super_ytd = _clamp_non_negative(_to_decimal(accrued.get('super_ytd', 0)))
    if super_ytd == 0:
        super_ytd = _q2(salary_ytd * SUPER_RATE)

    return {
        'earnings': _q2(salary_ytd),
        'tax': _q2(tax_ytd),
        'medicare': _q2(medicare_ytd),
        'super': _q2(super_ytd)
    }


# Function for backward compatibility with older code
def calculate_tax(
    amount: Union[Decimal, float, str, int],
    tax_rate: Union[Decimal, float, str, int, None] = None,
    include_medicare: bool = False,
    financial_year: str = None
) -> Decimal:
    """
    Calculate tax amount based on income and tax rate.
    This function exists for backwards compatibility.

    Args:
        amount: Annual income amount
        tax_rate: Optional specific tax rate to apply (override brackets)
        include_medicare: Whether to include Medicare levy
        financial_year: Financial year in YYYY-YY format (default: current)

    Returns:
        Decimal: Calculated tax amount
    """
    income = _clamp_non_negative(_to_decimal(amount))

    # Use provided tax rate if specified
    if tax_rate is not None:
        rate = _clamp_non_negative(_to_decimal(tax_rate))
        # If tax_rate provided as percentage (e.g., 30), interpret correctly
        rate_decimal = rate / (Decimal('100')) if rate > 1 else rate
        tax = income * rate_decimal
        if include_medicare:
            tax += calculate_medicare_levy(income, financial_year=financial_year)
        return _q2(tax)

    # Calculate tax using tax brackets
    tax = calculate_annual_tax(income, financial_year)

    # Add Medicare levy if requested
    if include_medicare:
        medicare = calculate_medicare_levy(income, financial_year=financial_year)
        tax += medicare

    return _q2(tax)


# Legacy function for backward compatibility
def calculate_period_amount(annual_amount: Union[Decimal, float, str, int], period_type: str) -> Decimal:
    """
    Calculate period amount based on annual amount.

    Args:
        annual_amount: Annual amount
        period_type: Period type (monthly, weekly, biweekly, etc.)

    Returns:
        Decimal: The calculated period amount
    """
    annual = _clamp_non_negative(_to_decimal(annual_amount))

    # Define period divisors
    period_divisors = {
        'monthly': Decimal('12'),
        'biweekly': Decimal('26'),
        'weekly': Decimal('52'),
        'daily': Decimal('260'),  # Assuming 5 working days per week, 52 weeks
        'fortnightly': Decimal('26'),  # Alias for biweekly
        'quarterly': Decimal('4'),
        'semi-annual': Decimal('2'),
        'annual': Decimal('1')
    }

    # Get divisor for period type (default to monthly if not found)
    divisor = period_divisors.get((period_type or "").lower(), Decimal('12'))

    period_amount = annual / divisor
    return _q2(period_amount)


# ---------------------------------
# Explicit exports for auto-registry
# ---------------------------------
UTIL_EXPORTS = {
    # constants are not exported here; registry focuses on callables/classes/modules
    "get_current_financial_year": get_current_financial_year,
    "get_tax_brackets": get_tax_brackets,
    "get_medicare_thresholds": get_medicare_thresholds,
    "get_lito_params": get_lito_params,
    "calculate_hourly_rate": calculate_hourly_rate,
    "calculate_annual_salary": calculate_annual_salary,
    "calculate_superannuation": calculate_superannuation,
    "calculate_lito": calculate_lito,
    "calculate_medicare_levy": calculate_medicare_levy,
    "calculate_annual_tax": calculate_annual_tax,
    "calculate_period_amounts": calculate_period_amounts,
    "get_user_ytd_amounts": get_user_ytd_amounts,
    "calculate_tax": calculate_tax,
    "calculate_period_amount": calculate_period_amount,
}
