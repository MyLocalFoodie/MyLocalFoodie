#!/usr/bin/env bash
# =============================================================================
# precompact-context-orchestrator.sh
# Context lifecycle hook: PreCompact
# Orchestrates context summarization and preservation before compaction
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
SESSION_ID="${CLAUDE_SESSION_ID:-$(date +%Y%m%d_%H%M%S)}"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
LOG_FILE="${LOGS_DIR}/precompact_${SESSION_ID}.log"
CONTEXT_SNAPSHOT="${CONTEXT_DIR}/snapshot_${SESSION_ID}.json"

# Maximum files to analyze
MAX_FILES=50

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
}

# -----------------------------------------------------------------------------
# Parse hook input (JSON from stdin or $ARGUMENTS)
# -----------------------------------------------------------------------------
parse_input() {
    local input=""
    
    # Try to read from ARGUMENTS environment variable first
    if [[ -n "${ARGUMENTS:-}" ]]; then
        input="$ARGUMENTS"
    else
        # Try to read from stdin with timeout
        if read -t 1 -r line 2>/dev/null; then
            input="$line"
            while read -t 0.1 -r line 2>/dev/null; do
                input+="$line"
            done
        fi
    fi
    
    echo "$input"
}

# -----------------------------------------------------------------------------
# Identify critical files for preservation
# -----------------------------------------------------------------------------
identify_critical_files() {
    local critical_files='[]'
    local files=()
    
    # Core configuration files
    local config_patterns=(
        "CLAUDE.md"
        "settings.local.json"
        ".claude/hooks/hooks.json"
        "pyproject.toml"
        "package.json"
        "requirements.txt"
    )
    
    for pattern in "${config_patterns[@]}"; do
        if [[ -f "${PROJECT_DIR}/${pattern}" ]]; then
            files+=("\"${pattern}\"")
        fi
    done
    
    # Documentation files
    while IFS= read -r doc; do
        files+=("\"$(echo "$doc" | sed "s|${PROJECT_DIR}/||")\"")
    done < <(find "$PROJECT_DIR/docs" -name "*.md" -type f 2>/dev/null | head -10 || true)
    
    if [[ ${#files[@]} -gt 0 ]]; then
        critical_files="[$(IFS=,; echo "${files[*]}")]"
    fi
    
    echo "$critical_files"
}

# -----------------------------------------------------------------------------
# Generate summary recommendations
# -----------------------------------------------------------------------------
generate_summary_recommendations() {
    local recommendations='[]'
    local items=(
        "\"Preserve: Architecture patterns and design decisions\""
        "\"Preserve: API contracts and interface definitions\""
        "\"Preserve: Critical TODOs and pending work markers\""
        "\"Summarize: Implementation details into high-level descriptions\""
        "\"Summarize: Verbose comments into concise notes\""
        "\"Keep: Error handling patterns and edge cases\""
        "\"Keep: Security considerations and validations\""
        "\"Drop: Redundant imports and unused code snippets\""
        "\"Drop: Overly verbose logging statements\""
    )
    
    recommendations="[$(IFS=,; echo "${items[*]}")]"
    echo "$recommendations"
}

# -----------------------------------------------------------------------------
# Create context snapshot
# -----------------------------------------------------------------------------
create_context_snapshot() {
    log "INFO" "Creating context snapshot for session ${SESSION_ID}..."
    
    local critical_files
    critical_files=$(identify_critical_files)
    
    local recommendations
    recommendations=$(generate_summary_recommendations)
    
    # Estimate token usage from recent files
    local total_size=0
    local file_count=0
    
    while IFS= read -r file; do
        if [[ -f "$file" ]]; then
            local size
            size=$(wc -c < "$file" 2>/dev/null || echo 0)
            total_size=$((total_size + size))
            ((file_count++))
        fi
    done < <(find "$PROJECT_DIR" -type f \( -name "*.py" -o -name "*.js" -o -name "*.ts" -o -name "*.md" -o -name "*.json" \) -size -100k 2>/dev/null | head -${MAX_FILES})
    
    # Rough token estimate: ~4 chars per token
    local estimated_tokens=$((total_size / 4))
    
    log "INFO" "Analyzed ${file_count} files, total size: ${total_size} bytes"
    log "INFO" "Estimated tokens: ${estimated_tokens}"
    
    cat > "$CONTEXT_SNAPSHOT" << EOF
{
    "snapshot_id": "${SESSION_ID}",
    "created_at": "${TIMESTAMP}",
    "project_dir": "${PROJECT_DIR}",
    "critical_files": ${critical_files},
    "recommendations": ${recommendations},
    "analysis": {
        "files_analyzed": ${file_count},
        "total_bytes": ${total_size},
        "estimated_tokens": ${estimated_tokens}
    },
    "compaction_strategy": {
        "preserve_structure": true,
        "summarize_implementations": true,
        "keep_interfaces": true,
        "drop_comments": false,
        "preserve_todos": true,
        "consolidate_patterns": true
    }
}
EOF
    
    log "INFO" "Context snapshot created: ${CONTEXT_SNAPSHOT}"
}

# -----------------------------------------------------------------------------
# Main execution
# -----------------------------------------------------------------------------
main() {
    log "INFO" "=========================================="
    log "INFO" "PreCompact Context Orchestration"
    log "INFO" "Session: ${SESSION_ID}"
    log "INFO" "=========================================="
    
    # Parse any input from the hook
    local input
    input=$(parse_input)
    if [[ -n "$input" ]]; then
        log "INFO" "Received hook input: ${input:0:200}..."
    fi
    
    # Create context snapshot
    create_context_snapshot
    
    log "INFO" "Context orchestration complete"
    
    # Output JSON for Claude Code
    cat << EOF
{
    "status": "success",
    "session_id": "${SESSION_ID}",
    "message": "Context prepared for compaction",
    "snapshot_file": "${CONTEXT_SNAPSHOT}",
    "recommendations": $(generate_summary_recommendations)
}
EOF
    
    exit 0
}

# Run main function
main "$@"
