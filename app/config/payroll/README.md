# Payroll Configuration System

## Overview

The `config/payroll` package provides a comprehensive configuration system for Australian payroll processing. It centrally manages:

- National tax and superannuation rates
- State-specific payroll taxes and workers' compensation
- Leave entitlements and calculations
- Tax brackets and offsets

## Directory Structure

```
payroll/
├── __init__.py           # Package initialization and configuration access
├── payroll_config.py     # National payroll settings for 2024-25
├── nswTax_config.py      # New South Wales specific configurations
├── vicTax_config.py      # Victoria specific configurations
├── qldTax_config.py      # Queensland specific configurations
└── [other state files]   # Additional state configurations
```

## Key Components

### National Configuration (`payroll_config.py`)

Contains base configuration used across all states:

- Superannuation rates (11.5% for 2024-25)
- Tax brackets for residents and non-residents
- Medicare levy and surcharge thresholds
- Standard working hours calculations
- Leave entitlements (annual, personal, compassionate)
- Student loan repayment thresholds
- Tax offsets (LITO, SAPTO)

### State Configurations

Each state file (e.g., `nswTax_config.py`) defines state-specific rules:

- Payroll tax thresholds and rates
- Workers' compensation base rates
- Long service leave accrual rules
- State-specific levies

### Configuration Manager (`__init__.py`)

Provides unified access to configuration with:

- Dynamic state configuration loading
- Configuration validation
- Caching for performance
- Combined national + state configurations

## Usage Examples

### Basic Usage

```python
from config.payroll import get_national_config, get_state_config

# Get national tax rates
national_config = get_national_config()
super_rate = national_config['SUPERANNUATION']['rate']  # 0.115

# Get state-specific rates
nsw_config = get_state_config('nsw')
nsw_payroll_tax = nsw_config['payroll_tax']['rate']  # 0.0475
```

### Combined Configuration

```python
from config.payroll import get_combined_config

# Get merged national + state configuration
vic_combined = get_combined_config('vic')

# Access through dot notation
standard_hours = vic_combined['national']['STANDARD_HOURS']['weekly']  # 38
vic_payroll_tax = vic_combined['state']['payroll_tax']['rate']  # 0.0485
```

### Accessing Multiple States

```python
from config.payroll import get_state_config

# Compare payroll tax across states
nsw = get_state_config('nsw')
vic = get_state_config('vic')
qld = get_state_config('qld')

tax_comparison = {
    'nsw': nsw['payroll_tax']['threshold'],  # 1,200,000
    'vic': vic['payroll_tax']['threshold'],  # 700,000
    'qld': qld['payroll_tax']['threshold']   # 1,300,000
}
```

## Configuration Structure

### National Configuration Schema

```python
{
    'SUPERANNUATION': {
        'rate': Decimal('0.115'),
        'max_quarterly_base': Decimal('62270'),
        'minimum_employee_earnings': Decimal('0')
    },
    'TAX_BRACKETS': {
        'resident': [...],
        'non_resident': [...]
    },
    'MEDICARE': {...},
    'LEAVE_ENTITLEMENTS': {...},
    'STANDARD_HOURS': {...},
    # Additional national settings
}
```

### State Configuration Schema

```python
{
    'payroll_tax': {
        'threshold': Decimal('1200000'),  # Example for NSW
        'rate': Decimal('0.0475')
    },
    'workers_comp': {
        'base_rate': Decimal('0.015'),
        # State-specific components
    },
    'long_service_leave': {
        'accrual_rate': Decimal('0.0133'),
        # State-specific components
    },
    'other_levies': {
        # State-specific levies
    }
}
```

## Adding New State Configurations

To add support for a new state/territory:

1. Create a new file named `[state-code]Tax_config.py` (e.g., `waTax_config.py`)
2. Define the `STATE_CONFIG` dictionary with required keys:
   ```python
   from decimal import Decimal
   
   STATE_CONFIG = {
       'payroll_tax': {
           'threshold': Decimal('...')
           # Other payroll tax configuration
       },
       'workers_comp': {
           # Workers compensation configuration
       }
       # Additional state-specific configuration
   }
   ```
3. The system will automatically detect and load the new state configuration

## Updating Configuration Values

For annual updates:

1. Update the values in `payroll_config.py` for national changes
2. Update each state file for state-specific changes
3. Update docstrings to reflect the current financial year

## Validation

The system validates configurations when loaded:

- Ensures required keys are present
- Validates state codes against supported list
- Caches validated configurations for performance

## Troubleshooting

### Missing State Configuration

If you encounter a `StateConfigLoadError`, check:
- The state code is valid (nsw, vic, qld, wa, sa, tas, act, nt)
- The corresponding state file exists
- The state file contains a `STATE_CONFIG` dictionary with required keys

### National Configuration Errors

If you encounter a `PayrollConfigError` with missing keys:
- Ensure `payroll_config.py` contains all required configuration keys
- Verify that required keys match those expected in `_load_national_config()`

## Notes

- All monetary values use Python's `Decimal` type to avoid floating-point errors
- Configurations are copied when retrieved to prevent accidental modification
- Configuration is validated on import to catch errors early
