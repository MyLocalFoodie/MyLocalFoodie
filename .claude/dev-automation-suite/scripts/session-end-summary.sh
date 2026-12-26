#!/usr/bin/env bash
# =============================================================================
# session-end-summary.sh
# Session lifecycle hook: SessionEnd
# Generates session summary, metrics, and cleanup operations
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
SESSION_ID="${CLAUDE_SESSION_ID:-unknown}"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
LOG_FILE="${LOGS_DIR}/session_${SESSION_ID}.log"
SUMMARY_FILE="${REPORTS_DIR}/session_summary_${SESSION_ID}.json"

# -----------------------------------------------------------------------------
# Ensure directories exist
# -----------------------------------------------------------------------------
mkdir -p "$REPORTS_DIR" "$LOGS_DIR"

# -----------------------------------------------------------------------------
# Logging function
# -----------------------------------------------------------------------------
log() {
    local level="$1"
    shift
    local message="$*"
    local log_entry="[${TIMESTAMP}] [${level}] ${message}"
    echo "$log_entry" >> "$LOG_FILE"
}

# -----------------------------------------------------------------------------
# Collect session metrics
# -----------------------------------------------------------------------------
collect_metrics() {
    local metrics_json=""
    
    # Count files modified in session (approximation based on recent changes)
    local modified_count=0
    if [[ -d "$PROJECT_DIR/.git" ]]; then
        modified_count=$(git -C "$PROJECT_DIR" status --short 2>/dev/null | wc -l || echo 0)
    fi
    
    # Count log entries for this session
    local log_count=0
    if [[ -f "$LOG_FILE" ]]; then
        log_count=$(grep -c "^\[" "$LOG_FILE" 2>/dev/null || echo 0)
    fi
    
    # Check for any reports generated
    local report_count=0
    if [[ -d "$REPORTS_DIR" ]]; then
        report_count=$(find "$REPORTS_DIR" -name "*${SESSION_ID}*.json" -type f 2>/dev/null | wc -l)
    fi
    
    metrics_json=$(cat << EOF
{
    "files_modified": ${modified_count},
    "log_entries": ${log_count},
    "reports_generated": ${report_count},
    "session_duration_estimate": "calculated_from_timestamps"
}
EOF
)
    
    echo "$metrics_json"
}

# -----------------------------------------------------------------------------
# Generate accomplishments summary
# -----------------------------------------------------------------------------
generate_accomplishments() {
    local accomplishments='[]'
    
    # Check for common markers of work completion
    local patterns=(
        "Implemented"
        "Created"
        "Fixed"
        "Updated"
        "Deployed"
        "Tested"
    )
    
    # Build accomplishments from log file
    if [[ -f "$LOG_FILE" ]]; then
        local items=()
        for pattern in "${patterns[@]}"; do
            while IFS= read -r line; do
                if [[ -n "$line" ]]; then
                    items+=("\"$(echo "$line" | sed 's/"/\\"/g')\"")
                fi
            done < <(grep -i "$pattern" "$LOG_FILE" 2>/dev/null | head -5 || true)
        done
        
        if [[ ${#items[@]} -gt 0 ]]; then
            accomplishments="[$(IFS=,; echo "${items[*]}")]"
        fi
    fi
    
    echo "$accomplishments"
}

# -----------------------------------------------------------------------------
# Detect pending work
# -----------------------------------------------------------------------------
detect_pending_work() {
    local pending_items='[]'
    
    # Look for TODO markers in modified files
    if [[ -d "$PROJECT_DIR" ]]; then
        local todos=()
        while IFS= read -r todo; do
            if [[ -n "$todo" ]]; then
                todos+=("\"$(echo "$todo" | sed 's/"/\\"/g')\"")
            fi
        done < <(grep -r "TODO\|FIXME\|XXX" "$PROJECT_DIR" 2>/dev/null | head -10 || true)
        
        if [[ ${#todos[@]} -gt 0 ]]; then
            pending_items="[$(IFS=,; echo "${todos[*]}")]"
        fi
    fi
    
    echo "$pending_items"
}

# -----------------------------------------------------------------------------
# Perform cleanup
# -----------------------------------------------------------------------------
perform_cleanup() {
    log "INFO" "Performing session cleanup..."
    
    # Archive old logs (keep last 30 days)
    if [[ -d "$LOGS_DIR" ]]; then
        find "$LOGS_DIR" -name "*.log" -mtime +30 -delete 2>/dev/null || true
        log "INFO" "Cleaned old log files"
    fi
    
    # Archive old reports (keep last 60 days)
    if [[ -d "$REPORTS_DIR" ]]; then
        find "$REPORTS_DIR" -name "*.json" -mtime +60 -delete 2>/dev/null || true
        log "INFO" "Cleaned old report files"
    fi
    
    # Clean old context snapshots (keep last 14 days)
    if [[ -d "$CONTEXT_DIR" ]]; then
        find "$CONTEXT_DIR" -name "*.json" -mtime +14 -delete 2>/dev/null || true
        log "INFO" "Cleaned old context snapshots"
    fi
}

# -----------------------------------------------------------------------------
# Generate final summary
# -----------------------------------------------------------------------------
generate_summary() {
    log "INFO" "Generating session summary..."
    
    local metrics
    metrics=$(collect_metrics)
    
    local accomplishments
    accomplishments=$(generate_accomplishments)
    
    local pending
    pending=$(detect_pending_work)
    
    cat > "$SUMMARY_FILE" << EOF
{
    "session_id": "${SESSION_ID}",
    "ended_at": "${TIMESTAMP}",
    "project_dir": "${PROJECT_DIR}",
    "metrics": ${metrics},
    "accomplishments": ${accomplishments},
    "pending_work": ${pending},
    "cleanup_performed": true
}
EOF
    
    log "INFO" "Session summary generated: ${SUMMARY_FILE}"
}

# -----------------------------------------------------------------------------
# Main execution
# -----------------------------------------------------------------------------
main() {
    log "INFO" "=========================================="
    log "INFO" "Session End: ${SESSION_ID}"
    log "INFO" "Project: ${PROJECT_DIR}"
    log "INFO" "=========================================="
    
    # Generate summary
    generate_summary
    
    # Perform cleanup
    perform_cleanup
    
    log "INFO" "Session end processing complete"
    
    # Output JSON for Claude Code
    cat << EOF
{
    "status": "success",
    "session_id": "${SESSION_ID}",
    "message": "Session ended successfully",
    "summary_file": "${SUMMARY_FILE}",
    "log_file": "${LOG_FILE}"
}
EOF
    
    exit 0
}

# Run main function
main "$@"
