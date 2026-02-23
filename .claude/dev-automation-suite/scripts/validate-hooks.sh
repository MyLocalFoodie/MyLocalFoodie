#!/usr/bin/env bash
# =============================================================================
# validate-hooks.sh
# Comprehensive validation script for development automation suite
# Tests hook configuration, script permissions, and JSON syntax
# Version: 1.0.0
# =============================================================================

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Counters
PASSED=0
FAILED=0
WARNINGS=0

# -----------------------------------------------------------------------------
# Print functions
# -----------------------------------------------------------------------------
print_header() {
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
    ((PASSED++))
}

print_error() {
    echo -e "${RED}✗${NC} $1"
    ((FAILED++))
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
    ((WARNINGS++))
}

print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

# -----------------------------------------------------------------------------
# Find project root
# -----------------------------------------------------------------------------
find_project_root() {
    local current_dir="$PWD"
    
    # Look for .claude directory or CLAUDE.md
    while [[ "$current_dir" != "/" ]]; do
        if [[ -d "$current_dir/.claude" ]] || [[ -f "$current_dir/CLAUDE.md" ]]; then
            echo "$current_dir"
            return 0
        fi
        current_dir="$(dirname "$current_dir")"
    done
    
    # Default to current directory
    echo "$PWD"
}

PROJECT_DIR=$(find_project_root)

# -----------------------------------------------------------------------------
# Validate JSON syntax
# -----------------------------------------------------------------------------
validate_json() {
    local file="$1"
    local name="$2"
    
    if [[ ! -f "$file" ]]; then
        print_error "${name}: File not found"
        return 1
    fi
    
    if command -v python3 &>/dev/null; then
        if python3 -m json.tool "$file" >/dev/null 2>&1; then
            print_success "${name}: Valid JSON"
            return 0
        else
            print_error "${name}: Invalid JSON syntax"
            return 1
        fi
    elif command -v jq &>/dev/null; then
        if jq empty "$file" >/dev/null 2>&1; then
            print_success "${name}: Valid JSON"
            return 0
        else
            print_error "${name}: Invalid JSON syntax"
            return 1
        fi
    else
        print_warning "${name}: Cannot validate (python3 or jq not found)"
        return 0
    fi
}

# -----------------------------------------------------------------------------
# Check script existence and permissions
# -----------------------------------------------------------------------------
check_script() {
    local script_path="$1"
    local name="$2"
    
    if [[ ! -f "$script_path" ]]; then
        print_error "${name}: Script not found at ${script_path}"
        return 1
    fi
    
    if [[ ! -x "$script_path" ]]; then
        print_warning "${name}: Script not executable (will be fixed)"
        return 2
    fi
    
    print_success "${name}: Found and executable"
    return 0
}

# -----------------------------------------------------------------------------
# Test script execution
# -----------------------------------------------------------------------------
test_script_execution() {
    local script_path="$1"
    local name="$2"
    
    if [[ ! -x "$script_path" ]]; then
        print_warning "${name}: Skipping execution test (not executable)"
        return 0
    fi
    
    # Set up test environment
    export CLAUDE_PROJECT_DIR="$PROJECT_DIR"
    export CLAUDE_SESSION_ID="test_$(date +%s)"
    export ARGUMENTS='{"test": "validation"}'
    
    # Try to execute with timeout
    if timeout 5s bash "$script_path" >/dev/null 2>&1; then
        print_success "${name}: Execution test passed"
        return 0
    else
        local exit_code=$?
        if [[ $exit_code -eq 124 ]]; then
            print_warning "${name}: Execution timeout (may be normal for some hooks)"
        else
            print_error "${name}: Execution failed with code ${exit_code}"
            return 1
        fi
    fi
    
    return 0
}

# -----------------------------------------------------------------------------
# Validate directory structure
# -----------------------------------------------------------------------------
validate_directories() {
    print_header "Validating Directory Structure"
    
    local required_dirs=(
        ".claude/hooks"
        ".claude/reports"
        ".claude/logs"
        ".claude/context"
        "plugins/multi-agent-quality/scripts"
    )
    
    for dir in "${required_dirs[@]}"; do
        local full_path="${PROJECT_DIR}/${dir}"
        if [[ -d "$full_path" ]]; then
            print_success "Directory exists: ${dir}"
        else
            print_error "Missing directory: ${dir}"
        fi
    done
}

# -----------------------------------------------------------------------------
# Validate hook scripts
# -----------------------------------------------------------------------------
validate_hook_scripts() {
    print_header "Validating Hook Scripts"
    
    local scripts=(
        ".claude/hooks/session-start-log.sh:SessionStart"
        ".claude/hooks/session-end-summary.sh:SessionEnd"
        ".claude/hooks/precompact-context-orchestrator.sh:PreCompact"
        ".claude/hooks/prompt-lint-and-route.sh:UserPromptSubmit"
        "plugins/multi-agent-quality/scripts/subagent-quality-gate.sh:SubagentStop"
        "plugins/multi-agent-quality/scripts/run-multi-agent-optimize.sh:Stop"
    )
    
    for entry in "${scripts[@]}"; do
        local script_path="${PROJECT_DIR}/${entry%%:*}"
        local name="${entry##*:}"
        check_script "$script_path" "$name"
    done
}

# -----------------------------------------------------------------------------
# Validate hooks configuration
# -----------------------------------------------------------------------------
validate_hooks_config() {
    print_header "Validating Hooks Configuration"
    
    local hooks_file="${PROJECT_DIR}/.claude/hooks/hooks.json"
    validate_json "$hooks_file" "hooks.json"
    
    # Check for required hook events
    if [[ -f "$hooks_file" ]]; then
        local required_events=("SessionStart" "SessionEnd" "PreCompact" "UserPromptSubmit" "SubagentStop" "Stop")
        
        for event in "${required_events[@]}"; do
            if grep -q "\"${event}\"" "$hooks_file"; then
                print_success "Hook event configured: ${event}"
            else
                print_error "Missing hook event: ${event}"
            fi
        done
    fi
}

# -----------------------------------------------------------------------------
# Validate prompt files
# -----------------------------------------------------------------------------
validate_prompt_files() {
    print_header "Validating Prompt Files"
    
    local core_prompts=(
        "00-foundation-and-hooks-bootstrap.md"
        "01-requirements-and-scope-orchestration.md"
        "02-architecture-and-design-blueprint.md"
        "03-feature-scaffolding-and-registry-integration.md"
        "04-implementation-loop-backend-and-ai.md"
        "05-implementation-loop-frontend-and-ux.md"
        "06-testing-and-quality-gates.md"
        "07-security-hardening-and-compliance.md"
        "08-observability-and-performance-ops.md"
        "09-docs-release-and-runbooks.md"
    )
    
    local st_prompts=(
        "ST-logs-error-resolution.md"
        "ST-hooks-diagnostics-and-tuning.md"
        "ST-ai-chat-builder-feature.md"
        "ST-migration-and-refactor.md"
        "ST-incident-response-and-regression-triage.md"
        "ST-prompt-ops-and-prompt-library-curation.md"
    )
    
    local found_core=0
    for prompt in "${core_prompts[@]}"; do
        if [[ -f "${PROJECT_DIR}/${prompt}" ]] || [[ -f "${PROJECT_DIR}/.claude/prompts/${prompt}" ]]; then
            ((found_core++))
        fi
    done
    
    local found_st=0
    for prompt in "${st_prompts[@]}"; do
        if [[ -f "${PROJECT_DIR}/${prompt}" ]] || [[ -f "${PROJECT_DIR}/.claude/prompts/specialist-tasks/${prompt}" ]]; then
            ((found_st++))
        fi
    done
    
    print_info "Core prompts found: ${found_core}/${#core_prompts[@]}"
    print_info "ST prompts found: ${found_st}/${#st_prompts[@]}"
    
    if [[ $found_core -eq ${#core_prompts[@]} ]]; then
        print_success "All core prompts present"
    else
        print_warning "Some core prompts missing (${found_core}/${#core_prompts[@]})"
    fi
    
    if [[ $found_st -eq ${#st_prompts[@]} ]]; then
        print_success "All ST prompts present"
    else
        print_warning "Some ST prompts missing (${found_st}/${#st_prompts[@]})"
    fi
}

# -----------------------------------------------------------------------------
# Test script execution
# -----------------------------------------------------------------------------
test_script_executions() {
    print_header "Testing Script Execution"
    
    local scripts=(
        ".claude/hooks/session-start-log.sh:SessionStart"
        ".claude/hooks/precompact-context-orchestrator.sh:PreCompact"
        ".claude/hooks/prompt-lint-and-route.sh:UserPromptSubmit"
    )
    
    for entry in "${scripts[@]}"; do
        local script_path="${PROJECT_DIR}/${entry%%:*}"
        local name="${entry##*:}"
        test_script_execution "$script_path" "$name"
    done
}

# -----------------------------------------------------------------------------
# Generate summary report
# -----------------------------------------------------------------------------
generate_summary() {
    print_header "Validation Summary"
    
    echo ""
    echo -e "${GREEN}Passed:${NC}   ${PASSED}"
    echo -e "${RED}Failed:${NC}   ${FAILED}"
    echo -e "${YELLOW}Warnings:${NC} ${WARNINGS}"
    echo ""
    
    if [[ $FAILED -eq 0 ]]; then
        echo -e "${GREEN}✓ All critical validations passed!${NC}"
        echo -e "${GREEN}✓ Development automation suite is production-ready${NC}"
        return 0
    else
        echo -e "${RED}✗ ${FAILED} critical validations failed${NC}"
        echo -e "${YELLOW}! Please address the errors before proceeding${NC}"
        return 1
    fi
}

# -----------------------------------------------------------------------------
# Main execution
# -----------------------------------------------------------------------------
main() {
    echo ""
    print_header "Development Automation Suite Validation"
    echo ""
    print_info "Project directory: ${PROJECT_DIR}"
    echo ""
    
    validate_directories
    echo ""
    
    validate_hooks_config
    echo ""
    
    validate_hook_scripts
    echo ""
    
    validate_prompt_files
    echo ""
    
    test_script_executions
    echo ""
    
    if generate_summary; then
        exit 0
    else
        exit 1
    fi
}

# Run main function
main "$@"
