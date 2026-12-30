#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script to replace print() statements with logger calls in Python files.

This script:
1. Finds all print() statements in .py files
2. Adds logger import if missing
3. Replaces print() with appropriate logger.info/error/debug calls
4. Uses proper string formatting (% style) instead of f-strings in logger

Usage:
    python replace_print_with_logger.py [directory]
"""
import logging
import re
import os
import sys
from pathlib import Path
from typing import List, Tuple


logger = logging.getLogger(__name__)


def has_logger_import(content: str) -> bool:
    """Check if file already has logger import."""
    return bool(re.search(r'logger\s*=\s*logging\.getLogger', content))


def has_logging_import(content: str) -> bool:
    """Check if file imports logging module."""
    return bool(re.search(r'^import logging', content, re.MULTILINE))


def add_logger_import(content: str) -> str:
    """Add logger import to file if missing."""
    if has_logger_import(content):
        return content

    # Check if logging is imported
    if not has_logging_import(content):
        # Add import logging after other imports
        import_match = re.search(r'(^from __future__.*?\n)', content, re.MULTILINE)
        if import_match:
            # Add after __future__ imports
            insert_pos = import_match.end()
            content = content[:insert_pos] + '\nimport logging\n' + content[insert_pos:]
        else:
            # Add at the beginning, after docstring if present
            docstring_match = re.match(r'(""".*?"""|\'\'\'.*?\'\'\')\s*\n', content, re.DOTALL)
            if docstring_match:
                insert_pos = docstring_match.end()
            else:
                # Check for shebang
                shebang_match = re.match(r'#!.*?\n', content)
                if shebang_match:
                    insert_pos = shebang_match.end()
                else:
                    insert_pos = 0
            content = content[:insert_pos] + 'import logging\n' + content[insert_pos:]

    # Add logger instantiation
    # Find where to insert (after imports, before first function/class)
    pattern = r'((?:^(?:from|import)\s+.*?\n)+)'
    match = re.search(pattern, content, re.MULTILINE)
    if match:
        insert_pos = match.end()
        content = content[:insert_pos] + '\nlogger = logging.getLogger(__name__)\n' + content[insert_pos:]

    return content


def convert_print_to_logger(line: str) -> str:
    """Convert a single print() statement to logger call."""
    # Extract the print statement content
    match = re.search(r'print\((.*)\)\s*$', line)
    if not match:
        return line

    args = match.group(1).strip()

    # Determine log level based on content
    level = 'info'
    if any(keyword in args.lower() for keyword in ['error', 'failed', 'exception']):
        level = 'error'
    elif any(keyword in args.lower() for keyword in ['warning', 'warn']):
        level = 'warning'
    elif any(keyword in args.lower() for keyword in ['debug', 'trace']):
        level = 'debug'

    # Convert f-string to % style formatting
    if args.startswith('f"') or args.startswith("f'"):
        # Extract f-string content
        quote_char = args[1]
        fstring_match = re.match(rf'f{quote_char}(.*?){quote_char}', args)
        if fstring_match:
            fstring_content = fstring_match.group(1)

            # Replace {var} with %s and collect variables
            variables = []
            def replace_var(m):
                var_name = m.group(1)
                variables.append(var_name)
                return '%s'

            formatted_str = re.sub(r'\{([^}]+)\}', replace_var, fstring_content)

            if variables:
                var_list = ', '.join(variables)
                new_line = line.replace(
                    match.group(0),
                    f'logger.{level}("{formatted_str}", {var_list})'
                )
                return new_line

    # Handle simple string case
    # Remove outer quotes if present and add them back
    if args.startswith('"') or args.startswith("'"):
        new_line = line.replace(match.group(0), f'logger.{level}({args})')
        return new_line

    # Default: just wrap in logger call
    new_line = line.replace(match.group(0), f'logger.{level}({args})')
    return new_line


def process_file(file_path: Path) -> Tuple[int, List[str]]:
    """
    Process a single Python file.

    Returns:
        Tuple of (number of replacements, list of changes made)
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            original_content = f.read()

        content = original_content
        changes = []

        # Count print statements
        print_count = len(re.findall(r'\bprint\(', content))

        if print_count == 0:
            return 0, []

        # Add logger import if needed
        if not has_logger_import(content):
            content = add_logger_import(content)
            changes.append(f"  Added logger import")

        # Replace print() with logger calls line by line
        lines = content.split('\n')
        new_lines = []
        replacements = 0

        for i, line in enumerate(lines, 1):
            if 'print(' in line and not line.strip().startswith('#'):
                new_line = convert_print_to_logger(line)
                if new_line != line:
                    new_lines.append(new_line)
                    replacements += 1
                    changes.append(f"  Line {i}: {line.strip()[:60]}...")
                else:
                    new_lines.append(line)
            else:
                new_lines.append(line)

        content = '\n'.join(new_lines)

        # Write back if changes were made
        if content != original_content:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)

        return replacements, changes

    except Exception as e:
        logger.error("Error processing %s: %s", file_path, e)
        return 0, []


def main(root_dir: str = None):
    """Main function to process all Python files in directory."""
    if root_dir is None:
        root_dir = 'M:\\app'

    root_path = Path(root_dir)

    if not root_path.exists():
        logger.error("Error: Directory %s does not exist", root_dir)
        return 1

    logger.info("Scanning %s for Python files with print() statements...", root_dir)
    logger.info()

    total_files = 0
    total_replacements = 0

    # Find all .py files
    for py_file in root_path.rglob('*.py'):
        # Skip __pycache__ and .venv
        if '__pycache__' in str(py_file) or '.venv' in str(py_file):
            continue

        replacements, changes = process_file(py_file)

        if replacements > 0:
            total_files += 1
            total_replacements += replacements
            rel_path = py_file.relative_to(root_path)
            logger.info("[OK] %s", rel_path)
            logger.info("  Replaced %s print() statement(s)", replacements)
            if changes:
                for change in changes[:5]:  # Show first 5 changes
                    logger.info(change)
                if len(changes) > 5:
                    logger.info("  ... and %s more", len(changes) - 5)
            logger.info()

    logger.info("="*60)
    logger.info(f"Summary:")
    logger.info("  Files modified: %s", total_files)
    logger.info("  Total replacements: %s", total_replacements)
    logger.info("="*60)

    return 0


if __name__ == '__main__':
    root_dir = sys.argv[1] if len(sys.argv) > 1 else 'M:\\app'
    sys.exit(main(root_dir))
