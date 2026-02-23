#!/usr/bin/env bash
# =============================================================================
# ai-chat-builder-stop.sh
# AI Chat Builder Hook: Stop
# Generates finalization summary and validates AI chat session completeness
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
LOG_FILE="${LOGS_DIR}/ai_chat_stop_${SESSION_ID}.log"
FINAL_REPORT="${REPORTS_DIR}/ai_chat_final_${SESSION_ID}.json"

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
# Collect session quality reports
# -----------------------------------------------------------------------------
collect_session_reports() {
    local reports=()
    local total_score=0
    local report_count=0
    
    # Find all AI chat quality reports for this session
    while IFS= read -r -d '' report_file; do
        if [[ -f "$report_file" ]]; then
            # Extract combined score
            local score
            score=$(grep -o '"combined"[[:space:]]*:[[:space:]]*[0-9]*' "$report_file" | head -1 | grep -o '[0-9]*' || echo 0)
            
            if [[ -z "$score" ]]; then
                # Try persona score
                score=$(grep -o '"persona"[[:space:]]*:[[:space:]]*[0-9]*' "$report_file" | head -1 | grep -o '[0-9]*' || echo 0)
            fi
            
            if [[ -n "$score" ]] && [[ "$score" =~ ^[0-9]+$ ]]; then
                total_score=$((total_score + score))
                ((report_count++))
                reports+=("$(basename "$report_file"):${score}")
            fi
        fi
    done < <(find "$REPORTS_DIR" -name "ai_chat_quality_${SESSION_ID}*.json" -print0 2>/dev/null || true)
    
    # Calculate average
    local avg_score=100
    if [[ $report_count -gt 0 ]]; then
        avg_score=$((total_score / report_count))
    fi
    
    echo "REPORT_COUNT:$report_count"
    echo "AVG_SCORE:$avg_score"
    
    for report in "${reports[@]}"; do
        echo "REPORT:$report"
    done
}

# -----------------------------------------------------------------------------
# Check AI chat artifacts created
# -----------------------------------------------------------------------------
check_ai_artifacts() {
    local artifacts=()
    local missing=()
    
    # Check for persona files created/modified during session
    local persona_dirs=(
        "${PROJECT_DIR}/app/personas"
        "${PROJECT_DIR}/personas"
        "${PROJECT_DIR}/config/personas"
    )
    
    for dir in "${persona_dirs[@]}"; do
        if [[ -d "$dir" ]]; then
            while IFS= read -r -d '' file; do
                artifacts+=("persona:$(basename "$file")")
            done < <(find "$dir" -type f -mmin -60 -print0 2>/dev/null || true)
        fi
    done
    
    # Check for chat-related code changes
    local code_dirs=(
        "${PROJECT_DIR}/app/routes"
        "${PROJECT_DIR}/app/api"
        "${PROJECT_DIR}/app/services"
    )
    
    for dir in "${code_dirs[@]}"; do
        if [[ -d "$dir" ]]; then
            while IFS= read -r -d '' file; do
                if grep -qiE "(chat|conversation|message|ai|llm)" "$file" 2>/dev/null; then
                    artifacts+=("code:$(basename "$file")")
                fi
            done < <(find "$dir" -type f \( -name "*.py" -o -name "*.js" -o -name "*.ts" \) -mmin -60 -print0 2>/dev/null || true)
        fi
    done
    
    # Check for test files
    local test_dirs=("${PROJECT_DIR}/tests" "${PROJECT_DIR}/test")
    local has_tests=false
    
    for dir in "${test_dirs[@]}"; do
        if [[ -d "$dir" ]]; then
            if find "$dir" -name "*chat*" -o -name "*conversation*" -o -name "*ai*" 2>/dev/null | grep -q .; then
                has_tests=true
                break
            fi
        fi
    done
    
    if [[ "$has_tests" == "false" ]] && [[ ${#artifacts[@]} -gt 0 ]]; then
        missing+=("No tests found for AI chat functionality")
    fi
    
    # Check for documentation
    local doc_dirs=("${PROJECT_DIR}/docs" "${PROJECT_DIR}/dev_docs")
    local has_docs=false
    
    for dir in "${doc_dirs[@]}"; do
        if [[ -d "$dir" ]]; then
            if find "$dir" -name "*chat*" -o -name "*ai*" -o -name "*persona*" 2>/dev/null | grep -q .; then
                has_docs=true
                break
            fi
        fi
    done
    
    if [[ "$has_docs" == "false" ]] && [[ ${#artifacts[@]} -gt 0 ]]; then
        missing+=("No documentation found for AI chat features")
    fi
    
    echo "ARTIFACT_COUNT:${#artifacts[@]}"
    echo "MISSING_COUNT:${#missing[@]}"
    
    for artifact in "${artifacts[@]}"; do
        echo "ARTIFACT:$artifact"
    done
    
    for item in "${missing[@]}"; do
        echo "MISSING:$item"
    done
}

# -----------------------------------------------------------------------------
# Generate session recommendations
# -----------------------------------------------------------------------------
generate_recommendations() {
    local avg_score="$1"
    local artifact_count="$2"
    local missing_count="$3"
    
    local recommendations=()
    
    # Score-based recommendations
    if [[ $avg_score -lt 60 ]]; then
        recommendations+=("CRITICAL: Session quality below acceptable level - review all AI chat outputs")
    elif [[ $avg_score -lt 80 ]]; then
        recommendations+=("Quality could be improved - consider refining persona definitions")
    fi
    
    # Artifact-based recommendations
    if [[ $artifact_count -eq 0 ]]; then
        recommendations+=("No AI chat artifacts detected - verify work was saved correctly")
    fi
    
    # Missing items
    if [[ $missing_count -gt 0 ]]; then
        recommendations+=("Address missing artifacts before deployment")
    fi
    
    # Standard recommendations
    recommendations+=("Run validate_persona.py on all new personas before deployment")
    recommendations+=("Test AI responses for edge cases and potential misuse")
    recommendations+=("Review security implications of any new AI endpoints")
    
    for rec in "${recommendations[@]}"; do
        echo "REC:$rec"
    done
}

# -----------------------------------------------------------------------------
# Generate final session report
# -----------------------------------------------------------------------------
generate_final_report() {
    local session_data="$1"
    local artifact_data="$2"
    
    local report_count
    report_count=$(echo "$session_data" | grep "^REPORT_COUNT:" | cut -d: -f2)
    
    local avg_score
    avg_score=$(echo "$session_data" | grep "^AVG_SCORE:" | cut -d: -f2)
    
    local artifact_count
    artifact_count=$(echo "$artifact_data" | grep "^ARTIFACT_COUNT:" | cut -d: -f2)
    
    local missing_count
    missing_count=$(echo "$artifact_data" | grep "^MISSING_COUNT:" | cut -d: -f2)
    
    # Get recommendations
    local recommendations_data
    recommendations_data=$(generate_recommendations "$avg_score" "$artifact_count" "$missing_count")
    
    # Build JSON arrays
    local reports_array=()
    local artifacts_array=()
    local missing_array=()
    local recommendations_array=()
    
    while IFS= read -r line; do
        if [[ "$line" == REPORT:* ]]; then
            reports_array+=("\"${line#REPORT:}\"")
        fi
    done <<< "$session_data"
    
    while IFS= read -r line; do
        if [[ "$line" == ARTIFACT:* ]]; then
            artifacts_array+=("\"${line#ARTIFACT:}\"")
        elif [[ "$line" == MISSING:* ]]; then
            missing_array+=("\"${line#MISSING:}\"")
        fi
    done <<< "$artifact_data"
    
    while IFS= read -r line; do
        if [[ "$line" == REC:* ]]; then
            recommendations_array+=("\"${line#REC:}\"")
        fi
    done <<< "$recommendations_data"
    
    local reports_json="[]"
    local artifacts_json="[]"
    local missing_json="[]"
    local recommendations_json="[]"
    
    [[ ${#reports_array[@]} -gt 0 ]] && reports_json="[$(IFS=,; echo "${reports_array[*]}")]"
    [[ ${#artifacts_array[@]} -gt 0 ]] && artifacts_json="[$(IFS=,; echo "${artifacts_array[*]}")]"
    [[ ${#missing_array[@]} -gt 0 ]] && missing_json="[$(IFS=,; echo "${missing_array[*]}")]"
    [[ ${#recommendations_array[@]} -gt 0 ]] && recommendations_json="[$(IFS=,; echo "${recommendations_array[*]}")]"
    
    # Determine overall status
    local status="success"
    local grade="A"
    
    if [[ $avg_score -lt 60 ]] || [[ $missing_count -gt 2 ]]; then
        status="needs_attention"
        grade="D"
    elif [[ $avg_score -lt 70 ]] || [[ $missing_count -gt 0 ]]; then
        status="acceptable"
        grade="C"
    elif [[ $avg_score -lt 80 ]]; then
        status="good"
        grade="B"
    fi
    
    cat > "$FINAL_REPORT" << EOF
{
    "report_type": "ai_chat_session_final",
    "session_id": "${SESSION_ID}",
    "timestamp": "${TIMESTAMP}",
    "summary": {
        "status": "${status}",
        "grade": "${grade}",
        "quality_checks": ${report_count},
        "average_score": ${avg_score},
        "artifacts_created": ${artifact_count}
    },
    "quality_reports": ${reports_json},
    "artifacts": ${artifacts_json},
    "missing": ${missing_json},
    "recommendations": ${recommendations_json}
}
EOF
    
    log "INFO" "Final report generated: ${FINAL_REPORT}"
    
    echo "STATUS:$status"
    echo "GRADE:$grade"
    echo "SCORE:$avg_score"
}

# -----------------------------------------------------------------------------
# Main execution
# -----------------------------------------------------------------------------
main() {
    log "INFO" "=========================================="
    log "INFO" "AI Chat Builder Session Finalization"
    log "INFO" "Session: ${SESSION_ID}"
    log "INFO" "=========================================="
    
    # Parse any hook input
    local input
    input=$(parse_input)
    
    if [[ -n "$input" ]]; then
        log "INFO" "Received finalization context: ${input:0:200}..."
    fi
    
    # Collect session quality reports
    log "INFO" "Collecting session quality reports..."
    local session_data
    session_data=$(collect_session_reports)
    
    local report_count
    report_count=$(echo "$session_data" | grep "^REPORT_COUNT:" | cut -d: -f2)
    log "INFO" "Found ${report_count} quality reports"
    
    # Check AI chat artifacts
    log "INFO" "Checking AI chat artifacts..."
    local artifact_data
    artifact_data=$(check_ai_artifacts)
    
    # Generate final report
    log "INFO" "Generating final session report..."
    local final_result
    final_result=$(generate_final_report "$session_data" "$artifact_data")
    
    local status
    status=$(echo "$final_result" | grep "^STATUS:" | cut -d: -f2)
    
    local grade
    grade=$(echo "$final_result" | grep "^GRADE:" | cut -d: -f2)
    
    local score
    score=$(echo "$final_result" | grep "^SCORE:" | cut -d: -f2)
    
    log "INFO" "Session finalization complete - Status: ${status}, Grade: ${grade}"
    
    # Determine decision
    local decision="approve"
    local reason="AI Chat Builder session completed successfully"
    local continue_flag="false"
    local stop_reason=""
    
    if [[ "$status" == "needs_attention" ]]; then
        decision="block"
        reason="Session quality requires attention - score: ${score}"
        stop_reason="Please address quality issues. See report: ${FINAL_REPORT}"
    elif [[ "$status" == "acceptable" ]]; then
        reason="Session completed with recommendations"
        stop_reason="Review recommendations before deployment"
    fi
    
    # Build recommendations for output
    local recommendations_data
    local artifact_count
    local missing_count
    
    artifact_count=$(echo "$artifact_data" | grep "^ARTIFACT_COUNT:" | cut -d: -f2)
    missing_count=$(echo "$artifact_data" | grep "^MISSING_COUNT:" | cut -d: -f2)
    
    recommendations_data=$(generate_recommendations "$score" "$artifact_count" "$missing_count")
    
    local recommendations_array=()
    while IFS= read -r line; do
        if [[ "$line" == REC:* ]]; then
            recommendations_array+=("\"${line#REC:}\"")
        fi
    done <<< "$recommendations_data"
    
    local recommendations_json="[]"
    [[ ${#recommendations_array[@]} -gt 0 ]] && recommendations_json="[$(IFS=,; echo "${recommendations_array[*]}")]"
    
    # Output JSON for Claude Code
    cat << EOF
{
    "decision": "${decision}",
    "reason": "${reason}",
    "continue": ${continue_flag},
    "stopReason": "${stop_reason}",
    "status": "${status}",
    "grade": "${grade}",
    "score": ${score},
    "recommendations": ${recommendations_json},
    "report_file": "${FINAL_REPORT}"
}
EOF
    
    exit 0
}

# Run main function
main "$@"
