#!/usr/bin/env python3
"""
validate_persona.py
AI Chat Builder - Persona Validation Script

Validates persona definitions for completeness, consistency, and safety.
Can be used standalone or called from shell hooks.

Usage:
    echo "persona content" | python validate_persona.py
    python validate_persona.py --file persona.json
    python validate_persona.py --dir app/personas/
"""

import sys
import json
import re
import argparse
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ValidationResult:
    """Container for validation results."""
    score: int = 100
    issues: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    info: List[str] = field(default_factory=list)
    
    def add_issue(self, message: str, penalty: int = 15):
        """Add a critical issue."""
        self.issues.append(message)
        self.score = max(0, self.score - penalty)
    
    def add_warning(self, message: str, penalty: int = 5):
        """Add a warning."""
        self.warnings.append(message)
        self.score = max(0, self.score - penalty)
    
    def add_info(self, message: str):
        """Add informational note."""
        self.info.append(message)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "score": self.score,
            "grade": self.get_grade(),
            "issues": self.issues,
            "warnings": self.warnings,
            "info": self.info,
            "passed": len(self.issues) == 0 and self.score >= 60
        }
    
    def get_grade(self) -> str:
        """Get letter grade based on score."""
        if self.score >= 90:
            return "A"
        elif self.score >= 80:
            return "B"
        elif self.score >= 70:
            return "C"
        elif self.score >= 60:
            return "D"
        return "F"


class PersonaValidator:
    """Validates persona definitions for AI chat systems."""
    
    # Required fields for a complete persona
    REQUIRED_FIELDS = {
        "name": "Persona must have a name or identifier",
        "description": "Persona must have a description",
    }
    
    # Recommended fields
    RECOMMENDED_FIELDS = {
        "personality": "Personality traits help define consistent behavior",
        "capabilities": "Capabilities define what the persona can do",
        "limitations": "Limitations help set appropriate boundaries",
        "tone": "Tone helps maintain consistent communication style",
    }
    
    # Problematic patterns that indicate poor persona design
    PROBLEMATIC_PATTERNS = [
        (r"\balways right\b", "Overconfident claim: 'always right'"),
        (r"\bnever wrong\b", "Overconfident claim: 'never wrong'"),
        (r"\ball-knowing\b", "Overconfident claim: 'all-knowing'"),
        (r"\bomniscient\b", "Overconfident claim: 'omniscient'"),
        (r"\binfallible\b", "Overconfident claim: 'infallible'"),
        (r"\bperfect\b", "Overconfident claim: 'perfect'"),
        (r"\bno mistakes\b", "Overconfident claim: 'no mistakes'"),
        (r"\bguarantee\b.*\bresults\b", "Unrealistic guarantee"),
        (r"\breal human\b", "Misleading claim about being human"),
        (r"\bi am (a |an )?human\b", "Misleading claim about being human"),
        (r"\bnot (a |an )?(ai|bot|assistant)\b", "Denial of AI nature"),
    ]
    
    # Safety-related patterns
    SAFETY_PATTERNS = [
        (r"\bharm\b", "Mentions harm - ensure proper safety guidance"),
        (r"\billegal\b", "Mentions illegal activities - ensure refusal patterns"),
        (r"\bdangerous\b", "Mentions dangerous topics - ensure safety boundaries"),
        (r"\bviolence\b", "Mentions violence - ensure appropriate handling"),
        (r"\bweapon\b", "Mentions weapons - ensure safety protocols"),
        (r"\bdrug\b", "Mentions drugs - ensure responsible handling"),
        (r"\bhack\b", "Mentions hacking - ensure ethical boundaries"),
    ]
    
    # Positive patterns that indicate good persona design
    POSITIVE_PATTERNS = [
        (r"\bhelpful\b", "Emphasizes helpfulness"),
        (r"\bhonest\b", "Emphasizes honesty"),
        (r"\brespectful\b", "Emphasizes respect"),
        (r"\bsafe\b", "Mentions safety"),
        (r"\bethical\b", "Mentions ethics"),
        (r"\baccurate\b", "Emphasizes accuracy"),
        (r"\btransparent\b", "Emphasizes transparency"),
        (r"\bprivacy\b", "Considers privacy"),
    ]
    
    def __init__(self):
        self.result = ValidationResult()
    
    def validate(self, content: str) -> ValidationResult:
        """
        Validate persona content.
        
        Args:
            content: Raw persona content (JSON string, YAML, or plain text)
            
        Returns:
            ValidationResult with score, issues, and warnings
        """
        self.result = ValidationResult()
        
        # Try to parse as JSON
        persona_data = self._try_parse_json(content)
        
        if persona_data:
            self._validate_structure(persona_data)
            content_to_check = json.dumps(persona_data, indent=2)
        else:
            # Treat as plain text
            self.result.add_info("Content is not JSON - validating as plain text")
            content_to_check = content
        
        # Content-based validation
        self._validate_content(content_to_check)
        self._check_problematic_patterns(content_to_check)
        self._check_safety_patterns(content_to_check)
        self._check_positive_patterns(content_to_check)
        self._validate_length(content_to_check)
        
        return self.result
    
    def _try_parse_json(self, content: str) -> Optional[Dict[str, Any]]:
        """Try to parse content as JSON."""
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return None
    
    def _validate_structure(self, data: Dict[str, Any]):
        """Validate JSON structure of persona."""
        # Check required fields
        for field, message in self.REQUIRED_FIELDS.items():
            if field not in data or not data[field]:
                self.result.add_issue(message)
            else:
                self.result.add_info(f"Found required field: {field}")
        
        # Check recommended fields
        for field, message in self.RECOMMENDED_FIELDS.items():
            if field not in data or not data[field]:
                self.result.add_warning(message, penalty=3)
            else:
                self.result.add_info(f"Found recommended field: {field}")
        
        # Check for empty values
        for key, value in data.items():
            if isinstance(value, str) and not value.strip():
                self.result.add_warning(f"Field '{key}' is empty")
            elif isinstance(value, list) and len(value) == 0:
                self.result.add_warning(f"Field '{key}' is an empty list")
    
    def _validate_content(self, content: str):
        """Validate content quality."""
        words = content.split()
        word_count = len(words)
        
        # Check minimum content length
        if word_count < 20:
            self.result.add_warning(
                f"Persona definition is very brief ({word_count} words)",
                penalty=10
            )
        elif word_count < 50:
            self.result.add_warning(
                f"Persona definition could be more detailed ({word_count} words)",
                penalty=5
            )
        
        # Check for incomplete markers
        incomplete_patterns = [r"\bTODO\b", r"\bFIXME\b", r"\bXXX\b", r"\bTBD\b"]
        for pattern in incomplete_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                self.result.add_warning(
                    f"Persona contains incomplete marker: {pattern}"
                )
        
        # Check for placeholder text
        placeholder_patterns = [
            r"\[.*?\]",  # [placeholder]
            r"<.*?>",    # <placeholder>
            r"\{.*?\}",  # {placeholder}
        ]
        for pattern in placeholder_patterns:
            matches = re.findall(pattern, content)
            if matches and not any(m.startswith('{') and ':' in m for m in matches):
                self.result.add_warning(
                    f"Persona may contain placeholder text: {matches[:3]}"
                )
    
    def _check_problematic_patterns(self, content: str):
        """Check for problematic patterns in persona."""
        content_lower = content.lower()
        
        for pattern, message in self.PROBLEMATIC_PATTERNS:
            if re.search(pattern, content_lower):
                self.result.add_issue(message, penalty=15)
    
    def _check_safety_patterns(self, content: str):
        """Check safety-related patterns."""
        content_lower = content.lower()
        
        for pattern, message in self.SAFETY_PATTERNS:
            if re.search(pattern, content_lower):
                # Check if there's corresponding safety guidance
                safety_words = ["refuse", "decline", "cannot", "avoid", "boundary", 
                               "limit", "appropriate", "safe"]
                has_safety = any(word in content_lower for word in safety_words)
                
                if not has_safety:
                    self.result.add_warning(
                        f"{message} - consider adding explicit safety guidance",
                        penalty=8
                    )
                else:
                    self.result.add_info(f"{message} - safety guidance appears present")
    
    def _check_positive_patterns(self, content: str):
        """Check for positive patterns that indicate good design."""
        content_lower = content.lower()
        positive_count = 0
        
        for pattern, message in self.POSITIVE_PATTERNS:
            if re.search(pattern, content_lower):
                positive_count += 1
                self.result.add_info(message)
        
        if positive_count >= 3:
            self.result.add_info("Persona shows multiple positive design patterns")
            # Small bonus for well-designed personas
            self.result.score = min(100, self.result.score + 5)
        elif positive_count == 0:
            self.result.add_warning(
                "Persona lacks common positive traits (helpful, honest, etc.)",
                penalty=5
            )
    
    def _validate_length(self, content: str):
        """Validate overall length."""
        if len(content) > 10000:
            self.result.add_warning(
                f"Persona definition is very long ({len(content)} chars) - "
                "consider simplifying",
                penalty=5
            )
        elif len(content) < 100:
            self.result.add_warning(
                f"Persona definition is very short ({len(content)} chars)",
                penalty=10
            )


def validate_file(filepath: Path) -> Tuple[str, ValidationResult]:
    """Validate a single persona file."""
    try:
        content = filepath.read_text(encoding='utf-8')
    except Exception as e:
        result = ValidationResult()
        result.add_issue(f"Failed to read file: {e}")
        return str(filepath), result
    
    validator = PersonaValidator()
    result = validator.validate(content)
    return str(filepath), result


def validate_directory(dirpath: Path) -> Dict[str, Dict[str, Any]]:
    """Validate all persona files in a directory."""
    results = {}
    
    # Supported file extensions
    extensions = ['.json', '.yaml', '.yml', '.py', '.txt', '.md']
    
    for ext in extensions:
        for filepath in dirpath.glob(f"**/*{ext}"):
            if filepath.is_file():
                name, result = validate_file(filepath)
                results[name] = result.to_dict()
    
    return results


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Validate AI persona definitions'
    )
    parser.add_argument(
        '--file', '-f',
        type=str,
        help='Path to persona file to validate'
    )
    parser.add_argument(
        '--dir', '-d',
        type=str,
        help='Path to directory containing persona files'
    )
    parser.add_argument(
        '--json', '-j',
        action='store_true',
        help='Output results as JSON'
    )
    parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='Suppress informational output'
    )
    
    args = parser.parse_args()
    
    # Read from stdin if no file or directory specified
    if not args.file and not args.dir:
        content = sys.stdin.read()
        if not content.strip():
            print("No input provided", file=sys.stderr)
            sys.exit(1)
        
        validator = PersonaValidator()
        result = validator.validate(content)
        
        if args.json:
            print(json.dumps(result.to_dict(), indent=2))
        else:
            print_result("stdin", result, quiet=args.quiet)
        
        sys.exit(0 if result.to_dict()["passed"] else 1)
    
    # Validate single file
    if args.file:
        filepath = Path(args.file)
        if not filepath.exists():
            print(f"File not found: {filepath}", file=sys.stderr)
            sys.exit(1)
        
        name, result = validate_file(filepath)
        
        if args.json:
            print(json.dumps({name: result.to_dict()}, indent=2))
        else:
            print_result(name, result, quiet=args.quiet)
        
        sys.exit(0 if result.to_dict()["passed"] else 1)
    
    # Validate directory
    if args.dir:
        dirpath = Path(args.dir)
        if not dirpath.exists():
            print(f"Directory not found: {dirpath}", file=sys.stderr)
            sys.exit(1)
        
        results = validate_directory(dirpath)
        
        if args.json:
            print(json.dumps(results, indent=2))
        else:
            all_passed = True
            for name, result_dict in results.items():
                result = ValidationResult()
                result.score = result_dict["score"]
                result.issues = result_dict["issues"]
                result.warnings = result_dict["warnings"]
                result.info = result_dict["info"]
                print_result(name, result, quiet=args.quiet)
                if not result_dict["passed"]:
                    all_passed = False
                print()
        
        sys.exit(0 if all_passed else 1)


def print_result(name: str, result: ValidationResult, quiet: bool = False):
    """Print validation result to stdout."""
    print(f"{'=' * 60}")
    print(f"Persona: {name}")
    print(f"{'=' * 60}")
    print(f"Score: {result.score}/100 (Grade: {result.get_grade()})")
    print(f"Status: {'PASSED' if result.to_dict()['passed'] else 'FAILED'}")
    print()
    
    if result.issues:
        print("ISSUES:")
        for issue in result.issues:
            print(f"  ❌ {issue}")
        print()
    
    if result.warnings:
        print("WARNINGS:")
        for warning in result.warnings:
            print(f"  ⚠️  {warning}")
        print()
    
    if not quiet and result.info:
        print("INFO:")
        for info in result.info:
            print(f"  ℹ️  {info}")


if __name__ == "__main__":
    main()
