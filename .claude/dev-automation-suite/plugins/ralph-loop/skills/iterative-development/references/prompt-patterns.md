# Ralph Loop Prompt Patterns

A comprehensive library of proven prompt patterns for Ralph loop iterations, organized by development task type.

## Pattern Structure

Every effective Ralph loop prompt should include:

1. **Task description**: What needs to be built or fixed
2. **Requirements**: Specific, measurable acceptance criteria
3. **Iteration instructions**: What to do each iteration
4. **Verification steps**: How to check progress (tests, lint, build)
5. **Completion signal**: When to output the completion promise

## REST API Development

### Basic CRUD API

```markdown
Build a REST API for [RESOURCE] management.

Requirements:
- GET /api/[resources] - List with pagination (page, limit query params)
- POST /api/[resources] - Create with input validation
- GET /api/[resources]/:id - Get by ID with 404 handling
- PUT /api/[resources]/:id - Full update with validation
- DELETE /api/[resources]/:id - Soft delete
- Proper error responses (400, 404, 409, 500) with consistent format
- Unit tests for all endpoints (>80% coverage)

Each iteration:
1. Run existing tests to see current state
2. Identify the highest-priority gap
3. Implement ONE endpoint or feature
4. Write tests for what you implemented
5. Run full test suite
6. If all endpoints working AND tests passing AND coverage >80%:
   output <promise>API COMPLETE</promise>
```

**Recommended config**: `--max-iterations 30 --completion-promise "API COMPLETE"`

### API with Authentication

```markdown
Add JWT authentication to the existing API.

Requirements:
- POST /api/auth/register - User registration
- POST /api/auth/login - Returns JWT access + refresh tokens
- POST /api/auth/refresh - Refresh expired access token
- Auth middleware protecting all /api/ routes except auth endpoints
- Token expiry: access=15min, refresh=7days
- Tests for all auth flows including token expiry

Each iteration:
1. Run tests to see what works
2. Implement the next auth component
3. Add tests for that component
4. Verify all existing tests still pass
5. If full auth flow working with tests:
   output <promise>AUTH COMPLETE</promise>
```

**Recommended config**: `--max-iterations 25 --completion-promise "AUTH COMPLETE"`

## Testing Patterns

### Coverage Increase

```markdown
Increase test coverage for [MODULE] from [CURRENT]% to [TARGET]%.

Each iteration:
1. Run: [TEST_COMMAND] --coverage
2. Read coverage report - identify largest uncovered file
3. Write 2-3 tests targeting uncovered branches/functions
4. Run tests to verify they pass
5. Check new coverage percentage
6. If coverage >= [TARGET]%:
   output <promise>COVERAGE MET</promise>
```

**Recommended config**: `--max-iterations 20 --completion-promise "COVERAGE MET"`

### Test Suite Creation

```markdown
Create a comprehensive test suite for the existing [MODULE].

Files to test: [LIST FILES]

For each file, tests should cover:
- Happy path for all public functions
- Edge cases (empty input, null, boundaries)
- Error handling paths
- Integration between components

Each iteration:
1. List which files have tests and which don't
2. Pick the next untested file
3. Write thorough tests for that file
4. Run all tests to ensure they pass
5. If all listed files have tests AND all pass:
   output <promise>TEST SUITE COMPLETE</promise>
```

**Recommended config**: `--max-iterations 25 --completion-promise "TEST SUITE COMPLETE"`

## Refactoring Patterns

### Pattern Migration

```markdown
Refactor [MODULE] from [OLD_PATTERN] to [NEW_PATTERN].

Files: [LIST]

Rules:
- ALL existing tests must pass after EVERY change
- Refactor ONE file per iteration
- Update all callers of the refactored file
- Do NOT change behavior - only internal implementation

Each iteration:
1. Run full test suite (must pass before ANY changes)
2. Pick the next file to refactor
3. Apply the pattern change
4. Update all imports/callers
5. Run full test suite (must still pass)
6. If all files refactored AND all tests pass:
   output <promise>REFACTOR COMPLETE</promise>
```

**Recommended config**: `--max-iterations 20 --completion-promise "REFACTOR COMPLETE"`

### Code Cleanup

```markdown
Clean up [MODULE] addressing these issues:
- Remove unused imports and variables
- Fix all linting errors
- Add type annotations to public functions
- Extract duplicated code into shared utilities

Each iteration:
1. Run linter: [LINT_COMMAND]
2. Pick the file with the most issues
3. Fix all issues in that file
4. Run linter + tests
5. If zero lint errors AND all tests pass:
   output <promise>CLEANUP DONE</promise>
```

**Recommended config**: `--max-iterations 15 --completion-promise "CLEANUP DONE"`

## Bug Fix Patterns

### Systematic Debugging

```markdown
Fix: [BUG DESCRIPTION]

Symptoms:
- [SYMPTOM 1]
- [SYMPTOM 2]

Reproduction: [STEPS]

Each iteration:
1. Read relevant source files and error logs
2. If root cause not yet identified: add logging/assertions to narrow down
3. If root cause identified: implement fix
4. Run the reproduction steps / test case
5. If bug is fixed AND no regressions:
   output <promise>BUG FIXED</promise>
6. Otherwise: document findings for next iteration
```

**Recommended config**: `--max-iterations 15 --completion-promise "BUG FIXED"`

### Error Resolution

```markdown
Resolve all errors preventing [APPLICATION] from starting.

Current errors:
[PASTE ERROR OUTPUT]

Each iteration:
1. Attempt to start the application
2. Read the first error in the output
3. Fix that specific error
4. Restart and check for new errors
5. If application starts successfully:
   output <promise>APP RUNNING</promise>
```

**Recommended config**: `--max-iterations 20 --completion-promise "APP RUNNING"`

## Frontend Patterns

### Component Development

```markdown
Build a [COMPONENT] React component with these requirements:
- [REQUIREMENT 1]
- [REQUIREMENT 2]
- [REQUIREMENT 3]
- Responsive design (mobile, tablet, desktop)
- Accessibility (ARIA labels, keyboard navigation)
- Unit tests with React Testing Library

Each iteration:
1. Check current component state
2. Implement the next requirement
3. Add tests for that requirement
4. Run tests: [TEST_COMMAND]
5. If all requirements met AND tests pass:
   output <promise>COMPONENT COMPLETE</promise>
```

**Recommended config**: `--max-iterations 20 --completion-promise "COMPONENT COMPLETE"`

## Full-Stack Patterns

### Feature Implementation

```markdown
Implement [FEATURE] end-to-end.

Backend:
- [API ENDPOINTS]
- [BUSINESS LOGIC]
- [DATA MODEL]

Frontend:
- [UI COMPONENTS]
- [STATE MANAGEMENT]
- [API INTEGRATION]

Tests:
- Backend unit + integration tests
- Frontend component tests
- E2E test for the happy path

Each iteration:
1. Assess current state across backend, frontend, tests
2. Work on the area with the most critical gaps
3. Run all tests
4. If feature fully working with tests:
   output <promise>FEATURE COMPLETE</promise>
```

**Recommended config**: `--max-iterations 50 --completion-promise "FEATURE COMPLETE"`

## Anti-Patterns to Avoid

### Vague Completion Criteria
```markdown
# BAD - no measurable criteria
Make the code better and output <promise>DONE</promise> when satisfied.

# GOOD - specific, verifiable
Reduce function complexity below 10 for all functions in src/utils/.
Run: npx eslint --rule 'complexity: [error, 10]' src/utils/
If zero errors: output <promise>COMPLEXITY REDUCED</promise>
```

### Missing Iteration Instructions
```markdown
# BAD - no guidance on what to do each iteration
Build a REST API. Output <promise>DONE</promise> when complete.

# GOOD - clear iteration workflow
Each iteration:
1. Run tests to see current state
2. Identify highest-priority gap
3. Implement one focused improvement
4. Run tests to verify
5. If all criteria met: output promise
```

### No Safety Net
```markdown
# BAD - no max iterations
/ralph-loop "Optimize everything" --completion-promise "PERFECT"

# GOOD - bounded with reasonable limit
/ralph-loop "Optimize query performance" --completion-promise "BENCHMARKS MET" --max-iterations 25
```

## Choosing Iteration Limits

| Task Type | Recommended Limit | Rationale |
|-----------|------------------|-----------|
| Simple bug fix | 10-15 | Should converge quickly |
| Single endpoint | 10-15 | Well-scoped task |
| Full CRUD API | 25-35 | Multiple endpoints + tests |
| Test coverage boost | 15-25 | Incremental progress |
| Refactoring | 15-25 | One file per iteration |
| Full feature | 40-60 | Complex, multi-component |
| Greenfield project | 50-100 | Building from nothing |
