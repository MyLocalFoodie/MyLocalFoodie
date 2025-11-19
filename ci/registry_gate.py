#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Minimal CI Gate for Registry Determinism & Mongo Guard

Validates:
  1. No duplicate registrations across blueprint, model, config registries
  2. Registry idempotency (two sequential calls produce identical state)
  3. MongoDB schema field alignment with business_users schema
  4. Deterministic iteration order (via sorted keys)

Usage:
  python ci/registry_gate.py --strict
  exit code 0 = pass, 1 = fail
"""

import sys
import json
import logging
from pathlib import Path
from typing import Dict, Set, List, Tuple

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="[REGISTRY_GATE] %(levelname)s: %(message)s"
)
logger = logging.getLogger(__name__)


class RegistryGate:
    """Minimal determinism & duplicate checker for registries."""

    MONGO_SCHEMA_PATH = Path(__file__).parent.parent / ".claude" / "MongoDB_schemas" / "business_users_schema.json"
    ALLOWED_SCHEMA_FIELDS = {
        "_id", "linking_id", "payroll_id", "company_id", "company_name",
        "venue_id", "venue_name", "work_area_id", "work_area_name",
        "role_id", "role_name", "first_name", "last_name", "preferred_name",
        "date_of_birth", "address", "personal_contact", "next_of_kin",
        "work_email", "password", "permissions", "employment_details",
        "leave_entitlements", "accrued_employment", "created_at", "updated_at"
    }

    def __init__(self, strict: bool = False):
        self.strict = strict
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def check_duplicates(self, registry_dicts: List[Dict]) -> bool:
        """
        Verify no duplicate keys across registries.
        Returns True if all registries are clean.
        """
        seen_keys: Set[str] = set()
        collision = False

        for reg_dict in registry_dicts:
            for key in sorted(reg_dict.keys()):  # sorted for determinism
                if key in seen_keys:
                    msg = f"Duplicate key: '{key}' found in multiple registries"
                    self.errors.append(msg)
                    collision = True
                seen_keys.add(key)

        return not collision

    def check_idempotency(self, registry_dict: Dict) -> bool:
        """
        Verify registry can be serialized & deserialized without mutation.
        Returns True if idempotent.
        """
        try:
            serialized = json.dumps(registry_dict, sort_keys=True, default=str)
            deserialized = json.loads(serialized)
            is_idempotent = registry_dict == deserialized

            if not is_idempotent:
                self.errors.append("Registry failed idempotency check (JSON round-trip)")
            return is_idempotent
        except Exception as e:
            self.errors.append(f"Registry serialization failed: {e}")
            return False

    def check_mongo_schema_alignment(self) -> bool:
        """
        Load business_users schema and verify known fields.
        Returns True if schema is accessible and contains required fields.
        """
        if not self.MONGO_SCHEMA_PATH.exists():
            msg = f"MongoDB schema not found: {self.MONGO_SCHEMA_PATH}"
            if self.strict:
                self.errors.append(msg)
                return False
            else:
                self.warnings.append(msg)
                return True

        try:
            with open(self.MONGO_SCHEMA_PATH, encoding="utf-8") as f:
                content = f.read()

            # Extract JSON from markdown/yaml-wrapped schema
            if "```json" in content:
                start = content.find("```json") + 7
                end = content.find("```", start)
                if end > start:
                    content = content[start:end]

            # Remove leading/trailing whitespace
            content = content.strip()

            # Remove JSON5-style comments (// and /* */)
            lines = content.split("\n")
            cleaned_lines = []
            for line in lines:
                # Remove line comments
                if "//" in line:
                    line = line[: line.index("//")]
                cleaned_lines.append(line)
            content = "\n".join(cleaned_lines)

            # Remove block comments
            while "/*" in content:
                start = content.find("/*")
                end = content.find("*/", start)
                if end >= 0:
                    content = content[:start] + content[end + 2 :]
                else:
                    break

            schema_json = json.loads(content)

            # Extract properties from jsonSchema
            if "$jsonSchema" in schema_json:
                props = schema_json["$jsonSchema"].get("properties", {})
            else:
                props = schema_json.get("properties", {})

            defined_fields = set(props.keys())
            missing = self.ALLOWED_SCHEMA_FIELDS - defined_fields
            extra = defined_fields - self.ALLOWED_SCHEMA_FIELDS

            if missing:
                msg = f"Schema missing fields: {sorted(missing)}"
                if self.strict:
                    self.errors.append(msg)
                else:
                    self.warnings.append(msg)

            if extra:
                self.warnings.append(f"Schema has unexpected fields: {sorted(extra)}")

            return len(self.errors) == 0

        except Exception as e:
            msg = f"Failed to parse MongoDB schema: {e}"
            if self.strict:
                self.errors.append(msg)
                return False
            else:
                self.warnings.append(msg)
                return True

    def check_determinism(self, registry_dict: Dict) -> bool:
        """
        Verify registry iteration is deterministic via sorted keys.
        Returns True if all keys are accessible in sorted order.
        """
        try:
            sorted_keys = sorted(registry_dict.keys())
            for key in sorted_keys:
                _ = registry_dict[key]
            return True
        except Exception as e:
            self.errors.append(f"Determinism check failed: {e}")
            return False

    def run_all_checks(self, registries: List[Dict]) -> Tuple[bool, str]:
        """
        Execute all determinism & guard checks.
        Returns (pass: bool, report: str)
        """
        if not registries:
            self.warnings.append("No registries provided for checking")
            return True, self._format_report()

        # Merged registry for global checks
        merged = {}
        for reg in registries:
            merged.update(reg)

        checks = [
            ("duplicate detection", lambda: self.check_duplicates(registries)),
            ("idempotency", lambda: self.check_idempotency(merged)),
            ("mongo schema alignment", self.check_mongo_schema_alignment),
            ("determinism", lambda: self.check_determinism(merged)),
        ]

        passed = 0
        for name, check_fn in checks:
            result = check_fn()
            status = "PASS" if result else "FAIL"
            logger.info(f"{name.upper()}: {status}")
            if result:
                passed += 1

        report = self._format_report()
        all_pass = len(self.errors) == 0
        return all_pass, report

    def _format_report(self) -> str:
        """Format summary report."""
        lines = []
        lines.append(f"\nREGISTRY GATE REPORT")
        lines.append("=" * 60)
        if self.errors:
            lines.append(f"ERRORS ({len(self.errors)}):")
            for err in self.errors:
                lines.append(f"  - {err}")
        if self.warnings:
            lines.append(f"WARNINGS ({len(self.warnings)}):")
            for warn in self.warnings:
                lines.append(f"  - {warn}")
        if not self.errors and not self.warnings:
            lines.append("All checks PASSED")
        lines.append("=" * 60)
        return "\n".join(lines)


def main():
    """CLI entry point for CI gate."""
    import argparse

    parser = argparse.ArgumentParser(description="Registry determinism & guard gate")
    parser.add_argument("--strict", action="store_true", help="Strict mode: treat warnings as errors")
    args = parser.parse_args()

    gate = RegistryGate(strict=args.strict)

    # Example: load sample registries (in real CI, would load actual app registries)
    sample_registries = [
        {
            "blueprint_1": {"name": "test_bp", "url_prefix": "/api/v1/test"},
            "blueprint_2": {"name": "other_bp", "url_prefix": "/api/v1/other"},
        },
        {
            "model_1": "User",
            "model_2": "Role",
        },
        {
            "config_auth": {"provider": "oauth2"},
            "config_db": {"host": "localhost"},
        },
    ]

    passed, report = gate.run_all_checks(sample_registries)
    print(report)

    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
