# Session 007: Automated Execution Instructions
**Multi-Agent Phase-by-Phase Workflow for Claude Code**

---

## PHASE 0: Context Loading & Setup

**Read these files in exact sequence:**

```
1. M:\.claude\CLAUDE.md
2. M:\.claude\DIRECTORY_STRUCTURE.md  
3. M:\.claude\context\20251118_1630_project-context.md
4. M:\.claude\context\sessions\in-progress\20251118__0915_session-007-session-context.md
```

**Install Required Plugins:**

```bash
/plugin marketplace add wshobson/agents
/plugin install python-development
/plugin install backend-development
/plugin install frontend-mobile-development
/plugin install full-stack-orchestration
/plugin install llm-application-dev
/plugin install unit-testing
/plugin install security-scanning
/plugin install code-review-ai
/plugin install database-design
/plugin install debugging-toolkit
/plugin install error-debugging
/plugin install code-documentation
```

**Validation:** Confirm all context files loaded and all plugins installed successfully.

---

## PHASE 1: Maestro Chat Overhaul

**Execute Orchestration:**

```bash
/full-stack-orchestration:full-stack-feature "Maestro Chat UI modernization with global fonts, glassmorphism left-panel design, and OpenAI Responses API integration for 4 personas (Executive Chef, Operations Manager, Accountant, HR Manager). Implement modern typography, card-based persona selector, and validate all API endpoints with comprehensive error handling."
```

**Parallel Agent Coordination:**
- `frontend-developer` → Modernize UI (global fonts, left-panel styling, persona cards)
- `ai-engineer` + `prompt-engineer` → Fix OpenAI client, configure personas, validate API
- `backend-architect` + `python-pro` → Validate/fix API endpoints, conversation history
- `security-auditor` → Security scan, input sanitization, API key protection

**Validation Command:**

```bash
/code-review-ai:ai-review "Maestro Chat implementation"
```

**Success Criteria:**
- Global fonts applied across Maestro Chat interface
- Left-panel shows modern glassmorphism design with persona cards
- All 4 personas respond correctly to test queries
- OpenAI API integration functional with error handling
- No security vulnerabilities detected
- Tests generated and passing (>80% coverage)

---

## PHASE 2: Recipe Search Repair

**Execute Orchestration:**

```bash
/full-stack-orchestration:full-stack-feature "Recipe search functionality with venue/user/global filtering, recipe card display in right-panel with icons and type badges, pagination support, and NoSQL injection prevention. Fix broken search API, implement secure MongoDB queries, and ensure recipe icons load with fallback."
```

**Parallel Agent Coordination:**
- `database-architect` + `backend-security-coder` → Optimize MongoDB queries, add NoSQL injection prevention
- `backend-architect` + `python-pro` → Fix search API endpoint, implement all filters
- `frontend-developer` → Build search UI with filters, fix recipe card display and icons
- `security-auditor` → Comprehensive security hardening, validate authorization

**Security Hardening:**

```bash
/security-scanning:security-hardening --level comprehensive
```

**Test Generation:**

```bash
/unit-testing:test-generate app/api/v1/features/recipes/
```

**Validation Command:**

```bash
/code-review-ai:ai-review "Recipe search implementation"
```

**Success Criteria:**
- Recipe search returns results for venue/user/global filters
- Text search matches recipe names and descriptions
- Recipe cards display correctly with icons and fallback
- Type badges render properly
- NoSQL injection prevention validated
- Pagination functional
- Tests passing (>80% coverage)

---

## PHASE 3: Testing Infrastructure (OPTIONAL)

**Execute Test Suite Generation:**

```bash
/unit-testing:test-generate
```

**Tasks:**
- Create pytest directory structure (`tests/unit/`, `tests/integration/`, `tests/e2e/`)
- Generate comprehensive test suite for Maestro Chat and Recipe Search
- Create `conftest.py` with fixtures
- Configure `pytest.ini`
- Run full test suite with coverage report

**Coverage Report:**

```bash
pytest tests/ -v --cov=app --cov-report=html --cov-report=term
```

**Success Criteria:**
- Pytest infrastructure created
- Unit + integration tests generated
- All tests passing
- Code coverage >80%
- HTML coverage report generated

---

## FINAL: Documentation Update

**Execute Documentation Generation:**

```bash
/code-documentation:doc-generate
```

**Updates Required:**
- README.md (new features, usage instructions)
- API documentation (`docs/api/maestro-chat.md`, `docs/api/recipe-search.md`)
- CHANGELOG.md (Session 007 changes)
- Session completion document (`.claude/context/sessions/completed/20251118__0915_session-007-completed.md`)

---

## Execution Summary

**Command Sequence:**

```bash
# Phase 0: Setup
# (Read context files + install plugins)

# Phase 1: Maestro Chat
/full-stack-orchestration:full-stack-feature "Maestro Chat UI modernization with global fonts, glassmorphism left-panel design, and OpenAI Responses API integration for 4 personas (Executive Chef, Operations Manager, Accountant, HR Manager). Implement modern typography, card-based persona selector, and validate all API endpoints with comprehensive error handling."
/code-review-ai:ai-review "Maestro Chat implementation"

# Phase 2: Recipe Search
/full-stack-orchestration:full-stack-feature "Recipe search functionality with venue/user/global filtering, recipe card display in right-panel with icons and type badges, pagination support, and NoSQL injection prevention. Fix broken search API, implement secure MongoDB queries, and ensure recipe icons load with fallback."
/security-scanning:security-hardening --level comprehensive
/unit-testing:test-generate app/api/v1/features/recipes/
/code-review-ai:ai-review "Recipe search implementation"

# Phase 3: Testing (Optional)
/unit-testing:test-generate

# Final: Documentation
/code-documentation:doc-generate
```

**Session Complete When:**
- ✅ Maestro Chat modernized and functional
- ✅ Recipe search fully operational with all filters
- ✅ NoSQL injection prevention validated
- ✅ Test coverage >80%
- ✅ Documentation updated
- ✅ Zero P0 blockers remaining
