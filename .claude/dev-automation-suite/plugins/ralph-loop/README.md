# Ralph Loop Plugin

Implementation of the Ralph Wiggum technique for iterative, self-referential AI development loops in Claude Code, fully integrated with the Development Automation Suite.

## What is Ralph Loop?

Ralph Loop is a development methodology based on continuous AI agent loops. As Geoffrey Huntley describes it: **"Ralph is a Bash loop"** - a simple `while true` that repeatedly feeds an AI agent a prompt file, allowing it to iteratively improve its work until completion.

This technique is inspired by the Ralph Wiggum coding technique (named after the character from The Simpsons), embodying the philosophy of persistent iteration despite setbacks.

### Core Concept

This plugin implements Ralph using a **Stop hook** that intercepts Claude's exit attempts:

```bash
# You run ONCE:
/ralph-loop "Your task description" --completion-promise "DONE"

# Then Claude Code automatically:
# 1. Works on the task
# 2. Tries to exit
# 3. Stop hook blocks exit
# 4. Stop hook feeds the SAME prompt back
# 5. Repeat until completion
```

The loop happens **inside your current session** - you don't need external bash loops. The Stop hook in `hooks/stop-hook.sh` creates the self-referential feedback loop by blocking normal session exit.

This creates a **self-referential feedback loop** where:
- The prompt never changes between iterations
- Claude's previous work persists in files
- Each iteration sees modified files and git history
- Claude autonomously improves by reading its own past work in files

## Quick Start

```bash
/ralph-loop "Build a REST API for todos. Requirements: CRUD operations, input validation, tests. Output <promise>COMPLETE</promise> when done." --completion-promise "COMPLETE" --max-iterations 50
```

Claude will:
- Implement the API iteratively
- Run tests and see failures
- Fix bugs based on test output
- Iterate until all requirements met
- Output the completion promise when done

## Plugin Structure

```
plugins/ralph-loop/
├── .claude-plugin/
│   └── plugin.json                    # Plugin metadata
├── agents/
│   ├── ralph-loop-orchestrator.md     # Loop lifecycle and strategy management
│   └── iterative-developer.md         # Execution within loop iterations
├── commands/
│   ├── ralph-loop.md                  # /ralph-loop command
│   ├── cancel-ralph.md                # /cancel-ralph command
│   └── help.md                        # /help command
├── hooks/
│   ├── hooks.json                     # Stop hook configuration
│   └── stop-hook.sh                   # Self-referential loop engine
├── scripts/
│   └── setup-ralph-loop.sh            # Loop initialization script
├── skills/
│   └── iterative-development/
│       ├── SKILL.md                   # Iterative development patterns
│       └── references/
│           ├── ralph-technique.md     # Technique origin and philosophy
│           └── prompt-patterns.md     # Prompt pattern library
├── LICENSE                            # Apache 2.0
└── README.md                          # This file
```

## Commands

### /ralph-loop

Start a Ralph loop in your current session.

**Usage:**
```bash
/ralph-loop "<prompt>" --max-iterations <n> --completion-promise "<text>"
```

**Options:**
- `--max-iterations <n>` - Stop after N iterations (default: unlimited)
- `--completion-promise <text>` - Phrase that signals completion

### /cancel-ralph

Cancel the active Ralph loop.

**Usage:**
```bash
/cancel-ralph
```

## Integration with Development Automation Suite

### Workflow Integration

Ralph Loop enhances the suite's core workflow prompts:

| Suite Prompt | Ralph Integration |
|---|---|
| **04-backend-ai** | Use Ralph for iterative backend implementation slices with automatic test verification |
| **05-frontend-ux** | Use Ralph for persistent UI refinement until visual and functional criteria are met |
| **06-testing** | Use Ralph to iterate until test coverage thresholds are achieved |
| **ST-logs-error** | Use Ralph for persistent error resolution that continues until errors are fixed |

### Hook Chain Integration

Ralph's Stop hook operates within the suite's hook architecture:

```
Session Stop Event
  ├── Suite: Multi-agent quality optimization
  ├── Suite: AI-based workflow completion validation
  └── Ralph: Loop continuation or completion detection
```

### Agent Ecosystem

Ralph adds 2 specialized agents to the suite's 81+ agent roster:

| Agent | Model | Purpose |
|---|---|---|
| **ralph-loop-orchestrator** | Sonnet | Loop lifecycle management, prompt design, iteration strategy |
| **iterative-developer** | Sonnet | Self-correcting development within active loop iterations |

### Skills

Ralph adds 1 skill module with 2 reference documents:

| Skill | Purpose |
|---|---|
| **iterative-development** | Ralph technique mastery, prompt patterns, integration strategies |

## Prompt Writing Best Practices

### 1. Clear Completion Criteria

Bad: "Build a todo API and make it good."

Good:
```markdown
Build a REST API for todos.

When complete:
- All CRUD endpoints working
- Input validation in place
- Tests passing (coverage > 80%)
- README with API docs
- Output: <promise>COMPLETE</promise>
```

### 2. Incremental Goals

Bad: "Create a complete e-commerce platform."

Good:
```markdown
Phase 1: User authentication (JWT, tests)
Phase 2: Product catalog (list/search, tests)
Phase 3: Shopping cart (add/remove, tests)

Output <promise>COMPLETE</promise> when all phases done.
```

### 3. Self-Correction

Bad: "Write code for feature X."

Good:
```markdown
Implement feature X following TDD:
1. Write failing tests
2. Implement feature
3. Run tests
4. If any fail, debug and fix
5. Refactor if needed
6. Repeat until all green
7. Output: <promise>COMPLETE</promise>
```

### 4. Escape Hatches

Always use `--max-iterations` as a safety net:

```bash
/ralph-loop "Try to implement feature X" --max-iterations 20
```

**Note**: The `--completion-promise` uses exact string matching. Always rely on `--max-iterations` as your primary safety mechanism.

## Philosophy

### Iteration > Perfection
Don't aim for perfect on first try. Let the loop refine the work.

### Failures Are Data
"Deterministically bad" means failures are predictable and informative.

### Operator Skill Matters
Success depends on writing good prompts, not just having a good model.

### Persistence Wins
Keep trying until success. The loop handles retry logic automatically.

## When to Use Ralph

**Good for:**
- Well-defined tasks with clear success criteria
- Tasks requiring iteration and refinement (e.g., getting tests to pass)
- Greenfield projects where you can walk away
- Tasks with automatic verification (tests, linters)

**Not good for:**
- Tasks requiring human judgment or design decisions
- One-shot operations
- Tasks with unclear success criteria
- Production debugging (use targeted debugging instead)

## Real-World Results

- Successfully generated 6 repositories overnight in Y Combinator hackathon testing
- One $50k contract completed for $297 in API costs
- Created entire programming language ("cursed") over 3 months using this approach

## Learn More

- Original technique: https://ghuntley.com/ralph/
- Ralph Orchestrator: https://github.com/mikeyobrien/ralph-orchestrator
- Skills reference: `skills/iterative-development/SKILL.md`
- Prompt patterns: `skills/iterative-development/references/prompt-patterns.md`

## For Help

Run `/help` in Claude Code for detailed command reference and examples.
