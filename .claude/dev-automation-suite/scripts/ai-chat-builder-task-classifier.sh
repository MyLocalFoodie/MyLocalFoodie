#!/usr/bin/env bash
# =============================================================================
# ai-chat-builder-task-classifier.sh
# AI Chat Builder Hook: PreToolUse (Task)
# Classifies tasks to determine appropriate AI chat handling strategies
# =============================================================================

set -euo pipefail

# -----------------------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(dirname "$(dirname "$(dirname "$SCRIPT_DIR")")")}"
PLUGIN_DIR="${CLAUDE_PLUGIN_ROOT:-$(dirname "$SCRIPT_DIR")}"
LOGS_DIR="${PROJECT_DIR}/.claude/logs"
SESSION_ID="${CLAUDE_SESSION_ID:-$(date +%Y%m%d_%H%M%S)}"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
LOG_FILE="${LOGS_DIR}/ai_chat_task_${SESSION_ID}.log"

# Task categories for AI chat context
declare -A TASK_CATEGORIES=(
    ["persona"]="persona creation modification validation"
    ["conversation"]="conversation flow dialog response generation"
    ["prompt"]="prompt engineering system message instruction"
    ["integration"]="api endpoint webhook integration"
    ["safety"]="safety moderation filter injection"
    ["memory"]="memory context history session"
    ["ui"]="interface component widget chat"
    ["testing"]="test evaluation quality benchmark"
)

# -----------------------------------------------------------------------------
# Ensure directories exist
# -----------------------------------------------------------------------------
mkdir -p "$LOGS_DIR"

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
        if read -t 1 -r line; then
            input="$line"
            while read -t 0.1 -r line; do
                input+="$line"
            done
        fi
    fi
    
    echo "$input"
}

# -----------------------------------------------------------------------------
# Extract task description from input
# -----------------------------------------------------------------------------
extract_task() {
    local json_input="$1"
    
    local task=""
    
    # Try various field names
    for field in "task" "description" "prompt" "message" "content" "tool_input"; do
        task=$(echo "$json_input" | grep -o "\"${field}\"[[:space:]]*:[[:space:]]*\"[^\"]*\"" | head -1 | sed 's/.*: *"\([^"]*\)"/\1/' || true)
        if [[ -n "$task" ]]; then
            break
        fi
    done
    
    # Fallback to raw input if no JSON field found
    if [[ -z "$task" ]]; then
        task="$json_input"
    fi
    
    echo "$task"
}

# -----------------------------------------------------------------------------
# Classify task into categories
# -----------------------------------------------------------------------------
classify_task() {
    local task="$1"
    local task_lower
    task_lower=$(echo "$task" | tr '[:upper:]' '[:lower:]')
    
    local classifications=()
    local primary_category="general"
    local max_score=0
    
    for category in "${!TASK_CATEGORIES[@]}"; do
        local keywords="${TASK_CATEGORIES[$category]}"
        local score=0
        
        for keyword in $keywords; do
            if echo "$task_lower" | grep -q "$keyword"; then
                ((score++))
            fi
        done
        
        if [[ $score -gt 0 ]]; then
            classifications+=("${category}:${score}")
            if [[ $score -gt $max_score ]]; then
                max_score=$score
                primary_category="$category"
            fi
        fi
    done
    
    echo "PRIMARY:$primary_category"
    echo "SCORE:$max_score"
    
    for classification in "${classifications[@]}"; do
        echo "MATCH:$classification"
    done
}

# -----------------------------------------------------------------------------
# Determine handling strategy based on classification
# -----------------------------------------------------------------------------
determine_strategy() {
    local primary_category="$1"
    local task="$2"
    
    local strategy=""
    local agents=()
    local precautions=()
    
    case "$primary_category" in
        persona)
            strategy="persona_management"
            agents+=("conversational-ai-developer" "prompt-engineer")
            precautions+=("Validate persona consistency" "Check for conflicting traits")
            ;;
        conversation)
            strategy="conversation_flow"
            agents+=("chat-interface-architect" "conversational-ai-developer")
            precautions+=("Ensure context preservation" "Handle edge cases")
            ;;
        prompt)
            strategy="prompt_engineering"
            agents+=("prompt-engineer" "ai-engineer")
            precautions+=("Test for prompt injection" "Validate instruction clarity")
            ;;
        integration)
            strategy="api_integration"
            agents+=("backend-architect" "api-developer")
            precautions+=("Validate endpoint security" "Handle rate limits")
            ;;
        safety)
            strategy="safety_implementation"
            agents+=("security-auditor" "ai-engineer")
            precautions+=("CRITICAL: Test all safety measures" "Document moderation rules")
            ;;
        memory)
            strategy="memory_management"
            agents+=("backend-architect" "database-architect")
            precautions+=("Consider privacy implications" "Set appropriate retention")
            ;;
        ui)
            strategy="ui_development"
            agents+=("chat-frontend-developer" "frontend-developer")
            precautions+=("Ensure accessibility" "Handle loading states")
            ;;
        testing)
            strategy="quality_assurance"
            agents+=("test-automator" "ai-engineer")
            precautions+=("Include edge cases" "Test failure scenarios")
            ;;
        *)
            strategy="general_development"
            agents+=("ai-engineer")
            precautions+=("Determine specific requirements")
            ;;
    esac
    
    echo "STRATEGY:$strategy"
    
    for agent in "${agents[@]}"; do
        echo "AGENT:$agent"
    done
    
    for precaution in "${precautions[@]}"; do
        echo "PRECAUTION:$precaution"
    done
}

# -----------------------------------------------------------------------------
# Check for special handling requirements
# -----------------------------------------------------------------------------
check_special_requirements() {
    local task="$1"
    local task_lower
    task_lower=$(echo "$task" | tr '[:upper:]' '[:lower:]')
    
    local requirements=()
    
    # Security-sensitive tasks
    if echo "$task_lower" | grep -qE "(password|secret|key|token|auth|credential)"; then
        requirements+=("SECURITY_SENSITIVE")
    fi
    
    # User data handling
    if echo "$task_lower" | grep -qE "(user data|personal|pii|gdpr|privacy)"; then
        requirements+=("PRIVACY_REVIEW")
    fi
    
    # Production deployment
    if echo "$task_lower" | grep -qE "(deploy|production|release|live)"; then
        requirements+=("DEPLOYMENT_REVIEW")
    fi
    
    # Model/AI changes
    if echo "$task_lower" | grep -qE "(model|train|fine-tune|embedding)"; then
        requirements+=("AI_MODEL_REVIEW")
    fi
    
    # Cost implications
    if echo "$task_lower" | grep -qE "(api call|token|cost|billing|quota)"; then
        requirements+=("COST_REVIEW")
    fi
    
    for req in "${requirements[@]}"; do
        echo "SPECIAL:$req"
    done
}

# -----------------------------------------------------------------------------
# Main execution
# -----------------------------------------------------------------------------
main() {
    log "INFO" "=========================================="
    log "INFO" "AI Chat Builder Task Classification"
    log "INFO" "Session: ${SESSION_ID}"
    log "INFO" "=========================================="
    
    # Parse input
    local input
    input=$(parse_input)
    
    if [[ -z "$input" ]]; then
        log "INFO" "No task input to classify"
        cat << EOF
{
    "classification": "unknown",
    "strategy": "general_development",
    "agents": [],
    "precautions": []
}
EOF
        exit 0
    fi
    
    # Extract task description
    local task
    task=$(extract_task "$input")
    log "INFO" "Classifying task: ${task:0:100}..."
    
    # Classify the task
    local classification_result
    classification_result=$(classify_task "$task")
    
    local primary_category
    primary_category=$(echo "$classification_result" | grep "^PRIMARY:" | cut -d: -f2)
    
    local score
    score=$(echo "$classification_result" | grep "^SCORE:" | cut -d: -f2)
    
    log "INFO" "Primary classification: ${primary_category} (score: ${score})"
    
    # Determine handling strategy
    local strategy_result
    strategy_result=$(determine_strategy "$primary_category" "$task")
    
    local strategy
    strategy=$(echo "$strategy_result" | grep "^STRATEGY:" | cut -d: -f2)
    
    # Check for special requirements
    local special_result
    special_result=$(check_special_requirements "$task")
    
    # Build JSON output
    local agents_array=()
    local precautions_array=()
    local special_array=()
    
    while IFS= read -r line; do
        if [[ "$line" == AGENT:* ]]; then
            agents_array+=("\"${line#AGENT:}\"")
        elif [[ "$line" == PRECAUTION:* ]]; then
            precautions_array+=("\"${line#PRECAUTION:}\"")
        fi
    done <<< "$strategy_result"
    
    while IFS= read -r line; do
        if [[ "$line" == SPECIAL:* ]]; then
            special_array+=("\"${line#SPECIAL:}\"")
        fi
    done <<< "$special_result"
    
    local agents_json="[]"
    local precautions_json="[]"
    local special_json="[]"
    
    [[ ${#agents_array[@]} -gt 0 ]] && agents_json="[$(IFS=,; echo "${agents_array[*]}")]"
    [[ ${#precautions_array[@]} -gt 0 ]] && precautions_json="[$(IFS=,; echo "${precautions_array[*]}")]"
    [[ ${#special_array[@]} -gt 0 ]] && special_json="[$(IFS=,; echo "${special_array[*]}")]"
    
    log "INFO" "Classification complete - Strategy: ${strategy}"
    
    # Output JSON for Claude Code
    cat << EOF
{
    "classification": "${primary_category}",
    "confidence_score": ${score},
    "strategy": "${strategy}",
    "recommended_agents": ${agents_json},
    "precautions": ${precautions_json},
    "special_requirements": ${special_json}
}
EOF
    
    exit 0
}

# Run main function
main "$@"
