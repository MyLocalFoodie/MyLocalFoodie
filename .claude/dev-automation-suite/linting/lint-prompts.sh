#!/bin/bash
# Markdown Linting Script for Prompt Suite
# Version: 1.0.0
# Date: 2025-12-04

echo "🔍 MyLocalFoodie Prompt Suite - Markdown Linter"
echo "================================================"
echo ""

# Check if markdownlint is installed
if ! command -v markdownlint &> /dev/null; then
    echo "⚠️  markdownlint-cli not found"
    echo ""
    echo "Install it with one of:"
    echo "  npm install -g markdownlint-cli"
    echo "  yarn global add markdownlint-cli"
    echo "  brew install markdownlint-cli  (macOS)"
    echo ""
    exit 1
fi

# Get the directory of this script
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Change to prompts directory
cd "$SCRIPT_DIR" || exit 1

echo "📂 Directory: $SCRIPT_DIR"
echo ""

# Count markdown files
MD_COUNT=$(find . -maxdepth 1 -name "*.md" -type f | wc -l)
echo "📄 Found $MD_COUNT markdown files"
echo ""

# Run markdownlint
echo "🔍 Running markdownlint..."
echo ""

if [ -f ".markdownlint.json" ]; then
    markdownlint *.md -c .markdownlint.json
else
    echo "⚠️  .markdownlint.json not found, using defaults"
    markdownlint *.md
fi

LINT_RESULT=$?

echo ""
echo "================================================"

if [ $LINT_RESULT -eq 0 ]; then
    echo "✅ SUCCESS: All markdown files pass linting"
    echo ""
    echo "Files checked:"
    ls -1 *.md | sed 's/^/  ✓ /'
    exit 0
else
    echo "❌ FAILURE: Markdown linting issues found"
    echo ""
    echo "To auto-fix issues, run:"
    echo "  markdownlint --fix *.md"
    echo ""
    exit 1
fi
