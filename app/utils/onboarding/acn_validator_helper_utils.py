#!/usr/bin/env python3
"""
helper.py

This module provides a function to validate Australian Company Numbers (ACNs).
The ACN is a nine-digit number (often displayed in the format "XXX XXX XXX") in
which the last digit is a check digit computed using a modified modulus‑10 algorithm.

Validation steps:
    1. Remove any spaces.
    2. Ensure the cleaned ACN consists of exactly 9 digits.
    3. Multiply each of the first eight digits by a weighting factor:
         Weights: [8, 7, 6, 5, 4, 3, 2, 1]
    4. Sum these products.
    5. Calculate the remainder of the sum divided by 10.
    6. Subtract the remainder from 10 to compute the check digit.
         (If the result is 10, use 0 instead.)
    7. The ACN is valid if the computed check digit equals the ninth digit.
"""

import re
import logging

# Configure module-level logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def validate_acn(acn_str: str) -> bool:
    """
    Validate an Australian Company Number (ACN) based on the modified modulus-10 check digit calculation.

    The function removes spaces from the input, verifies that it contains exactly 9 digits,
    calculates the check digit from the first eight digits using the weighting factors, and then
    compares the calculated check digit with the provided ninth digit.

    Args:
        acn_str (str): The ACN string to validate. It may include spaces (e.g., "004 085 616").

    Returns:
        bool: True if the ACN is valid; False otherwise.
    """
    try:
        # Remove any spaces for normalization
        clean_acn = acn_str.replace(" ", "")
        logger.debug("Normalized ACN (spaces removed): %s", clean_acn)

        # Verify that the ACN contains exactly 9 digits
        if not re.fullmatch(r"\d{9}", clean_acn):
            logger.debug("ACN does not match the required 9-digit format: %s", clean_acn)
            return False

        # Convert the string into a list of integers
        digits = [int(char) for char in clean_acn]
        logger.debug("ACN digits: %s", digits)

        # Define weighting factors for the first 8 digits as per the specification
        weights = [8, 7, 6, 5, 4, 3, 2, 1]
        logger.debug("Weighting factors: %s", weights)

        # Calculate the weighted sum for the first eight digits
        weighted_sum = sum(d * w for d, w in zip(digits[:8], weights))
        logger.debug("Calculated weighted sum: %d", weighted_sum)

        # Calculate the remainder of the weighted sum when divided by 10
        remainder = weighted_sum % 10
        logger.debug("Remainder after dividing by 10: %d", remainder)

        # Calculate the check digit by subtracting the remainder from 10
        calculated_check_digit = 10 - remainder
        # If the result is 10, the check digit should be 0
        if calculated_check_digit == 10:
            calculated_check_digit = 0
        logger.debug("Calculated check digit: %d", calculated_check_digit)

        # The provided check digit is the 9th digit in the ACN
        provided_check_digit = digits[8]
        logger.debug("Provided check digit from ACN: %d", provided_check_digit)

        # The ACN is valid if the calculated check digit equals the provided check digit
        is_valid = calculated_check_digit == provided_check_digit
        logger.debug("ACN valid: %s", is_valid)
        return is_valid

    except Exception as e:
        # Log any unexpected exceptions and return False for validation
        logger.error("Error during ACN validation: %s", str(e))
        return False

# Optional test cases: Run these when executing the module directly.
if __name__ == "__main__":
    # List of test cases (ACN, expected result)
    test_acns = [
        ("004 085 616", True),  # Example provided in the specification
        ("000 000 019", True),
        ("000250000", True),
        ("000500005", True),
        ("001000004", True),
        ("001250004", True),
        ("001500009", True),
        ("001749999", True),
        ("001999999", True),
        # Examples with incorrect check digit or format
        ("004085617", False),  # Incorrect check digit
        ("12345678", False),   # Too short
        ("ABC DEF GHI", False) # Non-numeric input
    ]

    for acn, expected in test_acns:
        result = validate_acn(acn)
        print(f"ACN: {acn} -> Valid: {result} (Expected: {expected})")
