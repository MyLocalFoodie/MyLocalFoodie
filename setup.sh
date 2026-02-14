#!/usr/bin/env bash
# ============================================================================
#                              setup.sh
#          Automated Setup Script for MyLocalFoodie (Le Repertoire)
# ============================================================================
#
# Production-ready setup script that automates the complete development
# environment configuration for the MyLocalFoodie Flask application.
#
# Features:
#   - Platform detection (Linux, macOS, WSL)
#   - Prerequisite validation (Python, Node.js, MongoDB, Redis)
#   - Virtual environment creation and dependency installation
#   - Environment file generation with secure secret key generation
#   - Tailwind CSS build pipeline
#   - Configuration validation and health checks
#   - CI registry gate execution
#   - Idempotent execution (safe to re-run)
#   - Non-interactive mode for CI/CD pipelines
#
# Usage:
#   chmod +x setup.sh
#   ./setup.sh                  # Interactive setup
#   ./setup.sh --ci             # Non-interactive CI mode
#   ./setup.sh --skip-services  # Skip MongoDB/Redis service checks
#   ./setup.sh --help           # Show usage information
#
# ============================================================================

set -euo pipefail

# ============================================================================
# Constants
# ============================================================================

readonly SCRIPT_NAME="$(basename "$0")"
readonly SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
readonly PROJECT_ROOT="$SCRIPT_DIR"
readonly VENV_DIR="$PROJECT_ROOT/.venv"
readonly LOG_FILE="$PROJECT_ROOT/.setup.log"
readonly ENV_FILE="$PROJECT_ROOT/.env"
readonly ENV_EXAMPLE="$PROJECT_ROOT/.env.example"
readonly REQUIREMENTS_FILE="$PROJECT_ROOT/requirements.txt"
readonly PACKAGE_JSON="$PROJECT_ROOT/package.json"

# Version requirements
readonly MIN_PYTHON_MAJOR=3
readonly MIN_PYTHON_MINOR=8
readonly MIN_NODE_MAJOR=14

# Exit codes
readonly EXIT_SUCCESS=0
readonly EXIT_GENERAL_ERROR=1
readonly EXIT_PREREQ_MISSING=2
readonly EXIT_DEPENDENCY_FAIL=3
readonly EXIT_CONFIG_FAIL=4

# ============================================================================
# Runtime Configuration (overridable via flags)
# ============================================================================

CI_MODE=false
SKIP_SERVICES=false
SKIP_TESTS=false
SKIP_CSS_BUILD=false
FORCE_REINSTALL=false
VERBOSE=false

# ============================================================================
# Terminal Colors & Formatting
# ============================================================================

if [[ -t 1 ]] && command -v tput &>/dev/null; then
    readonly RED="$(tput setaf 1)"
    readonly GREEN="$(tput setaf 2)"
    readonly YELLOW="$(tput setaf 3)"
    readonly BLUE="$(tput setaf 4)"
    readonly MAGENTA="$(tput setaf 5)"
    readonly CYAN="$(tput setaf 6)"
    readonly BOLD="$(tput bold)"
    readonly DIM="$(tput dim)"
    readonly RESET="$(tput sgr0)"
else
    readonly RED=""
    readonly GREEN=""
    readonly YELLOW=""
    readonly BLUE=""
    readonly MAGENTA=""
    readonly CYAN=""
    readonly BOLD=""
    readonly DIM=""
    readonly RESET=""
fi

# ============================================================================
# Logging Functions
# ============================================================================

_log() {
    local level="$1"
    shift
    local timestamp
    timestamp="$(date '+%Y-%m-%d %H:%M:%S')"
    echo "[$timestamp] [$level] $*" >> "$LOG_FILE"
}

info() {
    echo "${GREEN}[INFO]${RESET} $*"
    _log "INFO" "$*"
}

warn() {
    echo "${YELLOW}[WARN]${RESET} $*" >&2
    _log "WARN" "$*"
}

error() {
    echo "${RED}[ERROR]${RESET} $*" >&2
    _log "ERROR" "$*"
}

step() {
    echo ""
    echo "${BLUE}${BOLD}==>${RESET} ${BOLD}$*${RESET}"
    _log "STEP" "$*"
}

substep() {
    echo "    ${CYAN}-->$RESET $*"
    _log "SUBSTEP" "$*"
}

success() {
    echo "${GREEN}${BOLD}[OK]${RESET} $*"
    _log "SUCCESS" "$*"
}

debug() {
    if [[ "$VERBOSE" == true ]]; then
        echo "${DIM}[DEBUG] $*${RESET}"
    fi
    _log "DEBUG" "$*"
}

# ============================================================================
# Cleanup & Error Handling
# ============================================================================

cleanup() {
    local exit_code=$?
    if [[ $exit_code -ne 0 ]]; then
        echo ""
        error "Setup failed with exit code $exit_code"
        error "Check the log file for details: $LOG_FILE"
    fi
    return $exit_code
}

trap cleanup EXIT

# ============================================================================
# Usage & Help
# ============================================================================

usage() {
    cat <<EOF
${BOLD}Usage:${RESET} $SCRIPT_NAME [OPTIONS]

${BOLD}Automated setup script for the MyLocalFoodie application.${RESET}

${BOLD}Options:${RESET}
  --ci                Non-interactive mode for CI/CD pipelines
  --skip-services     Skip MongoDB and Redis service checks
  --skip-tests        Skip running the test suite
  --skip-css          Skip the Tailwind CSS build step
  --force-reinstall   Remove and recreate the virtual environment
  --verbose           Enable verbose/debug output
  -h, --help          Show this help message

${BOLD}Examples:${RESET}
  $SCRIPT_NAME                          # Full interactive setup
  $SCRIPT_NAME --ci                     # CI/CD pipeline setup
  $SCRIPT_NAME --skip-services          # Skip service checks (use cloud DB)
  $SCRIPT_NAME --force-reinstall        # Clean reinstall of all dependencies

${BOLD}Environment Variables:${RESET}
  PYTHON_BIN          Override Python binary (default: auto-detect)
  NODE_BIN            Override Node.js binary (default: auto-detect)
  SKIP_ENV_GENERATION Skip .env file generation (default: false)

EOF
}

# ============================================================================
# Argument Parsing
# ============================================================================

parse_args() {
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --ci)
                CI_MODE=true
                shift
                ;;
            --skip-services)
                SKIP_SERVICES=true
                shift
                ;;
            --skip-tests)
                SKIP_TESTS=true
                shift
                ;;
            --skip-css)
                SKIP_CSS_BUILD=true
                shift
                ;;
            --force-reinstall)
                FORCE_REINSTALL=true
                shift
                ;;
            --verbose)
                VERBOSE=true
                shift
                ;;
            -h|--help)
                usage
                exit "$EXIT_SUCCESS"
                ;;
            *)
                error "Unknown option: $1"
                usage
                exit "$EXIT_GENERAL_ERROR"
                ;;
        esac
    done
}

# ============================================================================
# Platform Detection
# ============================================================================

detect_platform() {
    step "Detecting platform"

    local os_type
    os_type="$(uname -s)"

    case "$os_type" in
        Linux*)
            if grep -qi microsoft /proc/version 2>/dev/null; then
                PLATFORM="wsl"
                substep "Platform: Windows Subsystem for Linux (WSL)"
            else
                PLATFORM="linux"
                substep "Platform: Linux"
            fi
            ;;
        Darwin*)
            PLATFORM="macos"
            substep "Platform: macOS"
            ;;
        CYGWIN*|MINGW*|MSYS*)
            PLATFORM="windows"
            substep "Platform: Windows (Git Bash/MSYS)"
            ;;
        *)
            PLATFORM="unknown"
            warn "Unknown platform: $os_type - proceeding with defaults"
            ;;
    esac

    substep "Architecture: $(uname -m)"
    substep "Kernel: $(uname -r)"
}

# ============================================================================
# Prerequisite Checks
# ============================================================================

find_python() {
    local candidates=("python3" "python")

    if [[ -n "${PYTHON_BIN:-}" ]]; then
        candidates=("$PYTHON_BIN")
    fi

    for cmd in "${candidates[@]}"; do
        if command -v "$cmd" &>/dev/null; then
            local version_output
            version_output="$("$cmd" --version 2>&1)"
            local major minor
            major="$(echo "$version_output" | grep -oP '\d+' | head -1)"
            minor="$(echo "$version_output" | grep -oP '\d+' | head -2 | tail -1)"

            if [[ "$major" -ge "$MIN_PYTHON_MAJOR" ]] && [[ "$minor" -ge "$MIN_PYTHON_MINOR" ]]; then
                PYTHON_CMD="$cmd"
                PYTHON_VERSION="$major.$minor"
                return 0
            fi
        fi
    done

    return 1
}

find_node() {
    local candidates=("node" "nodejs")

    if [[ -n "${NODE_BIN:-}" ]]; then
        candidates=("$NODE_BIN")
    fi

    for cmd in "${candidates[@]}"; do
        if command -v "$cmd" &>/dev/null; then
            local version_output
            version_output="$("$cmd" --version 2>&1 | tr -d 'v')"
            local major
            major="$(echo "$version_output" | cut -d. -f1)"

            if [[ "$major" -ge "$MIN_NODE_MAJOR" ]]; then
                NODE_CMD="$cmd"
                NODE_VERSION="$version_output"
                return 0
            fi
        fi
    done

    return 1
}

check_prerequisites() {
    step "Checking prerequisites"
    local missing=()

    # Python
    if find_python; then
        success "Python $PYTHON_VERSION found ($PYTHON_CMD)"
    else
        missing+=("Python ${MIN_PYTHON_MAJOR}.${MIN_PYTHON_MINOR}+")
        error "Python ${MIN_PYTHON_MAJOR}.${MIN_PYTHON_MINOR}+ not found"
    fi

    # Node.js
    if find_node; then
        success "Node.js $NODE_VERSION found ($NODE_CMD)"
    else
        missing+=("Node.js ${MIN_NODE_MAJOR}+")
        error "Node.js ${MIN_NODE_MAJOR}+ not found"
    fi

    # npm
    if command -v npm &>/dev/null; then
        local npm_version
        npm_version="$(npm --version 2>&1)"
        success "npm $npm_version found"
    else
        missing+=("npm")
        error "npm not found"
    fi

    # pip (will be in venv, but check system availability)
    if "$PYTHON_CMD" -m pip --version &>/dev/null 2>&1; then
        success "pip available via $PYTHON_CMD -m pip"
    else
        missing+=("pip")
        error "pip not found (required for dependency installation)"
    fi

    # Git
    if command -v git &>/dev/null; then
        local git_version
        git_version="$(git --version | grep -oP '[\d.]+')"
        success "git $git_version found"
    else
        missing+=("git")
        error "git not found"
    fi

    # Optional: MongoDB
    if [[ "$SKIP_SERVICES" == false ]]; then
        if command -v mongod &>/dev/null || command -v mongosh &>/dev/null; then
            success "MongoDB tools detected"
        else
            warn "MongoDB not found locally (set USE_CLOUD_DB=true in .env for Atlas)"
        fi

        # Optional: Redis
        if command -v redis-cli &>/dev/null; then
            success "Redis CLI detected"
        else
            warn "Redis CLI not found (some caching features will be unavailable)"
        fi
    else
        substep "Skipping service checks (--skip-services)"
    fi

    # Optional: Tesseract (for OCR/PDF processing)
    if command -v tesseract &>/dev/null; then
        success "Tesseract OCR detected"
    else
        debug "Tesseract OCR not found (optional: needed for PDF processing)"
    fi

    if [[ ${#missing[@]} -gt 0 ]]; then
        echo ""
        error "Missing required prerequisites: ${missing[*]}"
        error "Please install the missing tools and re-run this script."
        exit "$EXIT_PREREQ_MISSING"
    fi

    success "All required prerequisites satisfied"
}

# ============================================================================
# Virtual Environment Management
# ============================================================================

setup_venv() {
    step "Setting up Python virtual environment"

    if [[ "$FORCE_REINSTALL" == true ]] && [[ -d "$VENV_DIR" ]]; then
        substep "Removing existing virtual environment (--force-reinstall)"
        rm -rf "$VENV_DIR"
    fi

    if [[ -d "$VENV_DIR" ]]; then
        substep "Virtual environment already exists at $VENV_DIR"
        # Validate the venv is functional
        if [[ -x "$VENV_DIR/bin/python" ]]; then
            local venv_python_version
            venv_python_version="$("$VENV_DIR/bin/python" --version 2>&1)"
            substep "Existing venv Python: $venv_python_version"
            success "Virtual environment validated"
            return 0
        else
            warn "Existing virtual environment is corrupt - recreating"
            rm -rf "$VENV_DIR"
        fi
    fi

    substep "Creating virtual environment with $PYTHON_CMD"
    "$PYTHON_CMD" -m venv "$VENV_DIR"

    if [[ ! -x "$VENV_DIR/bin/python" ]]; then
        error "Failed to create virtual environment"
        exit "$EXIT_DEPENDENCY_FAIL"
    fi

    # Upgrade pip, setuptools, wheel inside the venv
    substep "Upgrading pip, setuptools, and wheel"
    "$VENV_DIR/bin/python" -m pip install --upgrade pip setuptools wheel --quiet 2>&1 | tail -1 || true

    success "Virtual environment created at $VENV_DIR"
}

# ============================================================================
# Python Dependency Installation
# ============================================================================

install_python_deps() {
    step "Installing Python dependencies"

    if [[ ! -f "$REQUIREMENTS_FILE" ]]; then
        error "requirements.txt not found at $REQUIREMENTS_FILE"
        exit "$EXIT_DEPENDENCY_FAIL"
    fi

    local pip_cmd="$VENV_DIR/bin/pip"

    substep "Installing from requirements.txt ($(wc -l < "$REQUIREMENTS_FILE") entries)"

    local pip_args=(install -r "$REQUIREMENTS_FILE")
    if [[ "$VERBOSE" == true ]]; then
        "$pip_cmd" "${pip_args[@]}" 2>&1 | tee -a "$LOG_FILE"
    else
        "$pip_cmd" "${pip_args[@]}" --quiet 2>&1 | tee -a "$LOG_FILE"
    fi

    local pip_exit=${PIPESTATUS[0]}
    if [[ $pip_exit -ne 0 ]]; then
        error "Python dependency installation failed (exit code: $pip_exit)"
        error "Run with --verbose for detailed output"
        exit "$EXIT_DEPENDENCY_FAIL"
    fi

    # Verify critical packages
    local critical_packages=("flask" "mongoengine" "redis" "openai" "gunicorn" "pytest")
    local verify_failed=false

    substep "Verifying critical packages"
    for pkg in "${critical_packages[@]}"; do
        if "$VENV_DIR/bin/python" -c "import $pkg" 2>/dev/null; then
            debug "  Verified: $pkg"
        else
            warn "  Failed to import: $pkg"
            verify_failed=true
        fi
    done

    if [[ "$verify_failed" == true ]]; then
        warn "Some critical packages could not be verified"
    else
        success "All critical Python packages verified"
    fi

    success "Python dependencies installed ($(${pip_cmd} list --format=columns 2>/dev/null | tail -n +3 | wc -l) packages)"
}

# ============================================================================
# Node.js Dependency Installation
# ============================================================================

install_node_deps() {
    step "Installing Node.js dependencies"

    if [[ ! -f "$PACKAGE_JSON" ]]; then
        warn "package.json not found - skipping Node.js dependencies"
        return 0
    fi

    cd "$PROJECT_ROOT"

    if [[ -d "$PROJECT_ROOT/node_modules" ]] && [[ "$FORCE_REINSTALL" == false ]]; then
        substep "node_modules already exists - running npm install for updates"
    fi

    local npm_args=(install)
    if [[ "$CI_MODE" == true ]]; then
        npm_args=(ci)
    fi

    substep "Running npm ${npm_args[*]}"
    if [[ "$VERBOSE" == true ]]; then
        npm "${npm_args[@]}" 2>&1 | tee -a "$LOG_FILE"
    else
        npm "${npm_args[@]}" --silent 2>&1 | tee -a "$LOG_FILE"
    fi

    local npm_exit=${PIPESTATUS[0]}
    if [[ $npm_exit -ne 0 ]]; then
        error "Node.js dependency installation failed (exit code: $npm_exit)"
        exit "$EXIT_DEPENDENCY_FAIL"
    fi

    success "Node.js dependencies installed"
}

# ============================================================================
# Environment File Configuration
# ============================================================================

generate_secret_key() {
    "$VENV_DIR/bin/python" -c "import secrets; print(secrets.token_urlsafe(64))"
}

setup_env_file() {
    step "Configuring environment"

    if [[ "${SKIP_ENV_GENERATION:-false}" == "true" ]]; then
        substep "Skipping .env generation (SKIP_ENV_GENERATION=true)"
        return 0
    fi

    if [[ -f "$ENV_FILE" ]]; then
        substep ".env file already exists"
        if [[ "$CI_MODE" == true ]]; then
            substep "CI mode: keeping existing .env"
            success "Environment configuration preserved"
            return 0
        fi

        # In interactive mode, ask the user
        echo ""
        echo "    ${YELLOW}An .env file already exists.${RESET}"
        echo "    Overwriting will reset all environment variables."
        echo ""
        read -rp "    Overwrite existing .env? [y/N] " overwrite_choice
        if [[ "${overwrite_choice,,}" != "y" ]]; then
            substep "Keeping existing .env file"
            success "Environment configuration preserved"
            return 0
        fi
        # Back up existing .env
        local backup_name=".env.backup.$(date '+%Y%m%d_%H%M%S')"
        cp "$ENV_FILE" "$PROJECT_ROOT/$backup_name"
        substep "Backed up existing .env to $backup_name"
    fi

    if [[ ! -f "$ENV_EXAMPLE" ]]; then
        error ".env.example not found - cannot generate .env"
        exit "$EXIT_CONFIG_FAIL"
    fi

    substep "Generating .env from .env.example"
    cp "$ENV_EXAMPLE" "$ENV_FILE"

    # Generate and inject secure secret keys
    substep "Generating secure secret keys"
    local secret_key
    local jwt_secret_key
    local password_pepper
    secret_key="$(generate_secret_key)"
    jwt_secret_key="$(generate_secret_key)"
    password_pepper="$(generate_secret_key)"

    # Use platform-appropriate sed
    local sed_i_flag
    if [[ "$PLATFORM" == "macos" ]]; then
        sed_i_flag=(-i '')
    else
        sed_i_flag=(-i)
    fi

    # Replace placeholder values with generated secrets
    sed "${sed_i_flag[@]}" "s|^SECRET_KEY=.*|SECRET_KEY=${secret_key}|" "$ENV_FILE"
    sed "${sed_i_flag[@]}" "s|^JWT_SECRET_KEY=.*|JWT_SECRET_KEY=${jwt_secret_key}|" "$ENV_FILE"
    sed "${sed_i_flag[@]}" "s|^PASSWORD_PEPPER=.*|PASSWORD_PEPPER=${password_pepper}|" "$ENV_FILE"

    substep "Secure keys generated and injected"
    substep "SECRET_KEY: ${secret_key:0:8}...${secret_key: -4} (${#secret_key} chars)"
    substep "JWT_SECRET_KEY: ${jwt_secret_key:0:8}...${jwt_secret_key: -4} (${#jwt_secret_key} chars)"

    # Set file permissions (readable only by owner)
    chmod 600 "$ENV_FILE"
    substep "Set .env file permissions to 600 (owner read/write only)"

    success "Environment file configured with secure defaults"
    echo ""
    echo "    ${YELLOW}${BOLD}IMPORTANT:${RESET} Edit ${CYAN}.env${RESET} to configure:"
    echo "    ${DIM}- MongoDB connection URI (MONGODB_URI)${RESET}"
    echo "    ${DIM}- Redis connection details${RESET}"
    echo "    ${DIM}- OpenAI API key (OPENAI_API_KEY)${RESET}"
    echo "    ${DIM}- Google OAuth credentials${RESET}"
    echo ""
}

# ============================================================================
# Tailwind CSS Build
# ============================================================================

build_css() {
    step "Building Tailwind CSS"

    if [[ "$SKIP_CSS_BUILD" == true ]]; then
        substep "Skipping CSS build (--skip-css)"
        return 0
    fi

    if [[ ! -f "$PROJECT_ROOT/tailwind.config.js" ]]; then
        warn "tailwind.config.js not found - skipping CSS build"
        return 0
    fi

    if [[ ! -d "$PROJECT_ROOT/node_modules" ]]; then
        warn "node_modules not found - skipping CSS build"
        return 0
    fi

    substep "Running: npm run build:css"
    cd "$PROJECT_ROOT"
    if npm run build:css 2>&1 | tee -a "$LOG_FILE"; then
        success "Tailwind CSS built successfully"
    else
        warn "CSS build failed (non-critical) - the application will still work"
        warn "Run 'npm run build:css' manually to fix"
    fi
}

# ============================================================================
# Configuration Validation
# ============================================================================

validate_configuration() {
    step "Validating configuration"

    # Check .env file exists and has content
    if [[ -f "$ENV_FILE" ]]; then
        local env_lines
        env_lines="$(grep -cv '^\s*#\|^\s*$' "$ENV_FILE" 2>/dev/null || echo 0)"
        substep ".env file: $env_lines active configuration entries"
    else
        warn ".env file not found - application may not start correctly"
    fi

    # Validate Python can import the app
    substep "Validating application import"
    if "$VENV_DIR/bin/python" -c "
import sys
sys.path.insert(0, '$PROJECT_ROOT')
from app.config.base_config import get_config
config = get_config('development')
print(f'Config class: {config.__name__}')
print(f'Debug: {config.DEBUG}')
print(f'Testing: {config.TESTING}')
" 2>&1; then
        success "Application configuration validated"
    else
        warn "Application configuration validation failed"
        warn "This may be due to missing service connections (MongoDB, Redis)"
    fi

    # Run CI registry gate if available
    if [[ -f "$PROJECT_ROOT/ci/registry_gate.py" ]]; then
        substep "Running CI registry gate"
        if "$VENV_DIR/bin/python" "$PROJECT_ROOT/ci/registry_gate.py" 2>&1 | tee -a "$LOG_FILE"; then
            success "Registry gate passed"
        else
            warn "Registry gate check produced warnings (non-critical)"
        fi
    fi
}

# ============================================================================
# Test Execution
# ============================================================================

run_tests() {
    step "Running test suite"

    if [[ "$SKIP_TESTS" == true ]]; then
        substep "Skipping tests (--skip-tests)"
        return 0
    fi

    if [[ ! -d "$PROJECT_ROOT/tests" ]]; then
        warn "tests/ directory not found - skipping test execution"
        return 0
    fi

    substep "Running pytest with test configuration"
    cd "$PROJECT_ROOT"
    if "$VENV_DIR/bin/python" -m pytest tests/ \
        --tb=short \
        -q \
        --no-header \
        2>&1 | tee -a "$LOG_FILE"; then
        success "All tests passed"
    else
        warn "Some tests failed - check output above for details"
        if [[ "$CI_MODE" == true ]]; then
            error "Test failures in CI mode are fatal"
            exit "$EXIT_GENERAL_ERROR"
        fi
    fi
}

# ============================================================================
# Directory Structure Validation
# ============================================================================

validate_directory_structure() {
    step "Validating project structure"

    local required_dirs=(
        "app"
        "app/api/v1/features"
        "app/config"
        "app/models"
        "app/registries"
        "templates"
        "static"
        "static/css"
        "static/js"
        "tests"
    )

    local missing_dirs=()
    for dir in "${required_dirs[@]}"; do
        if [[ -d "$PROJECT_ROOT/$dir" ]]; then
            debug "  Directory exists: $dir"
        else
            missing_dirs+=("$dir")
            warn "  Missing directory: $dir"
        fi
    done

    local required_files=(
        "run.py"
        "requirements.txt"
        "package.json"
        ".env.example"
        "app/__init__.py"
        "app/config/base_config.py"
        "pytest.ini"
        "tailwind.config.js"
    )

    local missing_files=()
    for file in "${required_files[@]}"; do
        if [[ -f "$PROJECT_ROOT/$file" ]]; then
            debug "  File exists: $file"
        else
            missing_files+=("$file")
            warn "  Missing file: $file"
        fi
    done

    if [[ ${#missing_dirs[@]} -gt 0 ]] || [[ ${#missing_files[@]} -gt 0 ]]; then
        warn "Some expected project files/directories are missing"
    else
        success "Project structure validated"
    fi
}

# ============================================================================
# Create Required Directories
# ============================================================================

ensure_directories() {
    step "Ensuring required directories exist"

    local dirs_to_create=(
        "logs"
        ".claude/context"
        ".claude/context/sessions/in-progress"
        ".claude/context/sessions/completed"
        ".claude/summaries"
        ".claude/assessments"
    )

    for dir in "${dirs_to_create[@]}"; do
        if [[ ! -d "$PROJECT_ROOT/$dir" ]]; then
            mkdir -p "$PROJECT_ROOT/$dir"
            substep "Created: $dir"
        fi
    done

    # Create .gitkeep files to preserve empty directories
    for dir in "logs"; do
        local gitkeep="$PROJECT_ROOT/$dir/.gitkeep"
        if [[ ! -f "$gitkeep" ]]; then
            touch "$gitkeep"
        fi
    done

    success "Directory structure ready"
}

# ============================================================================
# Final Summary
# ============================================================================

print_summary() {
    local end_time
    end_time="$(date +%s)"
    local elapsed=$(( end_time - START_TIME ))
    local minutes=$(( elapsed / 60 ))
    local seconds=$(( elapsed % 60 ))

    echo ""
    echo "${GREEN}${BOLD}============================================================${RESET}"
    echo "${GREEN}${BOLD}         MyLocalFoodie Setup Complete${RESET}"
    echo "${GREEN}${BOLD}============================================================${RESET}"
    echo ""
    echo "  ${BOLD}Platform:${RESET}       $PLATFORM ($(uname -m))"
    echo "  ${BOLD}Python:${RESET}         $PYTHON_VERSION ($PYTHON_CMD)"
    echo "  ${BOLD}Node.js:${RESET}        $NODE_VERSION"
    echo "  ${BOLD}Virtual Env:${RESET}    $VENV_DIR"
    echo "  ${BOLD}Duration:${RESET}       ${minutes}m ${seconds}s"
    echo "  ${BOLD}Log File:${RESET}       $LOG_FILE"
    echo ""
    echo "${BOLD}  Quick Start:${RESET}"
    echo "  ${CYAN}  1.${RESET} Edit ${CYAN}.env${RESET} with your MongoDB URI and API keys"
    echo "  ${CYAN}  2.${RESET} Activate the virtual environment:"
    echo "       ${DIM}source .venv/bin/activate${RESET}"
    echo "  ${CYAN}  3.${RESET} Start the development server:"
    echo "       ${DIM}.venv/bin/python run.py${RESET}"
    echo ""
    echo "${BOLD}  Common Commands:${RESET}"
    echo "  ${DIM}  make run${RESET}          Start the development server"
    echo "  ${DIM}  make test${RESET}         Run the test suite"
    echo "  ${DIM}  make css-watch${RESET}    Watch and rebuild Tailwind CSS"
    echo "  ${DIM}  make lint${RESET}         Run code quality checks"
    echo "  ${DIM}  make clean${RESET}        Remove build artifacts"
    echo ""
    echo "${GREEN}${BOLD}============================================================${RESET}"
    echo ""
}

# ============================================================================
# Main Entry Point
# ============================================================================

main() {
    START_TIME="$(date +%s)"

    # Initialize log file
    echo "# MyLocalFoodie Setup Log - $(date)" > "$LOG_FILE"
    echo "# Command: $SCRIPT_NAME $*" >> "$LOG_FILE"
    echo "" >> "$LOG_FILE"

    parse_args "$@"

    echo ""
    echo "${MAGENTA}${BOLD}============================================================${RESET}"
    echo "${MAGENTA}${BOLD}      MyLocalFoodie - Automated Setup${RESET}"
    echo "${MAGENTA}${BOLD}============================================================${RESET}"
    echo "${DIM}  Version: 1.0.0 | $(date '+%Y-%m-%d %H:%M:%S')${RESET}"
    if [[ "$CI_MODE" == true ]]; then
        echo "${DIM}  Mode: CI/CD (non-interactive)${RESET}"
    else
        echo "${DIM}  Mode: Interactive${RESET}"
    fi
    echo ""

    # Execute setup pipeline
    detect_platform
    check_prerequisites
    validate_directory_structure
    ensure_directories
    setup_venv
    install_python_deps
    install_node_deps
    setup_env_file
    build_css
    validate_configuration
    run_tests
    print_summary

    exit "$EXIT_SUCCESS"
}

# Run main with all arguments
main "$@"
