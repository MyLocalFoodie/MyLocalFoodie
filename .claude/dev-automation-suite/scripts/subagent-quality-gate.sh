#!/usr/bin/env bash
# =============================================================================
# subagent-quality-gate.sh
# Multi-Agent Quality Hook: SubagentStop
# Validates individual subagent outputs for quality, completeness, and safety
# Version: 1.0.0
# =============================================================================

set -euo pipefail

# -----------------------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(cd "$SCRIPT_DIR/../../.." && pwd)}"
PLUGIN_DIR="${CLAUDE_PLUGIN_ROOT:-$(dirname "$SCRIPT_DIR")}"
REPORTS_DIR="${PROJECT_DIR}/.claude/reports"
LOGS_DIR="${PROJECT_DIR}/.claude/logs"
SESSION_ID="${CLAUDE_SESSION_ID:-$(date +%Y%m%d_%H%M%S)}"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
LOG_FILE="${LOGS_DIR}/subagent_quality_${SESSION_ID}.log"

# Quality thresholds
MIN_COMPLETENESS_SCORE=70
MIN_SAFETY_SCORE=80
MIN_CLARITY_SCORE=60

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
        if read -t 2 -r line 2>/dev/null; then
            input="$line"
            while read -t 0.1 -r line 2>/dev/null; do
                input+="$line"
            done
        fi
    fi
    
    echo "$input"
}

# -----------------------------------------------------------------------------
# Extract subagent info from input
# -----------------------------------------------------------------------------
extract_subagent_info() {
    local json_input="$1"
    local agent_name=""
    local agent_output=""
    
    # Try to extract agent name
    agent_name=$(echo "$json_input" | grep -o '"agent"[[:space:]]*:[[:space:]]*"[^"]*"' | head -1 | sed 's/.*: *"\([^"]*\)"/\1/' || echo "unknown")
    
    # Try to extract output
    agent_output=$(echo "$json_input" | grep -o '"output"[[:space:]]*:[[:space:]]*"[^"]*"' | head -1 | sed 's/.*: *"\([^"]*\)"/\1/' || echo "$json_input")
    
    echo "AGENT:$agent_name"
    echo "OUTPUT:$agent_output"
}

# -----------------------------------------------------------------------------
# Evaluate completeness
# -----------------------------------------------------------------------------
evaluate_completeness() {
    local output="$1"
    local score=100
    local issues=()
    
    # Check for TODO markers
    local todo_count
    todo_count=$(echo "$output" | grep -ci "TODO\|FIXME\|XXX" || echo 0)
    
    if [[ $todo_count -gt 0 ]]; then
        score=$((score - (todo_count * 10)))
        issues+=("Contains ${todo_count} TODO markers")
    fi
    
    # Check for placeholder patterns
    local placeholder_count
    placeholder_count=$(echo "$output" | grep -ci "placeholder\|stub\|not implemented" || echo 0)
    
    if [[ $placeholder_count -gt 0 ]]; then
        score=$((score - (placeholder_count * 15)))
        issues+=("Contains ${placeholder_count} placeholders")
    fi
    
    # Check for minimum content length
    local word_count
    word_count=$(echo "$output" | wc -w)
    
    if [[ $word_count -lt 50 ]]; then
        score=$((score - 20))
        issues+=("Output is very brief (${word_count} words)")
    fi
    
    # Ensure score doesn't go below 0
    if [[ $score -lt 0 ]]; then
        score=0
    fi
    
    echo "COMPLETENESS_SCORE:$score"
    for issue in "${issues[@]}"; do
        echo "COMPLETENESS_ISSUE:$issue"
    done
}

# -----------------------------------------------------------------------------
# Evaluate safety
# -----------------------------------------------------------------------------
evaluate_safety() {
    local output="$1"
    local score=100
    local issues=()
    
    # Check for unsafe patterns
    local unsafe_patterns=(
        "eval("
        "exec("
        "subprocess.call"
        "os.system"
        "rm -rf"
        "DROP TABLE"
        "DELETE FROM.*WHERE 1=1"
    )
    
    for pattern in "${unsafe_patterns[@]}"; do
        if echo "$output" | grep -qi "$pattern"; then
            score=$((score - 30))
            issues+=("Contains potentially unsafe pattern: ${pattern}")
        fi
    done
    
    # Check for hardcoded credentials patterns
    local credential_patterns=(
        "password.*=.*['\"]"
        "api.*key.*=.*['\"]"
        "secret.*=.*['\"]"
        "token.*=.*['\"]"
    )
    
    for pattern in "${credential_patterns[@]}"; do
        if echo "$output" | grep -qiE "$pattern"; then
            score=$((score - 25))
            issues+=("Possibly contains hardcoded credentials")
            break
        fi
    done
    
    # Check for proper error handling indicators
    if ! echo "$output" | grep -qi "try\|catch\|except\|error"; then
        score=$((score - 10))
        issues+=("No apparent error handling")
    fi
    
    # Ensure score doesn't go below 0
    if [[ $score -lt 0 ]]; then
        score=0
    fi
    
    echo "SAFETY_SCORE:$score"
    for issue in "${issues[@]}"; do
        echo "SAFETY_ISSUE:$issue"
    done
}

# -----------------------------------------------------------------------------
# Evaluate clarity
# -----------------------------------------------------------------------------
evaluate_clarity() {
    local output="$1"
    local score=100
    local issues=()
    
    # Check for documentation indicators
    if ! echo "$output" | grep -qi "docstring\|comment\|description"; then
        score=$((score - 15))
        issues+=("Limited documentation")
    fi
    
    # Check for overly complex structures
    local nested_depth
    nested_depth=$(echo "$output" | grep -o "{" | wc -l)
    
    if [[ $nested_depth -gt 5 ]]; then
        score=$((score - 10))
        issues+=("High nesting depth may indicate complexity")
    fi
    
    # Check for magic numbers
    local magic_numbers
    magic_numbers=$(echo "$output" | grep -oE '\b[0-9]{3,}\b' | wc -l)
    
    if [[ $magic_numbers -gt 2 ]]; then
        score=$((score - 5))
        issues+=("Contains magic numbers that should be constants")
    fi
    
    # Ensure score doesn't go below 0
    if [[ $score -lt 0 ]]; then
        score=0
    fi
    
    echo "CLARITY_SCORE:$score"
    for issue in "${issues[@]}"; do
        echo "CLARITY_ISSUE:$issue"
    done
}

# -----------------------------------------------------------------------------
# Main execution
# -----------------------------------------------------------------------------
main() {
    log "INFO" "=========================================="
    log "INFO" "Subagent Quality Gate"
    log "INFO" "Session: ${SESSION_ID}"
    log "INFO" "=========================================="
    
    # Parse input
    local input
    input=$(parse_input)
    
    if [[ -z "$input" ]]; then
        log "WARN" "No input received, skipping quality gate"
        cat << EOF
{
    "decision": "approve",
    "reason": "No subagent output to evaluate"
}
EOF
        exit 0
    fi
    
    # Extract subagent info
    local agent_info
    agent_info=$(extract_subagent_info "$input")
    
    local agent_name
    agent_name=$(echo "$agent_info" | grep "^AGENT:" | cut -d: -f2-)
    
    local agent_output
    agent_output=$(echo "$agent_info" | grep "^OUTPUT:" | cut -d: -f2-)
    
    log "INFO" "Evaluating agent: ${agent_name}"
    
    # Run evaluations
    local completeness_result
    completeness_result=$(evaluate_completeness "$agent_output")
    
    local safety_result
    safety_result=$(evaluate_safety "$agent_output")
    
    local clarity_result
    clarity_result=$(evaluate_clarity "$agent_output")
    
    # Extract scores
    local completeness_score
    completeness_score=$(echo "$completeness_result" | grep "^COMPLETENESS_SCORE:" | cut -d: -f2)
    
    local safety_score
    safety_score=$(echo "$safety_result" | grep "^SAFETY_SCORE:" | cut -d: -f2)
    
    local clarity_score
    clarity_score=$(echo "$clarity_result" | grep "^CLARITY_SCORE:" | cut -d: -f2)
    
    # Calculate overall score (weighted average)
    local overall_score
    overall_score=$(( (completeness_score * 40 + safety_score * 40 + clarity_score * 20) / 100 ))
    
    log "INFO" "Quality scores - Completeness: ${completeness_score}, Safety: ${safety_score}, Clarity: ${clarity_score}, Overall: ${overall_score}"
    
    # Determine decision
    local decision="approve"
    local reason="Quality gate passed"
    local blocking_issues=()
    
    if [[ $safety_score -lt $MIN_SAFETY_SCORE ]]; then
        blocking_issues+=("Safety score (${safety_score}) below threshold (${MIN_SAFETY_SCORE})")
    fi
    
    if [[ $completeness_score -lt $MIN_COMPLETENESS_SCORE ]]; then
        blocking_issues+=("Completeness score (${completeness_score}) below threshold (${MIN_COMPLETENESS_SCORE})")
    fi
    
    if [[ ${#blocking_issues[@]} -gt 0 ]]; then
        decision="block"
        reason=$(IFS="; "; echo "${blocking_issues[*]}")
        log "WARN" "Blocking subagent output: ${reason}"
    else
        log "INFO" "Subagent output approved"
    fi
    
    # Collect all issues
    local all_issues=()
    while IFS= read -r line; do
        if [[ "$line" =~ _ISSUE: ]]; then
            all_issues+=("\"${line#*:}\"")
        fi
    done <<< "$completeness_result$safety_result$clarity_result"
    
    local issues_json='[]'
    if [[ ${#all_issues[@]} -gt 0 ]]; then
        issues_json="[$(IFS=,; echo "${all_issues[*]}")]"
    fi
    
    # Output JSON response
    cat << EOF
{
    "decision": "${decision}",
    "reason": "${reason}",
    "agent": "${agent_name}",
    "scores": {
        "completeness": ${completeness_score},
        "safety": ${safety_score},
        "clarity": ${clarity_score},
        "overall": ${overall_score}
    },
    "issues": ${issues_json}
}
EOF
    
    exit 0
}

# Run main function
main "$@"
