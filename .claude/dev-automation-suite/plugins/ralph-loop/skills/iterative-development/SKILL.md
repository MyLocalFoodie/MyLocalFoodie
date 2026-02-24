---
name: iterative-development
description: Master the Ralph Wiggum technique for self-referential AI development loops. Learn prompt crafting, iteration strategy, completion criteria design, and integration patterns for autonomous iterative development. Use when designing, configuring, or optimizing Ralph loop workflows.
---

# Iterative Development with Ralph Loops

Master the Ralph Wiggum technique for self-referential AI development loops - a methodology for continuous, autonomous iteration where the same prompt drives progressive improvement through file-based self-reference.

## When to Use This Skill

- Designing prompts for Ralph loop execution
- Configuring iteration limits and completion criteria
- Optimizing loop performance and convergence
- Integrating Ralph loops with the development automation suite workflow
- Troubleshooting stalled or infinite loops
- Planning autonomous development sessions

## Core Concepts

### 1. The Ralph Wiggum Technique

**Origin**: Pioneered by Geoffrey Huntley, named after the Simpsons character, embodying persistent iteration despite setbacks.

**Core mechanism:**
```bash
while :; do
  cat PROMPT.md | claude-code --continue
done
```

In the plugin implementation, this is achieved through a **Stop hook** that intercepts session exit and feeds the same prompt back, creating an in-session loop without external bash scripts.

**Self-reference**: Claude doesn't receive its own output as input. Instead, it sees its accumulated work in:
- Modified files in the working directory
- Git history showing previous changes
- Test results reflecting current state
- Build output showing current errors

### 2. Iteration Lifecycle

```
Iteration N:
  1. Receive prompt (same every time)
  2. Read current file state (sees work from iterations 1..N-1)
  3. Identify remaining work
  4. Make targeted changes
  5. Run verification (tests, lint, build)
  6. Try to exit
  7. Stop hook intercepts → feeds same prompt → Iteration N+1
```

### 3. Completion Mechanisms

**Completion Promise** (recommended):
```
<promise>TASK COMPLETE</promise>
```
- Must be output in Claude's response text
- Stop hook parses `<promise>` XML tags
- Exact string match against configured promise
- Must only be output when genuinely true

**Max Iterations** (safety net):
```bash
--max-iterations 50
```
- Hard stop regardless of completion state
- Always recommended as a fallback
- Prevents infinite loops on impossible tasks

### 4. State File Format

```markdown
---
active: true
iteration: 1
max_iterations: 50
completion_promise: "ALL TESTS PASSING"
started_at: "2025-01-15T10:30:00Z"
---

Your task prompt goes here...
```

Location: `.claude/ralph-loop.local.md`

## Prompt Design Patterns

### Pattern 1: Test-Driven Loop

The most reliable pattern - completion is verifiable by test execution.

```markdown
Implement a REST API for user management with the following requirements:

1. CRUD endpoints: GET /users, POST /users, GET /users/:id, PUT /users/:id, DELETE /users/:id
2. Input validation on all write endpoints
3. Error handling with proper HTTP status codes
4. Unit tests with >80% coverage

Workflow each iteration:
1. Check what exists (read files, run tests)
2. Identify the highest-priority gap
3. Implement ONE focused improvement
4. Run all tests
5. If all tests pass AND coverage >80%: output <promise>COMPLETE</promise>
6. Otherwise: describe what remains for next iteration
```

### Pattern 2: Progressive Build

Build features layer by layer with clear phase markers.

```markdown
Build a todo application with authentication.

Phase 1 - Data Layer:
- User model with email/password
- Todo model with title/completed/userId
- Database migrations

Phase 2 - Auth:
- Registration endpoint
- Login endpoint with JWT
- Auth middleware

Phase 3 - CRUD:
- Todo CRUD endpoints (protected)
- Input validation
- Pagination

Phase 4 - Tests:
- Unit tests for all models
- Integration tests for all endpoints
- Auth flow E2E test

Each iteration: check current phase, advance incrementally, run tests.
Output <promise>ALL PHASES COMPLETE</promise> when Phases 1-4 verified.
```

### Pattern 3: Bug Fix Loop

Persistent debugging that continues until the issue is resolved.

```markdown
Fix the authentication token refresh bug.

Symptoms:
- Users are logged out after exactly 1 hour
- Token refresh endpoint returns 401
- Error: "Token signature verification failed"

Each iteration:
1. Read relevant source files and test output
2. Identify the root cause or narrow it down
3. Apply a targeted fix
4. Run the auth test suite
5. If all auth tests pass: output <promise>BUG FIXED</promise>
6. Otherwise: document findings and hypothesis for next iteration
```

### Pattern 4: Coverage Ratchet

Incrementally increase test coverage.

```markdown
Increase test coverage for the payments module from 45% to 80%.

Each iteration:
1. Run coverage report: npm test -- --coverage --collectCoverageFrom='src/payments/**'
2. Identify the largest uncovered file or function
3. Write tests for 1-2 uncovered paths
4. Run tests to verify they pass
5. Check new coverage percentage
6. If coverage >= 80%: output <promise>COVERAGE TARGET MET</promise>
```

### Pattern 5: Refactoring Loop

Transform code while maintaining test integrity.

```markdown
Refactor the cache layer from callbacks to async/await.

Files to refactor:
- src/cache/redis-client.js
- src/cache/memory-cache.js
- src/cache/cache-manager.js
- All files importing from src/cache/

Each iteration:
1. Run all tests (establish baseline - they must pass)
2. Refactor ONE file from callbacks to async/await
3. Update all callers of that file
4. Run all tests again
5. If any test fails: fix before proceeding
6. If all cache files refactored AND all tests pass: output <promise>REFACTOR COMPLETE</promise>
```

## Integration with Development Automation Suite

### With Core Workflow Prompts

| Prompt | Ralph Loop Integration |
|--------|----------------------|
| **04-backend-ai** | Use Ralph for iterative implementation slices - each slice runs as a loop until its acceptance criteria are met |
| **05-frontend-ux** | Use Ralph for UI component development with visual/functional verification loops |
| **06-testing** | Use Ralph to iterate until coverage thresholds are met across all modules |
| **ST-logs-error** | Use Ralph for persistent error resolution that continues until the error is fixed |

### With Hook System

Ralph's Stop hook operates within the suite's hook chain:

```
Session Stop Event
  ├─ Suite Stop Hook: Multi-agent quality optimization
  ├─ Suite Stop Prompt: Workflow completion validation
  └─ Ralph Stop Hook: Loop continuation or completion
```

When Ralph blocks a stop, other hooks in the chain are not affected - Ralph's hook runs first and either allows exit or feeds the prompt back.

### Token Budget Considerations

| Loop Type | Per-Iteration Budget | Recommended Max Iterations | Total Budget |
|-----------|---------------------|---------------------------|-------------|
| Bug fix | 5-10K tokens | 10-20 | 50-200K |
| Feature build | 15-25K tokens | 20-50 | 300-1250K |
| Test coverage | 8-15K tokens | 15-30 | 120-450K |
| Refactoring | 10-20K tokens | 10-25 | 100-500K |

## Best Practices

### Do's
1. **Always set `--max-iterations`** as a safety net
2. **Design verifiable completion criteria** that can be checked programmatically (tests, coverage, build success)
3. **Include self-verification steps** in the prompt (run tests, check output)
4. **Structure for incremental progress** - each iteration should advance measurably
5. **Use git commits** between iterations for rollback safety
6. **Monitor early iterations** to validate the loop is converging

### Don'ts
1. **Don't use vague completion criteria** like "make it good" or "improve the code"
2. **Don't skip `--max-iterations`** - infinite loops waste tokens
3. **Don't design prompts requiring human judgment** to determine completion
4. **Don't expect perfection in iteration 1** - the technique works through progressive refinement
5. **Don't use for one-shot tasks** - if it can be done in one pass, don't loop
6. **Don't fight the loop** - if stuck, document what's blocking and let iterations continue

## Common Pitfalls

### Infinite Loops
**Cause**: No `--max-iterations` and completion criteria that can never be met.
**Fix**: Always set iteration limits. Make completion criteria achievable.

### False Promises
**Cause**: Prompt doesn't emphasize honesty strongly enough.
**Fix**: Include explicit instructions not to fake completion. Design verifiable criteria.

### Non-Convergence
**Cause**: Each iteration undoes the previous iteration's work.
**Fix**: Structure prompts to build incrementally. Use tests as invariants.

### Token Exhaustion
**Cause**: Too many iterations or iterations that produce excessive output.
**Fix**: Set conservative `--max-iterations`. Design prompts for focused, minimal changes.

## Resources

- **references/ralph-technique.md**: Deep dive into the Ralph Wiggum technique origin, philosophy, and real-world results
- **references/prompt-patterns.md**: Comprehensive library of loop prompt patterns and templates for common development tasks
