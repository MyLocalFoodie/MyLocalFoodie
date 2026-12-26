#!/usr/bin/env python3
"""
hrmpler.py

This module provides a function to validate Australian phone numbers.
It supports multiple formats, including:
  - Domestic landline numbers: 10 digits, beginning with 0 and an area code digit [2,3,7,8]
  - Domestic mobile numbers: 10 digits, beginning with 04
  - Toll-free numbers: 10 digits, beginning with 1300 or 1800
  - International landline numbers: +61 followed by an area code digit [2,3,7,8] and 8 digits
  - International mobile numbers: +614 followed by 8 digits

The module normalizes user input (removing spaces, dashes, and parentheses) so that numbers
entered in a variety of common formats are validated correctly.
"""

import re
import logging

# Configure module-level logging for debugging and production monitoring.
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def validate_aus_phone_number(phone_str: str) -> bool:
    """
    Validate an Australian phone number.

    This function normalizes the input phone number by stripping spaces, dashes, and
    parentheses, then validates the cleaned number against known Australian phone number
    patterns.

    Supported formats include:
      - Domestic landline: e.g., "02 9876 5432" or "0298765432"
      - Domestic mobile: e.g., "0412 345 678" or "0412345678"
      - Toll‑free: e.g., "1300 123 456" or "1300123456" and "1800 123 456" or "1800123456"
      - International landline: e.g., "+61 2 9876 5432" or "+61298765432"
      - International mobile: e.g., "+61 412 345 678" or "+61412345678"

    Args:
        phone_str (str): The phone number to validate. May contain spaces, dashes, or parentheses.

    Returns:
        bool: True if the phone number is valid; False otherwise.
    """
    try:
        # Normalize the phone number by removing spaces, dashes, and parentheses.
        normalized_phone = re.sub(r"[ \-\(\)]", "", phone_str)
        logger.debug("Normalized phone number: '%s'", normalized_phone)

        # Define regex patterns for valid Australian phone number formats.
        valid_patterns = [
            # Domestic landline: 10 digits, must start with 0 and then a digit from {2,3,7,8}
            r"^0[2378]\d{8}$",
            # Domestic mobile: 10 digits, must start with 04
            r"^04\d{8}$",
            # Toll-free numbers: 10 digits, starting with 1300 or 1800
            r"^(1300|1800)\d{6}$",
            # International landline: starts with +61, followed by area code digit (2,3,7,8) and 8 digits
            r"^\+61[2378]\d{8}$",
            # International mobile: starts with +614 and 8 digits after
            r"^\+614\d{8}$"
        ]

        # Iterate through the patterns and return True if any match.
        for pattern in valid_patterns:
            if re.fullmatch(pattern, normalized_phone):
                logger.debug("Phone number '%s' matches pattern: %s", normalized_phone, pattern)
                return True

        # If no patterns match, the phone number is invalid.
        logger.debug("Phone number '%s' did not match any valid patterns.", normalized_phone)
        return False

    except Exception as e:
        # Log unexpected errors and return False to indicate an invalid phone number.
        logger.error("Error during phone number validation: %s", str(e))
        return False

# Optional: test cases to verify the behavior of the phone number validator.
def normalize_aus_phone_number(phone_str: str) -> str | None:
    """
    Return a valid Australian number in the format the models store, or None.

    Numbers starting with 0 become +61 numbers; 1300/1800 numbers stay as they are.
    """
    if not validate_aus_phone_number(phone_str):
        return None
    phone = re.sub(r"[ \-\(\)]", "", phone_str)
    return f"+61{phone[1:]}" if phone.startswith("0") else phone


if __name__ == "__main__":
    test_numbers = [
        # Domestic formats
        ("0412 345 678", True),   # Valid domestic mobile
        ("02 9876 5432", True),    # Valid domestic landline (NSW)
        ("03 9876 5432", True),    # Valid domestic landline (VIC/TAS)
        ("07 9876 5432", True),    # Valid domestic landline (QLD)
        ("08 9876 5432", True),    # Valid domestic landline (SA/NT)
        ("1300 123 456", True),    # Valid toll-free (1300)
        ("1800 123 456", True),    # Valid toll-free (1800)
        # International formats
        ("+61 412 345 678", True), # Valid international mobile
        ("+61 2 9876 5432", True),  # Valid international landline (NSW)
        # Variations with additional formatting characters
        ("(02) 9876-5432", True),  # Valid domestic landline with parentheses and dash
        # Invalid formats
        ("041234567", False),      # Too short for mobile number
        ("1234567890", False),     # Invalid prefix for Australian numbers
        ("+612987654321", False),  # Too many digits for international landline
        ("04-12-345-6789", False), # Too many digits
        ("+6141234567", False)     # Too short for international mobile
    ]

    for number, expected in test_numbers:
        result = validate_aus_phone_number(number)
        print(f"Phone: {number} -> Valid: {result} (Expected: {expected})")
