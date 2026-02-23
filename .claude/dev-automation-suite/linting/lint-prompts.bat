@echo off
REM Markdown Linting Script for Prompt Suite (Windows)
REM Version: 1.0.0
REM Date: 2025-12-04

echo.
echo ================================================================
echo MyLocalFoodie Prompt Suite - Markdown Linter (Windows)
echo ================================================================
echo.

REM Check if markdownlint is installed
where markdownlint >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo WARNING: markdownlint-cli not found
    echo.
    echo Install it with:
    echo   npm install -g markdownlint-cli
    echo.
    exit /b 1
)

REM Change to the directory of this script
cd /d "%~dp0"

echo Directory: %CD%
echo.

REM Count markdown files
set MD_COUNT=0
for %%F in (*.md) do set /a MD_COUNT+=1

echo Found %MD_COUNT% markdown files
echo.

REM Run markdownlint
echo Running markdownlint...
echo.

if exist ".markdownlint.json" (
    markdownlint *.md -c .markdownlint.json
) else (
    echo WARNING: .markdownlint.json not found, using defaults
    markdownlint *.md
)

set LINT_RESULT=%ERRORLEVEL%

echo.
echo ================================================================

if %LINT_RESULT% EQU 0 (
    echo SUCCESS: All markdown files pass linting
    echo.
    echo Files checked:
    for %%F in (*.md) do echo   ✓ %%F
    exit /b 0
) else (
    echo FAILURE: Markdown linting issues found
    echo.
    echo To auto-fix issues, run:
    echo   markdownlint --fix *.md
    echo.
    exit /b 1
)
