# app/scripts/roles/import_employment_roles.py
# -*- coding: utf-8 -*-
"""
Employment Roles Import Script

Imports employment roles from JSON file into MongoDB.
Supports idempotent upsert operations for safe re-runs.

Usage:
    python -m app.scripts.roles.import_employment_roles <json_path> [mongo_uri]

Environment Variables:
    MONGODB_URI: MongoDB connection string (default: mongodb://localhost:27017/mylocalfoodie)
    EMPLOYMENT_ROLES_JSON: Path to JSON file if not provided as argument
"""

from __future__ import annotations

logger = logging.getLogger(__name__)

import logging

import os
import sys
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple
from logging import getLogger, basicConfig, INFO

# Configure logging
basicConfig(level=INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
log = getLogger(__name__)


def validate_json_file(json_path: Path) -> Tuple[bool, str]:
    """
    Validate that JSON file exists and is readable.

    Args:
        json_path: Path to JSON file

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not json_path.exists():
        return False, f"File not found: {json_path}"

    if not json_path.is_file():
        return False, f"Path is not a file: {json_path}"

    if not json_path.suffix.lower() in ('.json', '.txt'):
        return False, f"File must be .json or .txt: {json_path}"

    # Try to read and parse JSON
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if not isinstance(data, list):
            return False, "JSON file must contain an array of role objects"

        if len(data) == 0:
            return False, "JSON file contains no roles"

        return True, ""

    except json.JSONDecodeError as e:
        return False, f"Invalid JSON format: {e}"
    except Exception as e:
        return False, f"Error reading file: {e}"


def validate_role_object(role: Dict[str, Any], index: int) -> Tuple[bool, str]:
    """
    Validate a single role object has required fields.

    Args:
        role: Role dictionary
        index: Index in the array (for error messages)

    Returns:
        Tuple of (is_valid, error_message)
    """
    required_fields = ["job_title"]  # Only job_title is truly required

    for field in required_fields:
        if field not in role or not role[field]:
            return False, f"Row {index}: Missing required field '{field}'"

    # Check for role_id or roleId
    if "role_id" not in role and "roleId" not in role:
        return False, f"Row {index}: Missing 'role_id' or 'roleId'"

    return True, ""


def normalize_role_object(role: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize a role object to standard field names.

    Args:
        role: Raw role dictionary from JSON

    Returns:
        Normalized role dictionary
    """
    normalized = {}

    # Handle role_id vs roleId
    normalized["role_id"] = role.get("role_id") or role.get("roleId") or ""

    # Standard fields
    normalized["job_title"] = role.get("job_title", "")
    normalized["job_class"] = role.get("class") or role.get("job_class", "")
    normalized["job_description"] = role.get("job_description", "")

    # Lists
    normalized["responsibilities_and_duties"] = (
        role.get("responsibilities_and_duties") or
        role.get("responsibilities") or
        []
    )

    normalized["qualifications_and_skills"] = (
        role.get("qualifications_and_skills") or
        role.get("qualifications") or
        []
    )

    return normalized


def import_roles(
    json_path: Path,
    mongo_uri: str,
    dry_run: bool = False
) -> Tuple[int, int, List[str]]:
    """
    Import employment roles from JSON file.

    Args:
        json_path: Path to JSON file
        mongo_uri: MongoDB connection URI
        dry_run: If True, validate but don't write to database

    Returns:
        Tuple of (succeeded_count, failed_count, error_messages)
    """
    try:
        from mongoengine import connect
        from app.models.roles.employment.employment_role_models import EmploymentRole
    except ImportError as e:
        log.error(f"Failed to import required modules: {e}")
        return 0, 0, [f"Import error: {e}"]

    # Connect to MongoDB
    if not dry_run:
        try:
            connect(host=mongo_uri)
            log.info(f"Connected to MongoDB: {mongo_uri}")
        except Exception as e:
            return 0, 0, [f"MongoDB connection failed: {e}"]

    # Load JSON data
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        return 0, 0, [f"Failed to load JSON: {e}"]

    succeeded = 0
    failed = 0
    errors = []

    log.info(f"Processing {len(data)} roles...")

    for idx, role in enumerate(data):
        try:
            # Validate
            is_valid, error = validate_role_object(role, idx)
            if not is_valid:
                failed += 1
                errors.append(error)
                continue

            # Normalize
            normalized = normalize_role_object(role)
            role_id = normalized["role_id"]

            if dry_run:
                log.info(f"[DRY RUN] Would upsert role: {role_id} - {normalized['job_title']}")
                succeeded += 1
                continue

            # Upsert to database
            try:
                EmploymentRole.objects(role_id=role_id).modify(
                    upsert=True,
                    new=True,
                    set__job_title=normalized["job_title"],
                    set__job_class=normalized["job_class"],
                    set__job_description=normalized["job_description"],
                    set__responsibilities_and_duties=normalized["responsibilities_and_duties"],
                    set__qualifications_and_skills=normalized["qualifications_and_skills"],
                )

                succeeded += 1

                if succeeded % 10 == 0:
                    log.info(f"Progress: {succeeded} roles imported...")

            except Exception as e:
                failed += 1
                errors.append(f"Row {idx} (role_id={role_id}): Database error - {e}")

        except Exception as e:
            failed += 1
            errors.append(f"Row {idx}: Unexpected error - {e}")

    return succeeded, failed, errors


def main(argv: List[str] = None) -> int:
    """
    Main entry point for the import script.

    Args:
        argv: Command line arguments (defaults to sys.argv[1:])

    Returns:
        Exit code (0 for success, non-zero for failure)
    """
    if argv is None:
        argv = sys.argv[1:]

    # Parse arguments
    if len(argv) == 0:
        json_path_str = os.getenv("EMPLOYMENT_ROLES_JSON")
        if not json_path_str:
            logger.error("Error: No JSON file specified", file=sys.stderr)
            logger.info("\nUsage:", file=sys.stderr)
            logger.info("  python -m app.scripts.roles.import_employment_roles <json_path> [mongo_uri]", file=sys.stderr)
            logger.info("\nOr set environment variable:", file=sys.stderr)
            logger.info("  EMPLOYMENT_ROLES_JSON=/path/to/roles.json", file=sys.stderr)
            return 1
    else:
        json_path_str = argv[0]

    json_path = Path(json_path_str).resolve()

    # Get MongoDB URI
    if len(argv) > 1:
        mongo_uri = argv[1]
    else:
        mongo_uri = os.getenv(
            "MONGODB_URI",
            "mongodb://localhost:27017/mylocalfoodie"
        )

    # Check for dry run flag
    dry_run = "--dry-run" in argv or "-n" in argv

    # Validate JSON file
    log.info(f"Validating JSON file: {json_path}")
    is_valid, error = validate_json_file(json_path)
    if not is_valid:
        log.error(f"Validation failed: {error}")
        return 1

    log.info("✓ JSON file is valid")

    # Perform import
    if dry_run:
        log.info("DRY RUN MODE - No changes will be made to the database")

    log.info(f"MongoDB URI: {mongo_uri}")
    log.info("Starting import...")

    succeeded, failed, errors = import_roles(json_path, mongo_uri, dry_run=dry_run)

    # Report results
    logger.info("\n" + "="*80)
    logger.info("IMPORT COMPLETE")
    logger.info("="*80)
    logger.info("✓ Succeeded: %s", succeeded)
    logger.error("✗ Failed: %s", failed)
    logger.error("Total: %s", succeeded + failed)

    if errors:
        logger.error("\nErrors (%s):", len(errors))
        # Show first 20 errors
        for error in errors[:20]:
            logger.error("  • %s", error)

        if len(errors) > 20:
            logger.error("\n  ... and %s more errors", len(errors) - 20)
            logger.error(f"\nRun with VERBOSE=1 to see all errors")

    if failed > 0:
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
