# ------------------------------------------------------------
#                   config/payroll/__init__.py
# ------------------------------------------------------------
"""
Payroll Configuration Package
------------------------------
Provides unified access to national and state-specific payroll configurations.
Handles dynamic loading of state rules and validation of configuration integrity.

Public API:
    from config.payroll import (
        get_national_config,
        get_state_config,
        get_combined_config,
        PayrollConfigError,
        InvalidStateCodeError,
        StateConfigLoadError,
    )
"""

from __future__ import annotations

import importlib
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

# National configuration cache (validated on import)
NATIONAL_CONFIG: Dict[str, Any] | None = None

# State configuration cache (per-process)
STATE_CONFIG_CACHE: Dict[str, Dict[str, Any]] = {}


# ------------------------- Exceptions -------------------------

class PayrollConfigError(Exception):
    """Base exception for configuration errors."""


class InvalidStateCodeError(PayrollConfigError):
    """Raised when an invalid state/territory code is provided."""


class StateConfigLoadError(PayrollConfigError):
    """Raised when a state configuration module fails to load or is invalid."""


# -------------------- National configuration -------------------

def _load_national_config() -> Dict[str, Any]:
    """
    Load and validate the national payroll configuration from payroll_config.py.
    Ensures required keys are present before exposing configuration.
    """
    try:
        from . import payroll_config
    except ImportError as e:
        logger.error("National payroll config missing: %s", e)
        raise PayrollConfigError("Missing national payroll configuration") from e

    required_keys = {
        "SUPERANNUATION",
        "TAX_BRACKETS",
        "MEDICARE",
        "LEAVE_ENTITLEMENTS",
    }

    config = {
        k: getattr(payroll_config, k)
        for k in dir(payroll_config)
        if not k.startswith("_")
    }

    missing = required_keys - config.keys()
    if missing:
        logger.critical("Missing required national config keys: %s", missing)
        raise PayrollConfigError(f"Missing national config keys: {missing}")

    return config


def get_national_config() -> Dict[str, Any]:
    """Return a shallow copy of the validated national payroll configuration."""
    global NATIONAL_CONFIG
    if NATIONAL_CONFIG is None:
        NATIONAL_CONFIG = _load_national_config()
    return NATIONAL_CONFIG.copy()


# ---------------------- State configuration --------------------

def validate_state_code(state_code: str) -> None:
    """Validate two/three-letter state/territory code."""
    valid_codes = {"nsw", "vic", "qld", "wa", "sa", "tas", "act", "nt"}
    if state_code.lower() not in valid_codes:
        raise InvalidStateCodeError(f"Invalid state code: {state_code}")


def load_state_config(state_code: str) -> Dict[str, Any]:
    """
    Load and validate a state-specific configuration module named
    `{state}Tax_config.py` (e.g., nswTax_config.py).
    """
    state_code = state_code.lower()
    validate_state_code(state_code)

    if state_code in STATE_CONFIG_CACHE:
        return STATE_CONFIG_CACHE[state_code]

    try:
        module = importlib.import_module(f".{state_code}Tax_config", package="config.payroll")
        config = getattr(module, "STATE_CONFIG")
    except (ImportError, AttributeError) as e:
        logger.error("State config load failed for %s: %s", state_code, e)
        raise StateConfigLoadError(f"Failed to load config for {state_code}") from e

    # Minimal required keys
    required_keys = {"payroll_tax", "workers_comp"}
    missing = required_keys - config.keys()
    if missing:
        logger.error("State %s config missing keys: %s", state_code, missing)
        raise StateConfigLoadError(f"{state_code} config missing keys: {missing}")

    STATE_CONFIG_CACHE[state_code] = config
    return config


def get_state_config(state_code: str) -> Dict[str, Any]:
    """Return a shallow copy of the validated state payroll configuration."""
    state_code = state_code.lower()
    if state_code in STATE_CONFIG_CACHE:
        return STATE_CONFIG_CACHE[state_code].copy()
    return load_state_config(state_code).copy()


def get_combined_config(state_code: str) -> Dict[str, Any]:
    """
    Return a merged dictionary containing national and state configuration,
    plus a small 'composite' section for convenient cross-lookups.
    """
    national = get_national_config()
    state = get_state_config(state_code)

    return {
        "national": national,
        "state": state,
        "composite": {
            "total_tax_rates": {
                "national": national["TAX_BRACKETS"],
                "state_payroll": state["payroll_tax"]["rate"],
            }
        },
    }


# Initialize national config on import for fast failures in misconfigured envs.
try:
    NATIONAL_CONFIG = _load_national_config()
except PayrollConfigError as e:
    logger.critical("Critical payroll configuration error: %s", e)
    raise

__all__ = [
    # API
    "get_national_config",
    "get_state_config",
    "get_combined_config",
    # Exceptions
    "PayrollConfigError",
    "InvalidStateCodeError",
    "StateConfigLoadError",
]
