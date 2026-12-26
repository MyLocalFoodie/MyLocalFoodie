#!/usr/bin/env bash
# =============================================================================
# run-multi-agent-optimize.sh
# Multi-Agent Quality Hook: Stop
# Final optimization and quality verification pass before session completion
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
LOG_FILE="${LOGS_DIR}/multi_agent_optimize_${SESSION_ID}.log"
FINAL_REPORT="${REPORTS_DIR}/multi_agent_final_${SESSION_ID}.json"

# Quality thresholds
MIN_ACCEPTABLE_SCORE=60
MIN_RECOMMENDED_SCORE=80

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
# Check for required artifacts
# -----------------------------------------------------------------------------
check_required_artifacts() {
    local missing_artifacts=()
    local warnings=()
    
    # Check for tests
    local test_files
    test_files=$(find "$PROJECT_DIR" -type f \( -name "*test*.py" -o -name "*test*.js" -o -name "*.spec.*" \) 2>/dev/null | wc -l)
    
    if [[ $test_files -eq 0 ]]; then
        missing_artifacts+=("No test files found")
    else
        log "INFO" "Found ${test_files} test files"
    fi
    
    # Check for documentation
    local doc_files
    doc_files=$(find "$PROJECT_DIR/docs" -name "*.md" -type f 2>/dev/null | wc -l)
    
    if [[ $doc_files -lt 3 ]]; then
        warnings+=("Limited documentation (${doc_files} docs)")
    else
        log "INFO" "Found ${doc_files} documentation files"
    fi
    
    # Check for security configurations
    if [[ ! -f "$PROJECT_DIR/.env.example" ]] && [[ ! -f "$PROJECT_DIR/config/security.yml" ]]; then
        warnings+=("No security configuration template found")
    fi
    
    # Output results
    echo "MISSING:${#missing_artifacts[@]}"
    for artifact in "${missing_artifacts[@]}"; do
        echo "MISSING_ARTIFACT:$artifact"
    done
    
    echo "WARNINGS:${#warnings[@]}"
    for warning in "${warnings[@]}"; do
        echo "WARNING_ITEM:$warning"
    done
}

# -----------------------------------------------------------------------------
# Analyze code quality
# -----------------------------------------------------------------------------
analyze_code_quality() {
    local total_issues=0
    local code_issues=()
    
    # Check for common anti-patterns in Python files
    if command -v grep &>/dev/null; then
        # Check for print statements in production code
        local print_count
        print_count=$(find "$PROJECT_DIR" -name "*.py" -type f ! -path "*/test*" -exec grep -l "print(" {} \; 2>/dev/null | wc -l)
        
        if [[ $print_count -gt 0 ]]; then
            code_issues+=("Found ${print_count} files with print() statements")
            total_issues=$((total_issues + print_count))
        fi
        
        # Check for TODO/FIXME markers
        local todo_count
        todo_count=$(find "$PROJECT_DIR" -type f \( -name "*.py" -o -name "*.js" -o -name "*.ts" \) -exec grep -c "TODO\|FIXME" {} \; 2>/dev/null | awk '{s+=$1} END {print s+0}')
        
        if [[ $todo_count -gt 0 ]]; then
            code_issues+=("Found ${todo_count} TODO/FIXME markers")
        fi
        
        log "INFO" "Code analysis: ${total_issues} potential issues, ${todo_count} TODOs"
    fi
    
    echo "CODE_ISSUES:${total_issues}"
    for issue in "${code_issues[@]}"; do
        echo "CODE_ISSUE:$issue"
    done
}

# -----------------------------------------------------------------------------
# Calculate overall quality score
# -----------------------------------------------------------------------------
calculate_quality_score() {
    local missing_count=$1
    local warning_count=$2
    local code_issues=$3
    
    local score=100
    
    # Penalize missing critical artifacts heavily
    score=$((score - (missing_count * 20)))
    
    # Penalize warnings moderately
    score=$((score - (warning_count * 5)))
    
    # Penalize code issues lightly
    score=$((score - (code_issues * 2)))
    
    # Ensure score doesn't go below 0
    if [[ $score -lt 0 ]]; then
        score=0
    fi
    
    echo "$score"
}

# -----------------------------------------------------------------------------
# Generate recommendations
# -----------------------------------------------------------------------------
generate_recommendations() {
    local missing_count=$1
    local score=$2
    local recommendations=()
    
    if [[ $missing_count -gt 0 ]]; then
        recommendations+=("\"Add missing critical artifacts (tests, docs, security configs)\"")
    fi
    
    if [[ $score -lt $MIN_RECOMMENDED_SCORE ]]; then
        recommendations+=("\"Quality score (${score}) is below recommended threshold (${MIN_RECOMMENDED_SCORE})\"")
        recommendations+=("\"Review and address identified issues before production deployment\"")
    fi
    
    if [[ ${#recommendations[@]} -eq 0 ]]; then
        recommendations+=("\"Quality standards met - ready for deployment\"")
    fi
    
    echo "[$(IFS=,; echo "${recommendations[*]}")]"
}

# -----------------------------------------------------------------------------
# Generate final report
# -----------------------------------------------------------------------------
generate_final_report() {
    local score=$1
    local missing_count=$2
    local warning_count=$3
    local code_issues=$4
    local decision=$5
    local reason=$6
    local recommendations=$7
    
    cat > "$FINAL_REPORT" << EOF
{
    "session_id": "${SESSION_ID}",
    "timestamp": "${TIMESTAMP}",
    "quality_assessment": {
        "overall_score": ${score},
        "missing_artifacts": ${missing_count},
        "warnings": ${warning_count},
        "code_issues": ${code_issues}
    },
    "decision": "${decision}",
    "reason": "${reason}",
    "recommendations": ${recommendations},
    "thresholds": {
        "minimum_acceptable": ${MIN_ACCEPTABLE_SCORE},
        "recommended": ${MIN_RECOMMENDED_SCORE}
    }
}
EOF
    
    log "INFO" "Final report generated: ${FINAL_REPORT}"
}

# -----------------------------------------------------------------------------
# Main execution
# -----------------------------------------------------------------------------
main() {
    log "INFO" "=========================================="
    log "INFO" "Multi-Agent Optimization"
    log "INFO" "Session: ${SESSION_ID}"
    log "INFO" "=========================================="
    
    # Parse input
    local input
    input=$(parse_input)
    
    if [[ -n "$input" ]]; then
        log "INFO" "Received hook input: ${input:0:200}..."
    fi
    
    # Check required artifacts
    log "INFO" "Checking required artifacts..."
    local artifact_check
    artifact_check=$(check_required_artifacts)
    
    local missing_count
    missing_count=$(echo "$artifact_check" | grep "^MISSING:" | cut -d: -f2)
    
    local warning_count
    warning_count=$(echo "$artifact_check" | grep "^WARNINGS:" | cut -d: -f2)
    
    # Analyze code quality
    log "INFO" "Analyzing code quality..."
    local quality_check
    quality_check=$(analyze_code_quality)
    
    local code_issues
    code_issues=$(echo "$quality_check" | grep "^CODE_ISSUES:" | cut -d: -f2)
    
    # Calculate overall score
    local overall_score
    overall_score=$(calculate_quality_score "$missing_count" "$warning_count" "$code_issues")
    
    log "INFO" "Overall quality score: ${overall_score}/100"
    
    # Determine decision
    local decision="approve"
    local reason="Quality optimization complete"
    
    if [[ $overall_score -lt $MIN_ACCEPTABLE_SCORE ]]; then
        decision="block"
        reason="Quality score (${overall_score}) below minimum acceptable threshold (${MIN_ACCEPTABLE_SCORE})"
        log "WARN" "Blocking completion: ${reason}"
    elif [[ $overall_score -lt $MIN_RECOMMENDED_SCORE ]]; then
        decision="approve"
        reason="Quality score (${overall_score}) meets minimum but below recommended threshold (${MIN_RECOMMENDED_SCORE})"
        log "INFO" "Approving with recommendations: ${reason}"
    else
        log "INFO" "Quality standards exceeded"
    fi
    
    # Generate recommendations
    local recommendations
    recommendations=$(generate_recommendations "$missing_count" "$overall_score")
    
    # Generate final report
    generate_final_report "$overall_score" "$missing_count" "$warning_count" "$code_issues" "$decision" "$reason" "$recommendations"
    
    # Collect all issues for output
    local all_issues=()
    
    while IFS= read -r line; do
        if [[ "$line" =~ ^MISSING_ARTIFACT: ]]; then
            all_issues+=("\"${line#*:}\"")
        elif [[ "$line" =~ ^WARNING_ITEM: ]]; then
            all_issues+=("\"${line#*:}\"")
        elif [[ "$line" =~ ^CODE_ISSUE: ]]; then
            all_issues+=("\"${line#*:}\"")
        fi
    done <<< "$artifact_check$quality_check"
    
    local issues_json='[]'
    if [[ ${#all_issues[@]} -gt 0 ]]; then
        issues_json="[$(IFS=,; echo "${all_issues[*]}")]"
    fi
    
    # Output JSON response
    cat << EOF
{
    "decision": "${decision}",
    "reason": "${reason}",
    "continue": false,
    "stopReason": "${reason}",
    "quality_score": ${overall_score},
    "recommendations": ${recommendations},
    "issues": ${issues_json},
    "report_file": "${FINAL_REPORT}"
}
EOF
    
    log "INFO" "Multi-agent optimization complete"
    exit 0
}

# Run main function
main "$@"
