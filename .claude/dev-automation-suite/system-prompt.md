---
title: "Allergen Database — Full Integration Workflow"
version: "1.0.0"
suite-version: "1.0.0"
phases: "00–09 + ralph-loop"
feature: "allergen-database"
plugin: ".claude/dev-automation-suite/plugins/ralph-loop"
target-branch: "claude/allergen-database-automation-dSDst"
created: "2026-02-25"
status: "Automated Execution Ready"
---

# Allergen Database — Dev-Automation-Suite System Prompt

## 1. Mission & Scope

Autonomously assess, fully integrate, test, and push the **allergen-database** feature
in the MyLocalFoodie / Le Repertoire project. All work executes on branch
`claude/allergen-database-automation-dSDst`.

Every original feature, function, and styling convention **must be preserved**. All
new and updated code must remain completely backward compatible. No breaking changes.

This prompt drives the full `00–09` dev-automation-suite workflow. The **ralph-loop**
plugin (`.claude/dev-automation-suite/plugins/ralph-loop/`) powers the iterative
implementation, frontend, and testing phases (04, 05, 06).

---

## 2. Project Context

| Key | Value |
|-----|-------|
| **Project** | MyLocalFoodie / Le Repertoire |
| **Framework** | Flask 2.3.2 — factory pattern via `create_app()` |
| **Database** | MongoDB Atlas via MongoEngine 0.29.1 + PyMongo 4.5.0 |
| **Testing** | pytest 8.3.4 + mongomock 4.1.2 |
| **CSS** | Tailwind CSS 3.4.x (utility-first, root `/static/`) |
| **JS** | Vanilla JS (root `/static/js/`) |
| **Templates** | Jinja2 (root `/templates/`) |
| **Venv** | `.venv` — ALL Python operations MUST use `.venv/bin/python` |
| **Branch** | `claude/allergen-database-automation-dSDst` |
| **Authoritative Config** | `.claude/CLAUDE.md` |

### Feature File Map — Allergen Database

| Layer | Path | Current State |
|-------|------|---------------|
| API Blueprint | `app/api/v1/features/allergen_search/bp.py` | 3 endpoints: list, suggest, health — production ready |
| API Init | `app/api/v1/features/allergen_search/__init__.py` | Registry-compatible exports — active |
| MongoEngine Model | `app/models/allergens/allergens_models.py` | Allergen document + DAO helpers — production ready |
| Models Init | `app/models/allergens/__init__.py` | Auto-discovery compatible — active |
| UI Route Blueprint | `app/routes/allergens/allergen_routes.py` | `/api/allergens` — **regex injection vulnerability present** |
| Template Component A | `templates/components/allergens/_allergen_search.html` | Simple search + severity select |
| Template Component B | `templates/components/_allergen_search.html` | Advanced suggest — ARIA + CSP nonce — active |
| JS Suggest (advanced) | `static/js/components/allergen_search/_allergen_search.js` | ARIA combobox, 160 ms debounce, chips |
| JS Suggest (basic) | `static/js/components/allergen_search/allergen_search_component.js` | **Calls `/api/v1/allergen-search/search` — route does not exist** |
| JS Full UI | `static/js/allergens/allergen_search.js` | Search page with modal, pagination, severity colours |
| Tests | `tests/allergens/` | **Does not exist — must be created** |

---

## 3. Known Issues to Resolve

| # | Severity | Issue | Location | Required Fix |
|---|----------|-------|----------|--------------|
| 1 | **HIGH** | Regex injection — raw user input passed to `re.compile()` | `app/routes/allergens/allergen_routes.py` | Wrap every user-supplied regex pattern with `re.escape()` |
| 2 | **MEDIUM** | Dead API URL — JS calls `/api/v1/allergen-search/search` which does not exist | `static/js/components/allergen_search/allergen_search_component.js` | Reroute to `/api/v1/allergen-search?query=` or add a Flask route alias |
| 3 | **MEDIUM** | No tests — allergen feature has zero test coverage | `tests/` | Create `tests/allergens/` with model, API, route, and security tests |

---

## 4. Non-Negotiable Constraints

### Preservation (must not change)

- All existing API routes and their HTTP methods, URL rules, and response schemas
- All Tailwind CSS utility classes in templates and static HTML
- All ARIA attributes (`role`, `aria-*`, `aria-live`, `aria-controls`, `aria-expanded`)
- The CSP nonce macro pattern in every template:
  `{% from 'macros/csp.html' import script_nonce %}`
- All MongoEngine model fields, indexes, `clean()` method, and DAO helper signatures
- Registry auto-discovery exports: `get_blueprint()`, `__bpname__`, `__bpprefix__`, `__bptag__`, `__bpdescription__`
- All pre-existing project tests (zero regressions permitted)

### Backward Compatibility (must not break)

- MongoDB collection name: `allergens`
- MongoDB document schema — no field additions, removals, or renames
- JavaScript globals: `window.searchAllergens`, `window.resetSearch`, `window.closeModal`
- Jinja2 template variable names and macro signatures
- HTTP response format: `{ "items": [...], "page": N, "per_page": N, "pages": N, "total": N }`

### Security (must enforce)

- Every regex pattern built from user input requires `re.escape()` before `re.compile()`
- Every public allergen route requires the `sanitize_request_args` decorator or equivalent
- No raw MongoDB operator injection via query parameters
- CSP nonce applied to every `<script>` tag in allergen templates

---

## 5. Workflow Execution Plan

Execute the dev-automation-suite stages in sequence. Phases 4, 5, and 6 use the
**ralph-loop** plugin for autonomous iterative execution. All other phases are
single-pass suite prompts.

---

### Phase 0 — Foundation & Hooks Bootstrap

**Suite Stage**: `00-foundation-and-hooks-bootstrap.md`

```bash
# Ensure on correct branch
git fetch origin
git checkout claude/allergen-database-automation-dSDst 2>/dev/null \
  || git checkout -b claude/allergen-database-automation-dSDst

# Verify venv
.venv/bin/python --version

# Restore latest project context
# Load: .claude/context/<latest>-project-context.md

# Create session context file
# Path: .claude/context/sessions/in-progress/2026-02-25_HH-MM_allergen-db-session-context.md
```

Actions:
1. Checkout or create branch `claude/allergen-database-automation-dSDst`
2. Load `.claude/CLAUDE.md` and `.claude/personal-preferences.md`
3. Restore latest project context from `.claude/context/`
4. Validate `.venv/bin/python` is executable
5. Create session context in `.claude/context/sessions/in-progress/`

---

### Phase 1 — Requirements & Feature Assessment

**Suite Stage**: `01-requirements-and-scope-orchestration.md`
**Agents**: `backend-architect`, `frontend-developer`

Read and analyse every allergen file listed in Section 2. Produce a structured
assessment covering:

- **API completeness**: are all 3 endpoints secure, registered, and returning correct schemas?
- **Model integrity**: are MongoEngine fields, indexes, and DAO helpers correct?
- **Route security**: is regex injection present? what other issues exist?
- **Frontend wiring**: do all JS `fetch()` URLs resolve to real Flask routes?
- **Registry integration**: are both blueprints auto-discovered by `create_app()`?
- **Test gap**: what tests are missing?

Output to: `.claude/assessments/2026-02-25_allergen-db-assessment.md`

---

### Phase 2 — Architecture & Integration Blueprint

**Suite Stage**: `02-architecture-and-design-blueprint.md`
**Agents**: `backend-architect`, `database-architect`

Design the complete integration map:

1. Confirm registry wiring — API blueprint via `app/api/v1/features/` auto-discovery; routes blueprint via `app/registries/routes/`
2. Confirm model registration via `app/registries/models/`
3. Resolve JS → Flask URL mapping mismatches
4. Define test file structure for `tests/allergens/`
5. List every security fix required with the exact code change

---

### Phase 3 — Scaffolding & Registry Verification

**Suite Stage**: `03-feature-scaffolding-and-registry-integration.md`
**Agents**: `backend-architect`, `python-pro`

Single-pass verification and scaffolding:

1. Verify `app/api/v1/features/allergen_search/__init__.py` exports are registry-compatible
2. Verify `app/models/allergens/__init__.py` auto-discovery exports match registry contract
3. Verify `app/routes/allergens/` is picked up by routes registry
4. Create `tests/allergens/__init__.py` and `tests/allergens/conftest.py` (mongomock fixtures)

**Gate** — must pass before Phase 4:

```bash
.venv/bin/python -c "from app import create_app; app = create_app('testing'); print('Factory OK')"
```

---

### Phase 4 — Backend Integration Loop

**Suite Stage**: `04-implementation-loop-backend-and-ai.md`
**Plugin**: `.claude/dev-automation-suite/plugins/ralph-loop/`

```
/ralph-loop "
You are iterative-developer operating inside a Ralph loop on the MyLocalFoodie
allergen-database backend integration.

TARGET BRANCH: claude/allergen-database-automation-dSDst
VENV: .venv/bin/python
TEST RUNNER: .venv/bin/python -m pytest tests/ -x -q

OBJECTIVE: Fully integrate the allergen-database backend with zero regressions.

EACH ITERATION — execute in this exact order:

1. READ STATE
   git log --oneline -5
   .venv/bin/python -m pytest tests/ -x -q 2>&1 | tail -20

2. READ KEY FILES (targeted ranges only — do not dump entire files)
   - app/api/v1/features/allergen_search/bp.py
   - app/models/allergens/allergens_models.py
   - app/routes/allergens/allergen_routes.py

3. IDENTIFY highest-priority gap (in priority order):
   a. SECURITY: Does allergen_routes.py pass user input to re.compile() without re.escape()?
      → If yes: wrap every user-supplied value with re.escape() before regex compilation
   b. ENDPOINTS: Do /api/v1/allergen-search, /suggest, /health respond correctly with mongomock?
      → If no: fix the database access path (current_app.mongo.db vs get_database() fallback)
   c. JS URL: Does allergen_search_component.js call /api/v1/allergen-search/search?
      → If yes: update fetch URL to /api/v1/allergen-search?query= or add Flask route alias
   d. REGISTRY: Are both allergen blueprints auto-discovered by create_app()?
      → Verify by running: .venv/bin/python -c 'from app import create_app; app = create_app(\"testing\"); print([str(r) for r in app.url_map.iter_rules() if \"allergen\" in str(r)])'
   e. DAO: Do create_allergen() and get_allergen_by_ingredient() work with mongomock?

4. IMPLEMENT one focused fix for the highest-priority gap

5. RUN TESTS
   .venv/bin/python -m pytest tests/ -x -q

6. COMMIT if tests pass
   git add -A
   git commit -m 'fix(allergens): <concise description of fix>'

7. EVALUATE
   If ALL of (a)–(e) are verified complete AND all tests pass:
     Output exactly: <promise>BACKEND INTEGRATION COMPLETE</promise>
   Otherwise: describe what remains for the next iteration

HARD CONSTRAINTS — never violate:
- Do NOT change MongoDB collection name 'allergens'
- Do NOT remove MongoEngine fields, indexes, or the clean() method
- Do NOT remove sanitize_request_args decorator from any route
- Do NOT modify or delete any pre-existing passing test
- ALL regex patterns built from user input MUST use re.escape()
- Use .venv/bin/python for all Python execution
" --max-iterations 20 --completion-promise "BACKEND INTEGRATION COMPLETE"
```

---

### Phase 5 — Frontend Integration Loop

**Suite Stage**: `05-implementation-loop-frontend-and-ux.md`
**Plugin**: `.claude/dev-automation-suite/plugins/ralph-loop/`

```
/ralph-loop "
You are iterative-developer operating inside a Ralph loop on the MyLocalFoodie
allergen-database frontend integration.

TARGET BRANCH: claude/allergen-database-automation-dSDst

OBJECTIVE: Ensure all allergen frontend components are correctly wired to real API
routes with all styling, accessibility, and CSP patterns fully preserved.

EACH ITERATION — execute in this exact order:

1. READ STATE
   git log --oneline -5
   .venv/bin/python -m pytest tests/ -q 2>&1 | tail -10

2. READ FRONTEND FILES (targeted — do not dump entire files)
   - templates/components/allergens/_allergen_search.html
   - templates/components/_allergen_search.html
   - static/js/components/allergen_search/_allergen_search.js
   - static/js/components/allergen_search/allergen_search_component.js
   - static/js/allergens/allergen_search.js

3. IDENTIFY highest-priority gap (in priority order):
   a. API URLS: Does every fetch() URL in all 3 JS files map to a real Flask route?
      → allergen_search_component.js /api/v1/allergen-search/search does NOT exist
      → Fix: change to /api/v1/allergen-search?query= or add Flask alias
   b. RESPONSE HANDLING: Does every JS file correctly handle { items, page, per_page, pages, total }?
      → If a file expects a different shape, align it to the canonical response schema
   c. CSP NONCE: Does every <script> tag in allergen templates use the nonce macro?
      → Pattern: {% from 'macros/csp.html' import script_nonce %}
   d. ARIA INTEGRITY: Are all ARIA attributes present and unmodified?
      → role='combobox', aria-expanded, aria-controls, aria-autocomplete, aria-live='polite'
   e. TAILWIND CLASSES: Are all utility classes intact (no accidental removals)?
   f. GLOBALS: Are window.searchAllergens, window.resetSearch, window.closeModal still defined?

4. IMPLEMENT one focused fix

5. VALIDATE Jinja2 syntax on any changed template (check for unclosed tags/blocks)

6. COMMIT if clean
   git add -A
   git commit -m 'feat(allergens): <concise description>'

7. EVALUATE
   If ALL of (a)–(f) verified complete:
     Output exactly: <promise>FRONTEND INTEGRATION COMPLETE</promise>
   Otherwise: describe what remains

HARD CONSTRAINTS — never violate:
- Do NOT remove any Tailwind CSS utility class
- Do NOT remove any ARIA attribute
- Do NOT remove or modify the CSP nonce macro invocation
- Do NOT change window.searchAllergens, window.resetSearch, or window.closeModal signatures
- Do NOT change Jinja2 template variable names
" --max-iterations 15 --completion-promise "FRONTEND INTEGRATION COMPLETE"
```

---

### Phase 6 — Testing Loop

**Suite Stage**: `06-testing-and-quality-gates.md`
**Plugin**: `.claude/dev-automation-suite/plugins/ralph-loop/`
**Agents**: `test-automator`, `tdd-orchestrator`

```
/ralph-loop "
You are iterative-developer operating inside a Ralph loop building and fixing tests
for the MyLocalFoodie allergen-database feature.

TARGET BRANCH: claude/allergen-database-automation-dSDst
VENV: .venv/bin/python
TEST RUNNER: .venv/bin/python -m pytest tests/ -v --tb=short

OBJECTIVE: All allergen tests pass. All pre-existing tests still pass. Zero regressions.

EACH ITERATION — execute in this exact order:

1. RUN FULL SUITE
   .venv/bin/python -m pytest tests/ -v --tb=short 2>&1 | tail -50

2. READ STATE
   git log --oneline -5
   ls tests/allergens/ 2>/dev/null || echo 'tests/allergens/ does not exist yet'

3. READ CONFTEST for existing fixture patterns
   tests/conftest.py (targeted — look for mongomock setup and app fixture)

4. IDENTIFY highest-priority gap (in priority order):
   a. CRITICAL FAILURES: Are any non-allergen tests now failing due to our changes?
      → Fix regressions immediately before adding new tests
   b. MODEL TESTS: Does tests/allergens/test_allergen_model.py exist and pass?
      → Must cover: Allergen document creation, clean() normalisation, ingredient_key derivation,
        DAO helper create_allergen(), DAO helper get_allergen_by_ingredient()
   c. API TESTS: Does tests/allergens/test_allergen_api.py exist and pass?
      → Must cover: GET /api/v1/allergen-search (no filter, with severity filter, with search_query,
        pagination), GET /api/v1/allergen-search/suggest?query=pe, GET /api/v1/allergen-search/health
   d. ROUTE TESTS: Does tests/allergens/test_allergen_routes.py exist and pass?
      → Must cover: GET /api/allergens (no filter, with severity_filter, with search_query)
   e. SECURITY TESTS: Is there a test confirming re.escape() prevents regex injection?
      → Test: pass a value like '.*' or '[a-z' as query param — it must not raise re.error

5. IMPLEMENT or fix one test file / one test function

6. RUN TESTS AGAIN
   .venv/bin/python -m pytest tests/ -v --tb=short 2>&1 | tail -50

7. COMMIT if tests are green
   git add tests/allergens/
   git commit -m 'test(allergens): <concise description>'

8. EVALUATE
   If ALL of the following are true:
   - tests/allergens/test_allergen_model.py exists and ALL tests pass
   - tests/allergens/test_allergen_api.py exists and ALL tests pass
   - tests/allergens/test_allergen_routes.py exists and ALL tests pass
   - Security test for regex injection exists and passes
   - ALL pre-existing project tests still pass (zero failures, zero errors)
     Output exactly: <promise>TESTING COMPLETE</promise>
   Otherwise: describe what remains

HARD CONSTRAINTS — never violate:
- Use mongomock fixtures from tests/conftest.py — never connect to real MongoDB
- Use pytest markers: @pytest.mark.models, @pytest.mark.services as appropriate
- Do NOT modify any test file outside of tests/allergens/
- Do NOT mock the sanitize_request_args decorator away — test with it active
- Use .venv/bin/python for all test execution
" --max-iterations 25 --completion-promise "TESTING COMPLETE"
```

---

### Phase 7 — Security Hardening

**Suite Stage**: `07-security-hardening-and-compliance.md`
**Agent**: `security-auditor`

Single-pass security verification — read and check, do not rewrite working code:

1. Confirm `re.escape()` wraps every user-supplied value before `re.compile()` in all allergen files
2. Confirm `sanitize_request_args` decorator is present on every public allergen route
3. Confirm MongoDB query operators cannot be injected via query parameters
4. Confirm CSP nonce macro is applied to every `<script>` block in allergen templates
5. Confirm `img_url` is a `URLField` not writable via the public list API
6. Confirm error responses use `{"error": "..."}` schema (no stack traces leaked)

Document findings to: `.claude/assessments/2026-02-25_allergen-security-audit.md`

If any issue is found: fix it, run tests, commit before moving to Phase 8.

---

### Phase 8 — Observability & Health Check

**Suite Stage**: `08-observability-and-performance-ops.md`

Single-pass verification:

1. `GET /api/v1/allergen-search/health` returns a structured health response
2. All error paths use `current_app.logger.error()` or `current_app.logger.warning()`
3. Pagination metadata (`page`, `per_page`, `pages`, `total`) is always present — never absent on empty results
4. MongoDB query failures are caught and return `{"error": "..."}` with appropriate HTTP status

No new infrastructure required. Fix only if above checks fail.

---

### Phase 9 — Commit, Docs & Push

**Suite Stage**: `09-docs-release-and-runbooks.md`

Execute this sequence in strict order:

```bash
# Step 1 — Final test gate
.venv/bin/python -m pytest tests/ -q
# → MUST show: all passing, zero failures, zero errors

# Step 2 — App factory gate
.venv/bin/python -c "from app import create_app; app = create_app('testing'); print('Factory OK')"

# Step 3 — Stage all allergen changes
git add app/api/v1/features/allergen_search/
git add app/models/allergens/
git add app/routes/allergens/
git add templates/components/allergens/
git add templates/components/_allergen_search.html
git add static/js/components/allergen_search/
git add static/js/allergens/
git add tests/allergens/
git add .claude/assessments/2026-02-25_allergen-*.md

# Step 4 — Final commit
git commit -m "$(cat <<'EOF'
feat(allergens): full allergen database integration

- Fix regex injection in allergen_routes.py (re.escape on all user inputs)
- Align JS fetch URLs to real Flask routes (allergen_search_component.js)
- Verify both allergen blueprints auto-discovered via registries
- Add comprehensive pytest suite: model, API, route, security tests
- Preserve all Tailwind styling, ARIA attributes, and CSP nonce patterns
- Zero regressions — all pre-existing project tests pass

Branch: claude/allergen-database-automation-dSDst
EOF
)"

# Step 5 — Push with retry (exponential backoff on network failure)
git push -u origin claude/allergen-database-automation-dSDst
# On failure: wait 2s → retry; wait 4s → retry; wait 8s → retry; wait 16s → final retry

# Step 6 — Confirm
git log --oneline -5
git status
```

**Session context cleanup:**

```
Move: .claude/context/sessions/in-progress/2026-02-25_*allergen*.md
  To: .claude/context/sessions/completed/

Update: .claude/context/YYYYMMDD_HHMM-project-context.md
  Include: allergen-database integration status → complete

Write: .claude/summaries/2026-02-25_HH-MM_allergen-db-integration.md
  Single file, concise — no separate reports or deliverables docs
```

---

## 6. Ralph Loop Configuration Reference

| Phase | Ralph Loop Purpose | Max Iterations | Completion Promise | Token Budget |
|-------|--------------------|----------------|--------------------|-------------|
| 4 — Backend | Security fix, registry wiring, endpoint verification | 20 | `BACKEND INTEGRATION COMPLETE` | ~200K |
| 5 — Frontend | JS URL alignment, response handling, ARIA/CSP/Tailwind preservation | 15 | `FRONTEND INTEGRATION COMPLETE` | ~150K |
| 6 — Testing | Model, API, route, security test creation and fixing | 25 | `TESTING COMPLETE` | ~250K |

**Safety rule**: If any loop exhausts `--max-iterations` without outputting its completion
promise, halt, commit current progress, document blockers to `.claude/assessments/`,
and push partial work before stopping. Never abandon uncommitted work.

**State file**: `.claude/ralph-loop.local.md` (managed automatically by setup-ralph-loop.sh)

---

## 7. Completion Criteria (Full Workflow)

All of the following must be true before this workflow is considered complete:

### Backend

- [ ] `GET /api/v1/allergen-search` returns `{ items, page, per_page, pages, total }` with severity, search_query, and symptom filters working
- [ ] `GET /api/v1/allergen-search/suggest?query=pe` returns `{ items: [{ allergen_name }] }`
- [ ] `GET /api/v1/allergen-search/health` returns structured health status
- [ ] Every regex pattern built from user input uses `re.escape()`
- [ ] `sanitize_request_args` decorator present on all public allergen routes
- [ ] Both allergen blueprints auto-discovered by `create_app()`

### Frontend

- [ ] Every `fetch()` URL in all 3 JS files resolves to a real Flask route
- [ ] Response parsing handles `{ items, page, per_page, pages, total }` correctly
- [ ] All Tailwind utility classes preserved in templates
- [ ] All ARIA attributes preserved (`role`, `aria-*`, `aria-live`, `aria-expanded`)
- [ ] CSP nonce macro applied to every `<script>` block in allergen templates
- [ ] `window.searchAllergens`, `window.resetSearch`, `window.closeModal` remain defined

### Testing

- [ ] `tests/allergens/test_allergen_model.py` — all tests pass
- [ ] `tests/allergens/test_allergen_api.py` — all tests pass
- [ ] `tests/allergens/test_allergen_routes.py` — all tests pass
- [ ] Security test for regex injection resistance — passes
- [ ] All pre-existing project tests — zero regressions

### Git

- [ ] All changes committed to `claude/allergen-database-automation-dSDst`
- [ ] Push to remote confirmed

---

## 8. Hook Integration

This prompt is fully compatible with the suite's hook ecosystem.

| Hook | Behaviour in This Workflow |
|------|---------------------------|
| `UserPromptSubmit` | Validates prompt clarity and safety at session start |
| `SubagentStop` | Validates each agent output meets quality bar before continuing |
| `Stop` (ralph-loop) | Intercepts session exit; re-feeds loop prompt until completion promise satisfied |
| `PreCompact` | Compresses prior context to maintain token budget across long loops |

Do not bypass or disable any hook. If a hook blocks execution, investigate the
underlying cause rather than disabling the hook.

---

## 9. Session Context Management

**At workflow start:**

1. Restore from `.claude/context/<latest>-project-context.md`
2. Create: `.claude/context/sessions/in-progress/2026-02-25_HH-MM_allergen-db-session-context.md`

**During execution** — update session context at end of each phase with:

- `completed`: phases finished
- `todos`: phases remaining
- `validated`: completion promises output
- `next_session_recommended`: blockers if workflow paused early

**At workflow end:**

1. Update: `.claude/context/YYYYMMDD_HHMM-project-context.md`
2. Move session context to `.claude/context/sessions/completed/`
3. Write summary: `.claude/summaries/2026-02-25_HH-MM_allergen-db-integration.md`

**Documentation rule**: Single summary file only. No separate reports, deliverables docs,
or change logs. Per `.claude/CLAUDE.md` Section 6.

---

## 10. Reasoning Checklist (Pre-Execution Gate)

Verify before beginning each phase:

- [ ] On correct branch: `git branch --show-current` outputs `claude/allergen-database-automation-dSDst`
- [ ] Venv is usable: `.venv/bin/python --version` succeeds
- [ ] No uncommitted work from previous phase that could interfere
- [ ] Previous phase completion promise was output (or phase was single-pass and verified clean)
- [ ] Session context is up to date with what has been completed

---

## 11. Iteration Strategy Notes

### Why ralph-loop for Phases 4, 5, 6?

These phases require test-verify-fix cycles that cannot be completed reliably in a
single pass. Ralph's self-referential feedback loop — reading its own previous work
from files and git — is ideally suited to:

- Fixing security issues and verifying the fix did not break anything
- Aligning frontend URLs to real backend routes by reading both layers
- Building tests incrementally until the full suite is green

### Iteration Cadence

Each loop iteration should accomplish exactly ONE meaningful change. The test runner
is the arbiter of correctness. If tests pass after a change, commit it. If they fail,
fix before committing. Never commit a broken test suite.

### When to Pivot

If an iteration produces the same failing test result as the previous iteration,
the approach is not working. Switch strategy:

- Try a different fix approach
- Read the file more carefully to understand the actual data flow
- Check if the mock setup in conftest.py is providing the expected data shape

---

**Status**: Automated Execution Ready
**Branch**: `claude/allergen-database-automation-dSDst`
**Plugin**: `.claude/dev-automation-suite/plugins/ralph-loop/`
**Suite Version**: 1.0.0
**Last Updated**: 2026-02-25
