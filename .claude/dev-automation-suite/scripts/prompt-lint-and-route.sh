#!/usr/bin/env bash
# =============================================================================
# prompt-lint-and-route.sh
# User interaction hook: UserPromptSubmit
# Validates prompt quality, extracts intent, and routes to appropriate handlers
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
SESSION_ID="${CLAUDE_SESSION_ID:-$(date +%Y%m%d_%H%M%S)}"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
LOG_FILE="${LOGS_DIR}/prompt_lint_${SESSION_ID}.log"

# Prompt quality thresholds
MIN_WORD_COUNT=3
MAX_WORD_COUNT=500
VAGUE_THRESHOLD=2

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
# Parse hook input (JSON from ARGUMENTS or stdin)
# -----------------------------------------------------------------------------
parse_input() {
    local input="${ARGUMENTS:-}"
    
    # If no ARGUMENTS, try stdin
    if [[ -z "$input" ]]; then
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
# Extract prompt content from JSON input
# -----------------------------------------------------------------------------
extract_prompt() {
    local json_input="$1"
    local prompt=""
    
    # Try to extract prompt/message/content field
    prompt=$(echo "$json_input" | grep -o '"prompt"[[:space:]]*:[[:space:]]*"[^"]*"' | head -1 | sed 's/.*: *"\([^"]*\)"/\1/' || true)
    
    if [[ -z "$prompt" ]]; then
        prompt=$(echo "$json_input" | grep -o '"message"[[:space:]]*:[[:space:]]*"[^"]*"' | head -1 | sed 's/.*: *"\([^"]*\)"/\1/' || true)
    fi
    
    if [[ -z "$prompt" ]]; then
        prompt=$(echo "$json_input" | grep -o '"content"[[:space:]]*:[[:space:]]*"[^"]*"' | head -1 | sed 's/.*: *"\([^"]*\)"/\1/' || true)
    fi
    
    # If still not found, use raw input
    if [[ -z "$prompt" ]]; then
        prompt="$json_input"
    fi
    
    echo "$prompt"
}

# -----------------------------------------------------------------------------
# Lint prompt for quality issues
# -----------------------------------------------------------------------------
lint_prompt() {
    local prompt="$1"
    local issues=()
    local warnings=()
    local word_count
    
    word_count=$(echo "$prompt" | wc -w)
    
    # Check for extremely short prompts
    if [[ $word_count -lt $MIN_WORD_COUNT ]]; then
        warnings+=("Prompt is very short (${word_count} words) - may lack sufficient context")
    fi
    
    # Check for extremely long prompts
    if [[ $word_count -gt $MAX_WORD_COUNT ]]; then
        warnings+=("Prompt is very long (${word_count} words) - consider summarizing for token efficiency")
    fi
    
    # Check for vague action words
    local vague_patterns=("do something" "fix it" "make it work" "handle this" "deal with")
    local vague_count=0
    
    for pattern in "${vague_patterns[@]}"; do
        if echo "$prompt" | grep -qi "$pattern"; then
            warnings+=("Contains vague directive '${pattern}' - consider being more specific")
            ((vague_count++))
        fi
    done
    
    if [[ $vague_count -ge $VAGUE_THRESHOLD ]]; then
        issues+=("Multiple vague directives detected - prompt needs more specificity")
    fi
    
    # Check for success criteria indicators
    local has_criteria=false
    local criteria_indicators=("should" "must" "expect" "success" "criteria" "acceptance" "verify" "ensure" "confirm")
    
    for indicator in "${criteria_indicators[@]}"; do
        if echo "$prompt" | grep -qi "$indicator"; then
            has_criteria=true
            break
        fi
    done
    
    if [[ "$has_criteria" == "false" ]] && [[ $word_count -gt 20 ]]; then
        warnings+=("Complex prompt without clear success criteria - consider adding expected outcomes")
    fi
    
    # Check for potentially unsafe patterns
    local unsafe_patterns=("rm -rf /" "drop database" "delete all" "format disk" "sudo rm")
    
    for pattern in "${unsafe_patterns[@]}"; do
        if echo "$prompt" | grep -qi "$pattern"; then
            issues+=("Contains potentially dangerous command pattern: ${pattern}")
        fi
    done
    
    # Output results
    echo "ISSUES:${#issues[@]}"
    for issue in "${issues[@]}"; do
        echo "ISSUE:$issue"
    done
    
    echo "WARNINGS:${#warnings[@]}"
    for warning in "${warnings[@]}"; do
        echo "WARNING:$warning"
    done
}

# -----------------------------------------------------------------------------
# Classify prompt intent
# -----------------------------------------------------------------------------
classify_intent() {
    local prompt="$1"
    local prompt_lower
    prompt_lower=$(echo "$prompt" | tr '[:upper:]' '[:lower:]')
    
    local intent="general"
    
    # Intent classification
    if echo "$prompt_lower" | grep -qE "(architecture|design|blueprint|schema|structure|diagram)"; then
        intent="architecture"
    elif echo "$prompt_lower" | grep -qE "(implement|create|build|develop|code|write)"; then
        intent="implementation"
    elif echo "$prompt_lower" | grep -qE "(test|testing|coverage|assertion|mock|fixture)"; then
        intent="testing"
    elif echo "$prompt_lower" | grep -qE "(security|vulnerability|auth|permission|encrypt|sanitize)"; then
        intent="security"
    elif echo "$prompt_lower" | grep -qE "(document|readme|docs|explain|describe|guide)"; then
        intent="documentation"
    elif echo "$prompt_lower" | grep -qE "(debug|error|fix|issue|bug|problem|broken)"; then
        intent="debugging"
    elif echo "$prompt_lower" | grep -qE "(refactor|improve|optimize|clean|simplify)"; then
        intent="refactoring"
    elif echo "$prompt_lower" | grep -qE "(persona|chat|conversation|ai|llm|prompt)"; then
        intent="ai_chat"
    elif echo "$prompt_lower" | grep -qE "(database|migration|model|schema|query|index)"; then
        intent="database"
    elif echo "$prompt_lower" | grep -qE "(deploy|release|docker|kubernetes|ci|cd|pipeline)"; then
        intent="devops"
    fi
    
    echo "$intent"
}

# -----------------------------------------------------------------------------
# Suggest routing based on intent
# -----------------------------------------------------------------------------
suggest_routing() {
    local intent="$1"
    local suggestions=()
    
    case "$intent" in
        architecture)
            suggestions+=("Consider using 02-architecture-and-design-blueprint.md")
            suggestions+=("Agents: backend-architect, frontend-developer, database-architect")
            ;;
        implementation)
            suggestions+=("Consider using 04-implementation-loop-backend-and-ai.md or 05-implementation-loop-frontend-and-ux.md")
            suggestions+=("Agents: backend-architect, frontend-developer, ai-engineer")
            ;;
        testing)
            suggestions+=("Consider using 06-testing-and-quality-gates.md")
            suggestions+=("Agents: test-automator, qa-engineer")
            ;;
        security)
            suggestions+=("Consider using 07-security-hardening-and-compliance.md")
            suggestions+=("Agents: security-auditor, compliance-engineer")
            ;;
        documentation)
            suggestions+=("Consider using 09-docs-release-and-runbooks.md")
            suggestions+=("Agents: docs-architect, api-documenter")
            ;;
        debugging)
            suggestions+=("Consider using ST-logs-error-resolution.md")
            suggestions+=("Agents: debugger, devops-troubleshooter")
            ;;
        refactoring)
            suggestions+=("Consider using ST-migration-and-refactor.md")
            suggestions+=("Agents: backend-architect, code-reviewer")
            ;;
        ai_chat)
            suggestions+=("Consider using ST-ai-chat-builder-feature.md")
            suggestions+=("Agents: ai-engineer, prompt-engineer")
            ;;
        database)
            suggestions+=("Consider using ST-migration-and-refactor.md")
            suggestions+=("Agents: database-architect, backend-architect")
            ;;
        devops)
            suggestions+=("Consider using 08-observability-and-performance-ops.md")
            suggestions+=("Agents: devops-troubleshooter, observability-engineer")
            ;;
        *)
            suggestions+=("General prompt - routing to default handler")
            suggestions+=("Consider using 01-requirements-and-scope-orchestration.md if starting new work")
            ;;
    esac
    
    for suggestion in "${suggestions[@]}"; do
        echo "ROUTING:$suggestion"
    done
}

# -----------------------------------------------------------------------------
# Main execution
# -----------------------------------------------------------------------------
main() {
    log "INFO" "=========================================="
    log "INFO" "Prompt Lint and Route"
    log "INFO" "Session: ${SESSION_ID}"
    log "INFO" "=========================================="
    
    # Parse input
    local input
    input=$(parse_input)
    
    if [[ -z "$input" ]]; then
        log "WARN" "No input received"
        cat << EOF
{
    "decision": "approve",
    "reason": "No prompt content to analyze",
    "intent": "unknown",
    "routing": []
}
EOF
        exit 0
    fi
    
    # Extract prompt content
    local prompt
    prompt=$(extract_prompt "$input")
    log "INFO" "Analyzing prompt: ${prompt:0:100}..."
    
    # Lint the prompt
    local lint_result
    lint_result=$(lint_prompt "$prompt")
    
    local issue_count
    issue_count=$(echo "$lint_result" | grep "^ISSUES:" | cut -d: -f2)
    
    local warning_count
    warning_count=$(echo "$lint_result" | grep "^WARNINGS:" | cut -d: -f2)
    
    # Classify intent
    local intent
    intent=$(classify_intent "$prompt")
    log "INFO" "Classified intent: ${intent}"
    
    # Get routing suggestions
    local routing
    routing=$(suggest_routing "$intent")
    
    # Build response
    local decision="approve"
    local reason="Prompt quality check passed"
    local system_message=""
    
    if [[ "$issue_count" -gt 0 ]]; then
        decision="block"
        reason="Prompt has quality issues that need to be addressed"
        
        # Extract first issue as system message
        system_message=$(echo "$lint_result" | grep "^ISSUE:" | head -1 | cut -d: -f2-)
        
        log "WARN" "Blocking prompt due to ${issue_count} issues"
    elif [[ "$warning_count" -gt 0 ]]; then
        decision="approve"
        reason="Prompt approved with ${warning_count} warnings"
        
        # Extract first warning as system message
        system_message=$(echo "$lint_result" | grep "^WARNING:" | head -1 | cut -d: -f2-)
        
        log "INFO" "Approving prompt with warnings"
    else
        log "INFO" "Prompt approved without issues"
    fi
    
    # Extract routing suggestions as JSON array
    local routing_json='[]'
    if [[ -n "$routing" ]]; then
        local routing_items=()
        while IFS= read -r line; do
            if [[ "$line" =~ ^ROUTING: ]]; then
                local item="${line#ROUTING:}"
                routing_items+=("\"${item}\"")
            fi
        done <<< "$routing"
        
        if [[ ${#routing_items[@]} -gt 0 ]]; then
            routing_json="[$(IFS=,; echo "${routing_items[*]}")]"
        fi
    fi
    
    # Output JSON response
    cat << EOF
{
    "decision": "${decision}",
    "reason": "${reason}",
    "systemMessage": "${system_message}",
    "intent": "${intent}",
    "routing": ${routing_json},
    "metrics": {
        "issues": ${issue_count},
        "warnings": ${warning_count}
    }
}
EOF
    
    log "INFO" "Prompt lint and route complete: ${decision}"
    exit 0
}

# Run main function
main "$@"
