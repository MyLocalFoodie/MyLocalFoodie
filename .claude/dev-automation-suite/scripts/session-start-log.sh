#!/usr/bin/env bash
# =============================================================================
# session-start-log.sh
# Session lifecycle hook: SessionStart
# Logs session initialization and validates environment prerequisites
# Version: 1.0.0
# =============================================================================

set -euo pipefail

# -----------------------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(cd "$SCRIPT_DIR/../.." && pwd)}"
REPORTS_DIR="${PROJECT_DIR}/.claude/reports"
LOGS_DIR="${PROJECT_DIR}/.claude/logs"
CONTEXT_DIR="${PROJECT_DIR}/.claude/context"
SESSION_ID="${CLAUDE_SESSION_ID:-$(date +%Y%m%d_%H%M%S)_$$}"
LOG_FILE="${LOGS_DIR}/session_${SESSION_ID}.log"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

# -----------------------------------------------------------------------------
# Ensure directories exist
# -----------------------------------------------------------------------------
mkdir -p "$REPORTS_DIR" "$LOGS_DIR" "$CONTEXT_DIR"

# -----------------------------------------------------------------------------
# Logging function
# -----------------------------------------------------------------------------
log() {
    local level="$1"
    shift
    local message="$*"
    local log_entry="[${TIMESTAMP}] [${level}] ${message}"
    echo "$log_entry" >> "$LOG_FILE"
    if [[ "$level" == "ERROR" ]]; then
        echo "$log_entry" >&2
    fi
}

# -----------------------------------------------------------------------------
# Environment validation
# -----------------------------------------------------------------------------
validate_environment() {
    local issues=()
    local warnings=()
    
    log "INFO" "Validating environment..."
    
    # Check PROJECT_DIR is accessible
    if [[ ! -d "$PROJECT_DIR" ]]; then
        issues+=("PROJECT_DIR does not exist: ${PROJECT_DIR}")
    fi
    
    # Check for required documentation
    local required_docs=("CLAUDE.md")
    for doc in "${required_docs[@]}"; do
        if [[ ! -f "${PROJECT_DIR}/${doc}" ]]; then
            warnings+=("Missing recommended doc: ${doc}")
        fi
    done
    
    # Check for optional but useful documentation
    local optional_docs=(
        "docs/architecture.md"
        "docs/usage.md"
        "docs/agents.md"
        "docs/plugins.md"
        "docs/commands.md"
    )
    
    local found_docs=0
    for doc in "${optional_docs[@]}"; do
        if [[ -f "${PROJECT_DIR}/${doc}" ]]; then
            ((found_docs++))
        fi
    done
    
    log "INFO" "Documentation coverage: ${found_docs}/${#optional_docs[@]} optional docs present"
    
    # Check hooks configuration
    if [[ -f "${PROJECT_DIR}/.claude/hooks/hooks.json" ]]; then
        log "INFO" "Found project hooks configuration"
    elif [[ -f "${PROJECT_DIR}/settings.local.json" ]]; then
        log "INFO" "Found settings.local.json with potential hooks config"
    else
        log "INFO" "No explicit hooks.json found (using defaults)"
    fi
    
    # Check plugin directories
    if [[ -d "${PROJECT_DIR}/plugins" ]]; then
        local plugin_count=$(find "${PROJECT_DIR}/plugins" -maxdepth 1 -type d 2>/dev/null | wc -l)
        log "INFO" "Plugins directory found with approximately $((plugin_count - 1)) plugins"
    fi
    
    # Return validation status
    if [[ ${#issues[@]} -gt 0 ]]; then
        log "ERROR" "Environment validation failed with ${#issues[@]} critical issues"
        for issue in "${issues[@]}"; do
            log "ERROR" "  - ${issue}"
        done
        return 1
    fi
    
    if [[ ${#warnings[@]} -gt 0 ]]; then
        log "WARN" "Environment validation passed with ${#warnings[@]} warnings"
        for warning in "${warnings[@]}"; do
            log "WARN" "  - ${warning}"
        done
    else
        log "INFO" "Environment validation passed successfully"
    fi
    
    return 0
}

# -----------------------------------------------------------------------------
# Generate session report
# -----------------------------------------------------------------------------
generate_session_report() {
    local report_file="${REPORTS_DIR}/session_start_${SESSION_ID}.json"
    
    cat > "$report_file" << EOF
{
    "session_id": "${SESSION_ID}",
    "started_at": "${TIMESTAMP}",
    "project_dir": "${PROJECT_DIR}",
    "environment": {
        "shell": "${SHELL:-unknown}",
        "user": "${USER:-unknown}",
        "hostname": "$(hostname 2>/dev/null || echo 'unknown')",
        "pwd": "$(pwd)"
    },
    "capabilities": {
        "python": $(command -v python3 &>/dev/null && echo "true" || echo "false"),
        "node": $(command -v node &>/dev/null && echo "true" || echo "false"),
        "git": $(command -v git &>/dev/null && echo "true" || echo "false"),
        "docker": $(command -v docker &>/dev/null && echo "true" || echo "false")
    },
    "hooks_status": "initialized",
    "directories": {
        "reports": "${REPORTS_DIR}",
        "logs": "${LOGS_DIR}",
        "context": "${CONTEXT_DIR}"
    }
}
EOF
    
    log "INFO" "Session report generated: ${report_file}"
}

# -----------------------------------------------------------------------------
# Main execution
# -----------------------------------------------------------------------------
main() {
    log "INFO" "=========================================="
    log "INFO" "Session Start: ${SESSION_ID}"
    log "INFO" "Project: ${PROJECT_DIR}"
    log "INFO" "=========================================="
    
    # Validate environment
    if validate_environment; then
        generate_session_report
        log "INFO" "Session initialization complete"
        
        # Output JSON for Claude Code
        cat << EOF
{
    "status": "success",
    "session_id": "${SESSION_ID}",
    "message": "Session initialized successfully",
    "log_file": "${LOG_FILE}",
    "project_dir": "${PROJECT_DIR}"
}
EOF
        exit 0
    else
        log "ERROR" "Session initialization failed"
        
        cat << EOF
{
    "status": "error",
    "session_id": "${SESSION_ID}",
    "message": "Session initialization encountered critical issues",
    "log_file": "${LOG_FILE}"
}
EOF
        exit 1
    fi
}

# Run main function
main "$@"
