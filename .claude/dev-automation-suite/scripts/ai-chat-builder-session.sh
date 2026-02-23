#!/usr/bin/env bash
# =============================================================================
# ai-chat-builder-session-start.sh
# AI Chat Builder Hook: SessionStart
# Validates prerequisites and provides contextual hints for AI chat development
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
LOG_FILE="${LOGS_DIR}/ai_chat_session_${SESSION_ID}.log"

# Expected agent/skill dependencies
REQUIRED_AGENTS=("chat-interface-architect" "conversational-ai-developer" "chat-frontend-developer")
RECOMMENDED_SKILLS=("prompt-engineering-patterns" "api-design-principles" "architecture-patterns")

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
# Check for required agents
# -----------------------------------------------------------------------------
check_agents() {
    local available=()
    local missing=()
    
    # Check agents directory
    local agents_dir="${PROJECT_DIR}/agents"
    local plugins_dir="${PROJECT_DIR}/plugins"
    
    for agent in "${REQUIRED_AGENTS[@]}"; do
        local found=false
        
        # Check in agents directory
        if [[ -d "${agents_dir}" ]]; then
            if find "$agents_dir" -name "*${agent}*" -type f 2>/dev/null | grep -q .; then
                found=true
            fi
        fi
        
        # Check in plugins directory
        if [[ "$found" == "false" ]] && [[ -d "${plugins_dir}" ]]; then
            if find "$plugins_dir" -name "*${agent}*" 2>/dev/null | grep -q .; then
                found=true
            fi
        fi
        
        if [[ "$found" == "true" ]]; then
            available+=("$agent")
            log "INFO" "Found agent: ${agent}"
        else
            missing+=("$agent")
            log "WARN" "Missing agent: ${agent}"
        fi
    done
    
    echo "AVAILABLE:${#available[@]}"
    echo "MISSING:${#missing[@]}"
    
    for agent in "${available[@]}"; do
        echo "AGENT_OK:$agent"
    done
    
    for agent in "${missing[@]}"; do
        echo "AGENT_MISSING:$agent"
    done
}

# -----------------------------------------------------------------------------
# Check for required skills
# -----------------------------------------------------------------------------
check_skills() {
    local available=()
    local missing=()
    
    local skills_dir="${PROJECT_DIR}/plugins"
    
    for skill in "${RECOMMENDED_SKILLS[@]}"; do
        local found=false
        
        if [[ -d "${skills_dir}" ]]; then
            if find "$skills_dir" -path "*skills*" -name "*${skill}*" 2>/dev/null | grep -q .; then
                found=true
            fi
        fi
        
        if [[ "$found" == "true" ]]; then
            available+=("$skill")
            log "INFO" "Found skill: ${skill}"
        else
            missing+=("$skill")
            log "INFO" "Skill not found (optional): ${skill}"
        fi
    done
    
    echo "SKILLS_AVAILABLE:${#available[@]}"
    echo "SKILLS_MISSING:${#missing[@]}"
    
    for skill in "${available[@]}"; do
        echo "SKILL_OK:$skill"
    done
    
    for skill in "${missing[@]}"; do
        echo "SKILL_MISSING:$skill"
    done
}

# -----------------------------------------------------------------------------
# Check for persona files
# -----------------------------------------------------------------------------
check_personas() {
    local persona_locations=(
        "${PROJECT_DIR}/app/personas"
        "${PROJECT_DIR}/personas"
        "${PROJECT_DIR}/config/personas"
        "${PROJECT_DIR}/app/config/personas"
    )
    
    local found_personas=()
    local persona_dir=""
    
    for location in "${persona_locations[@]}"; do
        if [[ -d "$location" ]]; then
            persona_dir="$location"
            while IFS= read -r -d '' persona_file; do
                local persona_name
                persona_name=$(basename "$persona_file" | sed 's/\.[^.]*$//')
                found_personas+=("$persona_name")
                log "INFO" "Found persona: ${persona_name}"
            done < <(find "$location" -type f \( -name "*.json" -o -name "*.yaml" -o -name "*.yml" -o -name "*.py" \) -print0 2>/dev/null || true)
            break
        fi
    done
    
    echo "PERSONA_DIR:${persona_dir:-none}"
    echo "PERSONA_COUNT:${#found_personas[@]}"
    
    for persona in "${found_personas[@]}"; do
        echo "PERSONA:$persona"
    done
}

# -----------------------------------------------------------------------------
# Check for chat-related endpoints
# -----------------------------------------------------------------------------
check_chat_endpoints() {
    local endpoint_patterns=(
        "chat"
        "conversation"
        "message"
        "ai"
        "llm"
        "assistant"
    )
    
    local found_endpoints=()
    
    # Search for route/blueprint files
    local search_dirs=(
        "${PROJECT_DIR}/app/routes"
        "${PROJECT_DIR}/app/api"
        "${PROJECT_DIR}/routes"
        "${PROJECT_DIR}/src/routes"
    )
    
    for dir in "${search_dirs[@]}"; do
        if [[ -d "$dir" ]]; then
            for pattern in "${endpoint_patterns[@]}"; do
                while IFS= read -r -d '' file; do
                    local basename_file
                    basename_file=$(basename "$file")
                    if [[ ! " ${found_endpoints[*]} " =~ " ${basename_file} " ]]; then
                        found_endpoints+=("$basename_file")
                        log "INFO" "Found chat-related endpoint file: ${basename_file}"
                    fi
                done < <(find "$dir" -name "*${pattern}*" -type f -print0 2>/dev/null || true)
            done
        fi
    done
    
    echo "ENDPOINT_COUNT:${#found_endpoints[@]}"
    
    for endpoint in "${found_endpoints[@]}"; do
        echo "ENDPOINT:$endpoint"
    done
}

# -----------------------------------------------------------------------------
# Generate contextual hints
# -----------------------------------------------------------------------------
generate_hints() {
    local agent_data="$1"
    local persona_data="$2"
    local endpoint_data="$3"
    
    local hints=()
    
    # Agent-related hints
    local missing_agents
    missing_agents=$(echo "$agent_data" | grep "^MISSING:" | cut -d: -f2)
    
    if [[ "$missing_agents" -gt 0 ]]; then
        hints+=("Some AI chat agents are not found - functionality may be limited")
    fi
    
    # Persona-related hints
    local persona_count
    persona_count=$(echo "$persona_data" | grep "^PERSONA_COUNT:" | cut -d: -f2)
    
    if [[ "$persona_count" -eq 0 ]]; then
        hints+=("No personas found - consider creating persona definitions in app/personas/")
    elif [[ "$persona_count" -lt 3 ]]; then
        hints+=("Limited personas (${persona_count}) - consider expanding persona variety")
    fi
    
    # Endpoint-related hints
    local endpoint_count
    endpoint_count=$(echo "$endpoint_data" | grep "^ENDPOINT_COUNT:" | cut -d: -f2)
    
    if [[ "$endpoint_count" -eq 0 ]]; then
        hints+=("No chat endpoints found - this may be a new AI chat implementation")
    fi
    
    # General guidance
    hints+=("Use ST-ai-chat-builder-feature.md for comprehensive AI chat development")
    hints+=("Validate personas with validate_persona.py before deployment")
    hints+=("Consider prompt injection security for all user-facing AI features")
    
    for hint in "${hints[@]}"; do
        echo "HINT:$hint"
    done
}

# -----------------------------------------------------------------------------
# Generate session report
# -----------------------------------------------------------------------------
generate_session_report() {
    local agent_data="$1"
    local skill_data="$2"
    local persona_data="$3"
    local endpoint_data="$4"
    local hints_data="$5"
    
    local report_file="${REPORTS_DIR}/ai_chat_session_start_${SESSION_ID}.json"
    
    # Build JSON arrays
    local agents_ok=()
    local agents_missing=()
    while IFS= read -r line; do
        if [[ "$line" == AGENT_OK:* ]]; then
            agents_ok+=("\"${line#AGENT_OK:}\"")
        elif [[ "$line" == AGENT_MISSING:* ]]; then
            agents_missing+=("\"${line#AGENT_MISSING:}\"")
        fi
    done <<< "$agent_data"
    
    local personas=()
    while IFS= read -r line; do
        if [[ "$line" == PERSONA:* ]]; then
            personas+=("\"${line#PERSONA:}\"")
        fi
    done <<< "$persona_data"
    
    local hints=()
    while IFS= read -r line; do
        if [[ "$line" == HINT:* ]]; then
            hints+=("\"${line#HINT:}\"")
        fi
    done <<< "$hints_data"
    
    local agents_ok_json="[]"
    local agents_missing_json="[]"
    local personas_json="[]"
    local hints_json="[]"
    
    [[ ${#agents_ok[@]} -gt 0 ]] && agents_ok_json="[$(IFS=,; echo "${agents_ok[*]}")]"
    [[ ${#agents_missing[@]} -gt 0 ]] && agents_missing_json="[$(IFS=,; echo "${agents_missing[*]}")]"
    [[ ${#personas[@]} -gt 0 ]] && personas_json="[$(IFS=,; echo "${personas[*]}")]"
    [[ ${#hints[@]} -gt 0 ]] && hints_json="[$(IFS=,; echo "${hints[*]}")]"
    
    local persona_dir
    persona_dir=$(echo "$persona_data" | grep "^PERSONA_DIR:" | cut -d: -f2)
    
    cat > "$report_file" << EOF
{
    "report_type": "ai_chat_session_start",
    "session_id": "${SESSION_ID}",
    "timestamp": "${TIMESTAMP}",
    "agents": {
        "available": ${agents_ok_json},
        "missing": ${agents_missing_json}
    },
    "personas": {
        "directory": "${persona_dir}",
        "found": ${personas_json}
    },
    "hints": ${hints_json}
}
EOF
    
    log "INFO" "Session report generated: ${report_file}"
    echo "$report_file"
}

# -----------------------------------------------------------------------------
# Main execution
# -----------------------------------------------------------------------------
main() {
    log "INFO" "=========================================="
    log "INFO" "AI Chat Builder Session Start"
    log "INFO" "Session: ${SESSION_ID}"
    log "INFO" "=========================================="
    
    # Check prerequisites
    log "INFO" "Checking required agents..."
    local agent_data
    agent_data=$(check_agents)
    
    log "INFO" "Checking recommended skills..."
    local skill_data
    skill_data=$(check_skills)
    
    log "INFO" "Checking persona files..."
    local persona_data
    persona_data=$(check_personas)
    
    log "INFO" "Checking chat endpoints..."
    local endpoint_data
    endpoint_data=$(check_chat_endpoints)
    
    # Generate hints
    local hints_data
    hints_data=$(generate_hints "$agent_data" "$persona_data" "$endpoint_data")
    
    # Generate session report
    local report_file
    report_file=$(generate_session_report "$agent_data" "$skill_data" "$persona_data" "$endpoint_data" "$hints_data")
    
    # Determine overall readiness
    local missing_count
    missing_count=$(echo "$agent_data" | grep "^MISSING:" | cut -d: -f2)
    
    local status="ready"
    local message="AI Chat Builder session initialized"
    
    if [[ "$missing_count" -gt 2 ]]; then
        status="partial"
        message="AI Chat Builder initialized with limited agent availability"
    fi
    
    log "INFO" "Session initialization complete - Status: ${status}"
    
    # Build hints array for JSON output
    local hints_array=()
    while IFS= read -r line; do
        if [[ "$line" == HINT:* ]]; then
            hints_array+=("\"${line#HINT:}\"")
        fi
    done <<< "$hints_data"
    
    local hints_json="[]"
    [[ ${#hints_array[@]} -gt 0 ]] && hints_json="[$(IFS=,; echo "${hints_array[*]}")]"
    
    # Output JSON for Claude Code
    cat << EOF
{
    "status": "${status}",
    "message": "${message}",
    "session_id": "${SESSION_ID}",
    "report_file": "${report_file}",
    "hints": ${hints_json}
}
EOF
    
    exit 0
}

# Run main function
main "$@"
