# .CLAUDE.md - Project Configuration & Orchestration

**Version:** 2.0  
**Last Updated:** 2025-11-17  
**Scope:** Root orchestrator and sole source of truth

---

## 1. Purpose & Identity

This file governs all Claude operations within the project: session management, context persistence, autonomous agent usage, and operational workflows. It supersedes any conflicting instructions and enforces consistent orchestration.

---

## 2. Ignored Directories

**Always exclude from operations:**
- `.venv`
- `__pycache__`

---

## 3. Virtual Environment Requirements

**All dependency and execution operations MUST use `.venv`:**

- Install all dependencies within `.venv`
- Run all tests within `.venv`
- Execute application within `.venv`
- Use `.venv/bin/python` or `.venv/bin/pip` for operations

**Example commands:**
```bash
# Install dependencies
.venv/bin/pip install <package>

# Run tests
.venv/bin/python -m pytest

# Execute application
.venv/bin/python app.py
```

---

## 4. Documentation Standards

**Excessive documentation production is explicitly forbidden.**

- **Single file summaries only** - Never create separate 'summary', 'changes', 'deliverables', 'reports'
- Prefix: `date_time_sessionNumber` format
- Location: `.claude/summaries/`
- Example: `2025-11-17_14-30_session-001.md`

---

## 5. Context Management & Persistence

### 5.1 Context Save/Restore Contract (MANDATORY)

```yaml
policy:
  - "At workflow start or resume: MUST run context-restore to hydrate latest state"
  - "At end-of-stage/end-of-workflow: MUST run context-save and write artifacts"
  - "No task complete until context saved; no resumed task proceeds until context restored"
```

### 5.2 Context Save Requirements

**Capture in structured form (JSON + Markdown):**

- **Project Overview** - Goals, architecture decisions, tech stack, conventions
- **Current State** - Recent features, WIP, known issues, technical debt
- **Design Decisions** - Architectural choices, patterns, security implementations
- **Code Patterns** - Conventions, abstractions, testing strategies, error handling
- **Session History** - Work completed, successful patterns, dependencies
- **Future Roadmap** - Planned features, improvements, debt to address

**Storage:**
- Directory: `.claude/context/`
- Formats: `context-YYYYMMDD-HHMMSS.md` + `context-YYYYMMDD-HHMMSS.json`
- Behaviors: Timestamped versioning, diff against previous snapshot

### 5.3 Context Restore Requirements

**At session start/resume:**
1. Auto-load latest snapshot from `.claude/context/`
2. Validate compatibility with current repository state
3. Surface conflicts if any
4. Emit brief "Restored State & Next Steps" summary

---

## 6. Session Management

### 6.1 In-Progress Sessions

Regular, concise updates to:
- `*-session-context.md`
- `*-session-context.json`

**Requirements:**
- Prefix: `date-time-sessionNumber`
- Location: `.claude/context/sessions/in-progress/`
- Example: `2025-11-17_14-30_session-001-session-context.md`

**Session Context Categories:**
- `todos` - Items to complete
- `completed` - Finished items
- `validated` - Verified items
- `next_session_recommended` - Future session items

### 6.2 Project Context Updates (MANDATORY AT SESSION END)

**At end of each session, MUST create/update:**
- `project-context.md` and `project-context.json`
- Reflect latest version, production readiness, development position
- Prefix: `date-time`
- Location: `.claude/context/`
- Example: `2025-11-17_16-00-project-context.md`

**Required content:**
- Project overview and current status
- Completed work from session
- Known issues and technical debt
- Next session priorities
- Architecture and design decisions

**No session is complete without project-context files saved to `.claude/context/`**

### 6.3 Session Completion

Move completed session contexts:
- From: `.claude/context/sessions/in-progress/`
- To: `.claude/context/sessions/completed/`

---

## 7. Session Initialization Workflow

```
1. Run context-restore (latest .claude/context/*.md)
2. Load latest assessment (.claude/assessments/*.md)
3. Create session-context in .claude/context/sessions/in-progress/
4. Combine with project-context
5. Begin session
```

---

## 8. Token Budget Management

**Primary focus:**
- Assess only session-relevant directories, sub-directories, files
- Restore project-context and sessional-context efficiently
- Avoid loading unnecessary file contents
- Use targeted file operations (str_replace, view with ranges)

---

## 9. Agent & Plugin Orchestration

### 9.1 Agent Invocation Methods

**Natural Language:**
```
"Use backend-architect to design the authentication API"
"Have security-auditor scan for OWASP vulnerabilities"
"Get performance-engineer to optimize this database query"
```

**Slash Commands (Direct):**
```bash
/backend-development:feature-development user authentication
/security-scanning:security-sast
/incident-response:smart-fix "memory leak in payment service"
```

### 9.2 Model Selection Criteria

| Model | Use Case | Examples |
|-------|----------|----------|
| **Haiku** | Fast execution, deterministic tasks | Test generation, documentation, deployment pipelines |
| **Sonnet** | Complex reasoning, architecture | System design, security audits, code review |

### 9.3 Hybrid Orchestration Patterns

**Pattern: Planning → Execution → Review**
```
Sonnet: backend-architect (design)
  ↓
Haiku: Generate implementation
  ↓
Haiku: test-automator (tests)
  ↓
Sonnet: code-reviewer (review)
```

### 9.4 Agent Skills Integration

Skills activate automatically based on context:
```
Request: "Build FastAPI project with async patterns"
→ Activates: fastapi-templates, async-python-patterns skills
→ Uses: fastapi-pro agent for orchestration
```

**Progressive Disclosure:** Skills load knowledge only when needed (token efficient)

### 9.5 Multi-Agent Workflows for Sessions

**Complex Feature Development:**
```
1. backend-architect (design API)
2. database-architect (schema design)
3. Generate implementation code
4. test-automator (comprehensive tests)
5. security-auditor (security review)
6. Context save + session update
```

**Debugging/Incident Response:**
```
1. incident-responder (diagnose)
2. debugger (fix implementation)
3. test-automator (regression tests)
4. Context save + documentation
```

---

## 10. Directory Structure

```
.claude/
├── summaries/                          # Session summaries
│   └── YYYY-MM-DD_HH-MM_session-NNN.md
├── context/
│   ├── YYYY-MM-DD_HH-MM-project-context.md
│   ├── YYYY-MM-DD_HH-MM-project-context.json
│   └── sessions/
│       ├── in-progress/                # Active session contexts
│       │   ├── YYYY-MM-DD_HH-MM_session-NNN-session-context.md
│       │   └── YYYY-MM-DD_HH-MM_session-NNN-session-context.json
│       └── completed/                  # Archived session contexts
│           ├── YYYY-MM-DD_HH-MM_session-NNN-session-context.md
│           └── YYYY-MM-DD_HH-MM_session-NNN-session-context.json
└── assessments/                        # Project assessments
    └── *.md
```

---

## 11. Autonomous Agent Usage (`/agents`)

When using agents/plugins:

- Ensure all operations comply with the guidelines in this document
- Maintain token efficiency
- Follow established directory structure
- Adhere to documentation standards
- Save context at completion
- Leverage hybrid orchestration (Sonnet + Haiku) for optimal performance

**Available Agent Categories:**
- Architecture & System Design (backend-architect, frontend-developer, database-architect)
- Programming Languages (python-pro, javascript-pro, rust-pro, etc.)
- Infrastructure & Operations (devops-troubleshooter, deployment-engineer, terraform-specialist)
- Quality & Security (code-reviewer, security-auditor, test-automator)
- Data & AI (data-scientist, ml-engineer, ai-engineer)
- Documentation (docs-architect, api-documenter)

---

## 12. Orchestration Principles

| Principle        | Description                                              |
| ---------------- | -------------------------------------------------------- |
| **Autonomy**     | Self-directed task execution within defined constraints  |
| **Efficiency**   | Token-conscious operations, targeted file access         |
| **Traceability** | All actions logged in session and project contexts      |
| **Determinism**  | Consistent outcomes from identical inputs                |
| **Safety**       | Validate before execute, preserve existing functionality |
| **Composability**| Mix and match agents/plugins based on needs             |

---

## 13. Session Lifecycle

```
1. Context Restore (latest project + assessment)
   ↓
2. Create Session Context (in-progress)
   ↓
3. Execute Session Work (use agents/plugins as needed)
   ↓
4. Update Session Context (regular intervals)
   ↓
5. Save Project Context (MANDATORY - .md + .json to .claude/context/)
   ↓
6. Save Session Context (MANDATORY - .md + .json formats)
   ↓
7. Move Session Context (to completed)
   ↓
8. Generate Session Summary (single file)
```

**Critical:** Steps 5 and 6 MUST be completed before session ends.

---

## 14. File Naming Conventions

```yaml
session_summaries: "YYYY-MM-DD_HH-MM_session-NNN.md"
session_contexts:  "YYYY-MM-DD_HH-MM_session-NNN-session-context.{md,json}"
project_contexts:  "YYYY-MM-DD_HH-MM-project-context.{md,json}"
assessments:       "YYYY-MM-DD_HH-MM-assessment.md"
```

---

## 15. Compliance

All operations within this project must:
- Adhere to this manifest
- Respect ignored directories
- Follow naming conventions
- Maintain context persistence
- Execute save/restore contract
- Produce concise documentation
- Use `.venv` for all Python operations
- Leverage agents/plugins efficiently

---

## Closing Declaration

This file is the **authoritative orchestrator** for all Claude operations within this project. It defines session management, context persistence, documentation standards, and operational workflows to ensure efficient, traceable, and consistent execution.

> "`.CLAUDE.md` is the single source of truth — all operations comply with these requirements."

---

**Status:** ✅ Production-Ready  
**Focus:** Token-Efficient Session Management with Mandatory Context Persistence
