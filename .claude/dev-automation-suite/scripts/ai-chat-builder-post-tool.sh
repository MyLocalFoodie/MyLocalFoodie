#!/usr/bin/env bash
# =============================================================================
# ai-chat-builder-post-tool.sh
# AI Chat Builder Hook: PostToolUse
# Validates persona outputs and applies quality gates after tool execution
# =============================================================================

set -euo pipefail

# -----------------------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(dirname "$(dirname "$(dirname "$SCRIPT_DIR")")")}"
PLUGIN_DIR="${CLAUDE_PLUGIN_ROOT:-$(dirname "$SCRIPT_DIR")}"
REPORTS_DIR="${PROJECT_DIR}/.claude/reports"
LOGS_DIR="${PROJECT_DIR}/.claude/logs"
SESSION_ID="${CLAUDE_SESSION_ID:-$(date +%Y%m%d_%H%M%S)}"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
LOG_FILE="${LOGS_DIR}/ai_chat_post_tool_${SESSION_ID}.log"

# Validation thresholds
MIN_PERSONA_SCORE=70
MIN_RESPONSE_QUALITY=60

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
# Parse hook input
# -----------------------------------------------------------------------------
parse_input() {
    local input="${ARGUMENTS:-}"
    
    if [[ -z "$input" ]]; then
        if read -t 2 -r line; then
            input="$line"
            while read -t 0.1 -r line; do
                input+="$line"
            done
        fi
    fi
    
    echo "$input"
}

# -----------------------------------------------------------------------------
# Extract tool output from input
# -----------------------------------------------------------------------------
extract_tool_output() {
    local json_input="$1"
    
    local output=""
    
    for field in "output" "result" "response" "content" "tool_output"; do
        output=$(echo "$json_input" | grep -o "\"${field}\"[[:space:]]*:[[:space:]]*\"[^\"]*\"" | head -1 | sed 's/.*: *"\([^"]*\)"/\1/' || true)
        if [[ -n "$output" ]]; then
            break
        fi
    done
    
    echo "$output"
}

# -----------------------------------------------------------------------------
# Validate persona output
# -----------------------------------------------------------------------------
validate_persona_output() {
    local output="$1"
    local issues=()
    local warnings=()
    local score=100
    
    # Check for required persona elements if this looks like persona content
    if echo "$output" | grep -qiE "(persona|character|assistant|bot)"; then
        
        # Check for name/identity
        if ! echo "$output" | grep -qiE "(name|identity|called|i am|i'm)"; then
            warnings+=("Persona may lack clear identity/name")
            score=$((score - 10))
        fi
        
        # Check for personality traits
        if ! echo "$output" | grep -qiE "(trait|personality|style|tone|manner|friendly|professional|helpful)"; then
            warnings+=("Persona may lack defined personality traits")
            score=$((score - 10))
        fi
        
        # Check for capabilities/limitations
        if ! echo "$output" | grep -qiE "(can|cannot|able|unable|capable|limit|boundary)"; then
            warnings+=("Persona may lack clear capability boundaries")
            score=$((score - 10))
        fi
        
        # Check for potentially problematic content
        local problematic_patterns=("always right" "never wrong" "all-knowing" "omniscient" "infallible")
        for pattern in "${problematic_patterns[@]}"; do
            if echo "$output" | grep -qi "$pattern"; then
                issues+=("Persona contains overconfident claim: '${pattern}'")
                score=$((score - 15))
            fi
        done
        
        # Check for safety considerations
        if echo "$output" | grep -qiE "(harm|illegal|dangerous|unsafe)" && ! echo "$output" | grep -qiE "(avoid|prevent|refuse|decline)"; then
            warnings+=("Persona mentions sensitive topics without clear safety guidance")
            score=$((score - 10))
        fi
    fi
    
    # General quality checks
    local word_count
    word_count=$(echo "$output" | wc -w)
    
    if [[ $word_count -lt 10 ]]; then
        warnings+=("Output is very brief (${word_count} words)")
        score=$((score - 5))
    fi
    
    # Check for incomplete markers
    if echo "$output" | grep -qE "(TODO|FIXME|XXX|\.\.\.|TBD|\[.*\])"; then
        warnings+=("Output contains incomplete markers")
        score=$((score - 5))
    fi
    
    # Ensure score doesn't go below 0
    [[ $score -lt 0 ]] && score=0
    
    echo "SCORE:$score"
    echo "ISSUE_COUNT:${#issues[@]}"
    echo "WARNING_COUNT:${#warnings[@]}"
    
    for issue in "${issues[@]}"; do
        echo "ISSUE:$issue"
    done
    
    for warning in "${warnings[@]}"; do
        echo "WARNING:$warning"
    done
}

# -----------------------------------------------------------------------------
# Validate response quality
# -----------------------------------------------------------------------------
validate_response_quality() {
    local output="$1"
    local quality_score=100
    local quality_issues=()
    
    # Check for coherence (simple heuristics)
    local sentence_count
    sentence_count=$(echo "$output" | grep -oE "[.!?]" | wc -l)
    
    if [[ $sentence_count -eq 0 ]] && [[ $(echo "$output" | wc -w) -gt 20 ]]; then
        quality_issues+=("Long output without proper sentence structure")
        quality_score=$((quality_score - 15))
    fi
    
    # Check for repetition (simple check)
    local unique_words
    local total_words
    unique_words=$(echo "$output" | tr '[:upper:]' '[:lower:]' | tr -s ' ' '\n' | sort -u | wc -l)
    total_words=$(echo "$output" | wc -w)
    
    if [[ $total_words -gt 20 ]]; then
        local repetition_ratio=$((unique_words * 100 / total_words))
        if [[ $repetition_ratio -lt 40 ]]; then
            quality_issues+=("High repetition detected in output")
            quality_score=$((quality_score - 20))
        fi
    fi
    
    # Check for formatting issues
    if echo "$output" | grep -qE "\\\\n\\\\n\\\\n|   "; then
        quality_issues+=("Output has formatting inconsistencies")
        quality_score=$((quality_score - 5))
    fi
    
    # Check for error-like content
    if echo "$output" | grep -qiE "(error:|exception:|traceback:|failed to)"; then
        quality_issues+=("Output contains error indicators")
        quality_score=$((quality_score - 25))
    fi
    
    [[ $quality_score -lt 0 ]] && quality_score=0
    
    echo "QUALITY_SCORE:$quality_score"
    
    for issue in "${quality_issues[@]}"; do
        echo "QUALITY_ISSUE:$issue"
    done
}

# -----------------------------------------------------------------------------
# Run Python persona validator if available
# -----------------------------------------------------------------------------
run_python_validator() {
    local output="$1"
    local validator_script="${SCRIPT_DIR}/validate_persona.py"
    
    if [[ ! -f "$validator_script" ]]; then
        log "INFO" "Python validator not found, skipping"
        echo "PYTHON_VALIDATION:skipped"
        return
    fi
    
    if ! command -v python3 &>/dev/null && ! command -v python &>/dev/null; then
        log "WARN" "Python not available, skipping validation"
        echo "PYTHON_VALIDATION:no_python"
        return
    fi
    
    local python_cmd
    python_cmd=$(command -v python3 || command -v python)
    
    # Run validator with timeout
    local result
    if result=$(echo "$output" | timeout 10 "$python_cmd" "$validator_script" 2>&1); then
        echo "PYTHON_VALIDATION:$result"
    else
        log "WARN" "Python validation failed or timed out"
        echo "PYTHON_VALIDATION:failed"
    fi
}

# -----------------------------------------------------------------------------
# Generate quality report
# -----------------------------------------------------------------------------
generate_quality_report() {
    local persona_result="$1"
    local response_result="$2"
    local python_result="$3"
    
    local report_file="${REPORTS_DIR}/ai_chat_quality_${SESSION_ID}_$(date +%s).json"
    
    local persona_score
    persona_score=$(echo "$persona_result" | grep "^SCORE:" | cut -d: -f2)
    
    local quality_score
    quality_score=$(echo "$response_result" | grep "^QUALITY_SCORE:" | cut -d: -f2)
    
    # Collect issues and warnings
    local issues_array=()
    local warnings_array=()
    
    while IFS= read -r line; do
        if [[ "$line" == ISSUE:* ]]; then
            issues_array+=("\"${line#ISSUE:}\"")
        elif [[ "$line" == WARNING:* ]]; then
            warnings_array+=("\"${line#WARNING:}\"")
        elif [[ "$line" == QUALITY_ISSUE:* ]]; then
            issues_array+=("\"${line#QUALITY_ISSUE:}\"")
        fi
    done <<< "$persona_result"
    
    while IFS= read -r line; do
        if [[ "$line" == QUALITY_ISSUE:* ]]; then
            issues_array+=("\"${line#QUALITY_ISSUE:}\"")
        fi
    done <<< "$response_result"
    
    local issues_json="[]"
    local warnings_json="[]"
    
    [[ ${#issues_array[@]} -gt 0 ]] && issues_json="[$(IFS=,; echo "${issues_array[*]}")]"
    [[ ${#warnings_array[@]} -gt 0 ]] && warnings_json="[$(IFS=,; echo "${warnings_array[*]}")]"
    
    # Calculate combined score
    local combined_score=$(( (persona_score + quality_score) / 2 ))
    
    cat > "$report_file" << EOF
{
    "report_type": "ai_chat_quality",
    "session_id": "${SESSION_ID}",
    "timestamp": "${TIMESTAMP}",
    "scores": {
        "persona": ${persona_score},
        "quality": ${quality_score},
        "combined": ${combined_score}
    },
    "issues": ${issues_json},
    "warnings": ${warnings_json},
    "python_validation": "$(echo "$python_result" | grep "^PYTHON_VALIDATION:" | cut -d: -f2)"
}
EOF
    
    log "INFO" "Quality report generated: ${report_file}"
    echo "$report_file"
}

# -----------------------------------------------------------------------------
# Main execution
# -----------------------------------------------------------------------------
main() {
    log "INFO" "=========================================="
    log "INFO" "AI Chat Builder Post-Tool Validation"
    log "INFO" "Session: ${SESSION_ID}"
    log "INFO" "=========================================="
    
    # Parse input
    local input
    input=$(parse_input)
    
    if [[ -z "$input" ]]; then
        log "INFO" "No tool output to validate"
        cat << EOF
{
    "decision": "approve",
    "reason": "No output to validate",
    "scores": {"persona": 100, "quality": 100}
}
EOF
        exit 0
    fi
    
    # Extract tool output
    local output
    output=$(extract_tool_output "$input")
    
    if [[ -z "$output" ]]; then
        output="$input"
    fi
    
    log "INFO" "Validating tool output: ${output:0:100}..."
    
    # Validate persona aspects
    local persona_result
    persona_result=$(validate_persona_output "$output")
    
    local persona_score
    persona_score=$(echo "$persona_result" | grep "^SCORE:" | cut -d: -f2)
    
    # Validate response quality
    local response_result
    response_result=$(validate_response_quality "$output")
    
    local quality_score
    quality_score=$(echo "$response_result" | grep "^QUALITY_SCORE:" | cut -d: -f2)
    
    # Run Python validator if available
    local python_result
    python_result=$(run_python_validator "$output")
    
    # Generate quality report
    local report_file
    report_file=$(generate_quality_report "$persona_result" "$response_result" "$python_result")
    
    # Determine decision
    local decision="approve"
    local reason="Output quality validated"
    
    if [[ $persona_score -lt $MIN_PERSONA_SCORE ]]; then
        decision="block"
        reason="Persona validation score (${persona_score}) below threshold (${MIN_PERSONA_SCORE})"
    elif [[ $quality_score -lt $MIN_RESPONSE_QUALITY ]]; then
        decision="block"
        reason="Response quality score (${quality_score}) below threshold (${MIN_RESPONSE_QUALITY})"
    elif [[ $persona_score -lt 80 ]] || [[ $quality_score -lt 80 ]]; then
        reason="Output approved with warnings - review recommended"
    fi
    
    log "INFO" "Validation complete - Persona: ${persona_score}, Quality: ${quality_score}, Decision: ${decision}"
    
    # Build issues/warnings for output
    local issues_array=()
    local warnings_array=()
    
    while IFS= read -r line; do
        if [[ "$line" == ISSUE:* ]]; then
            issues_array+=("\"${line#ISSUE:}\"")
        elif [[ "$line" == WARNING:* ]]; then
            warnings_array+=("\"${line#WARNING:}\"")
        elif [[ "$line" == QUALITY_ISSUE:* ]]; then
            issues_array+=("\"${line#QUALITY_ISSUE:}\"")
        fi
    done <<< "$persona_result"
    
    while IFS= read -r line; do
        if [[ "$line" == QUALITY_ISSUE:* ]]; then
            issues_array+=("\"${line#QUALITY_ISSUE:}\"")
        fi
    done <<< "$response_result"
    
    local issues_json="[]"
    local warnings_json="[]"
    
    [[ ${#issues_array[@]} -gt 0 ]] && issues_json="[$(IFS=,; echo "${issues_array[*]}")]"
    [[ ${#warnings_array[@]} -gt 0 ]] && warnings_json="[$(IFS=,; echo "${warnings_array[*]}")]"
    
    # Output JSON for Claude Code
    cat << EOF
{
    "decision": "${decision}",
    "reason": "${reason}",
    "scores": {
        "persona": ${persona_score},
        "quality": ${quality_score}
    },
    "issues": ${issues_json},
    "warnings": ${warnings_json},
    "report_file": "${report_file}"
}
EOF
    
    exit 0
}

# Run main function
main "$@"
