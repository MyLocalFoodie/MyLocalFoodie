Here’s the planning brief you asked for, with a full map of the future `prompt.md` files and how they fit together into one coherent, world-class workflow.

---

## 0. Context & Inputs Acknowledged

Available project / Claude Code docs (from your repo / `/mnt/data`):

* `CLAUDE.md` (we just updated)
* `architecture.md`
* `usage.md`
* `prompt-engineer.md`
* `context-manager.md`
* `docs-architect.md`
* `prompt-optimize.md`
* `agents.md`
* `agent-skills.md`
* `agent-skills-reference.md`
* `plugins.md`
* `commands.md`
* `Hooks-reference.md`
* `claude-code-hooks.md`
* `claude-code-setings.md`

The plan below assumes these remain the canonical references for agents, tools, skills, plugins, hooks, and workflows.

---

## 1. High-Level Design: Phased Prompt Suite

We’ll build a **suite of `prompt.md` files** that:

* Can be used **in sequence** for end-to-end application development.
* Can also be **picked up individually** for targeted work (subtask prompts).
* Explicitly **leverage hooks**, **multi-agent workflows**, **/commands**, **tools**, and **skills**.
* Emphasize **token efficiency** (context management, summarization, correct use of hooks like `PreCompact` / prompt-ops / multi-agent quality).

Think of them as a “stack”:

1. **00–09**: Core, sequential prompts (recommended order).
2. **EX–** / **ST–**: Optional / subtask prompts you can run independently.

---

## 2. Core Sequential Prompt Files (Main Flow)

### 00-foundation-and-hooks-bootstrap.prompt.md

**Purpose:**
Initialize a fresh Claude Code session for MyLocalFoodie / Le Repertoire, load key docs, and **verify hooks + permissions** are configured and working.

**Use:**
Run at the beginning of any new “big” development effort.

**Key behaviors:**

* Instructs the orchestrator to:

  * Read `CLAUDE.md`, `architecture.md`, `usage.md`, `Hooks-reference.md`, `claude-code-hooks.md`, `claude-code-setings.md`.
  * Inspect `settings.local.json` and the consolidated `hooks.json` files.
* Validates:

  * `PreCompact`, `UserPromptSubmit`, `SessionStart`, `SessionEnd` hooks.
  * Multi-agent quality hooks (`SubagentStop`, `Stop`).
  * Prompt-ops hooks (prompt-based `UserPromptSubmit` and `Stop`).
  * AI Chat Builder plugin hooks.
* Ensures **token budgeting strategy** is in place:

  * Use project docs instead of re-deriving known patterns.
  * Use summarization and context-manager patterns before compaction.

---

### 01-requirements-and-scope-orchestration.prompt.md

**Purpose:**
Turn a high-level feature / project request into a **crisp, token-efficient scope** with acceptance criteria.

**Use:**
Run when starting a new feature, refactor, or major initiative.

**Key behaviors:**

* Uses agents:

  * `backend-architect`, `frontend-developer`, `prompt-engineer`, `docs-architect`.
* Uses skills:

  * `architecture-patterns`, `api-design-principles`, `prompt-engineering-patterns`.
* Produces:

  * Problem statement.
  * Functional / non-functional requirements.
  * Explicit done definition.
* Prepares a **minimal context pack** (summaries, not raw docs) so subsequent prompts can stay lean.

---

### 02-architecture-and-design-blueprint.prompt.md

**Purpose:**
Produce a **concrete architecture/design blueprint** (API, data, UI, AI/chat flows) aligned with existing app + plugins.

**Use:**
After 01; before writing major new code.

**Key behaviors:**

* Agents:

  * `backend-architect`, `database-architect`, `frontend-developer`, `cloud-architect`, optionally `ai-engineer` for LLM flows.
* /commands:

  * `/api-development-workflow` or `/full-stack-feature` (design phase).
* Integrates:

  * Registry-driven design (blueprints, registries).
  * Security & observability considerations early.
* Outputs:

  * ERDs / sequence diagrams (via mermaid expert).
  * RFC-style doc under `dev_docs/`.

---

### 03-feature-scaffolding-and-registry-integration.prompt.md

**Purpose:**
Create **initial code scaffolding** (modules, blueprints, routes, registries) according to the design.

**Use:**
After design is accepted; before full implementation.

**Key behaviors:**

* Agents:

  * `python-pro`, `backend-architect`, `frontend-developer` (if UI).
* /commands:

  * `/backend-development:feature-development`
  * `/full-stack-orchestration:full-stack-feature` (when UI + API).
* Ensures:

  * New feature folders match `architecture.md` expectations.
  * Registries (`app/registries/...`) are wired correctly.
* Uses hooks:

  * Respects prompt-ops for prompt quality.
  * Multi-agent quality hooks start tracking new subagents and artifacts.

---

### 04-implementation-loop-backend-and-ai.prompt.md

**Purpose:**
Drive the **iterative implementation** of backend + AI logic (including chat builder flows) in short, token-smart cycles.

**Use:**
While actively implementing backend / LLM logic.

**Key behaviors:**

* Agents:

  * `python-pro`, `ai-engineer`, `ml-engineer` (if relevant), `security-auditor` for sensitive flows.
* /commands:

  * `/backend-development:feature-development`
  * `/llm-application-dev` flows (if plugin exposed as command).
  * Chat-specific commands if present (e.g. persona / chat builder flows).
* Integrates AI Chat Builder hooks:

  * Proper classification of Tasks.
  * Persona validation via `validate_persona.py`.
  * AI chat quality gates.

---

### 05-implementation-loop-frontend-and-ux.prompt.md

**Purpose:**
Iterative **frontend / UX implementation** with accessibility and performance in mind.

**Use:**
Alongside or after backend/AI implementation for features with UI impact.

**Key behaviors:**

* Agents:

  * `frontend-developer`, `ui-ux-designer`, `performance-engineer`.
* /commands:

  * `/full-stack-orchestration:full-stack-feature`
  * Framework-specific commands from plugins (e.g. React/TypeScript scaffold).
* Emphasis:

  * Token efficiency by reusing design docs from prompt 02.
  * Using hooks to ensure context compaction works as UI code grows.

---

### 06-testing-and-quality-gates.prompt.md

**Purpose:**
Run a **full testing & quality pass** driven by your hooks and testing plugins.

**Use:**
Once implementation is at a stable checkpoint.

**Key behaviors:**

* Agents:

  * `test-automator`, `tdd-orchestrator`, `code-reviewer`, `performance-engineer`.
* /commands:

  * `/unit-testing:test-generate`
  * `/tdd-workflows:tdd-cycle`
  * `/code-review-ai:ai-review`
  * `/performance-optimization` (if appropriate).
* Hooks:

  * Multi-agent quality hooks (`SubagentStop`, `Stop`) are explicitly leveraged as a “CI gate”.
  * Prompt-ops `Stop` hook ensures tests/docs/security are not skipped.

---

### 07-security-hardening-and-compliance.prompt.md

**Purpose:**
Apply **security & compliance hardening** around new or changed features.

**Use:**
After tests are green; before calling something “production ready”.

**Key behaviors:**

* Agents:

  * `security-auditor`, `backend-security-coder`, `frontend-security-coder`, `mobile-security-coder` (if needed).
* /commands:

  * `/security-scanning:security-hardening`
  * `/security-scanning:security-sast`
  * `/security-compliance:compliance-check`
  * `/backend-api-security` or other security plugin commands if present.
* Token efficiency:

  * Scope scans to changed modules/endpoints where possible.
  * Summarize findings and track them as structured TODOs.

---

### 08-observability-and-performance-ops.prompt.md

**Purpose:**
Set up / refine **observability, logging, metrics, and performance** for the new work.

**Use:**
After functionality is correct and secure; before or alongside production release.

**Key behaviors:**

* Agents:

  * `observability-engineer`, `performance-engineer`, `devops-troubleshooter`.
* /commands:

  * `/observability-monitoring:monitor-setup`
  * `/application-performance`
  * `/database-cloud-optimization` (if DB heavy).
* Uses hooks:

  * Ensures logs + metrics align with multi-agent quality reports.
  * Context-manager guidance on what signals to capture for future automated triage.

---

### 09-docs-release-and-runbooks.prompt.md

**Purpose:**
Generate and refine **documentation, release notes, and runbooks**, and confirm readiness.

**Use:**
Final stage before shipping; also useful for internal release candidates.

**Key behaviors:**

* Agents:

  * `docs-architect`, `api-documenter`, `tutorial-engineer`, `mermaid-expert`.
* /commands:

  * `/code-documentation:doc-generate`
  * `/documentation-generation:doc-generate`
  * `/production-deployment` (as final readiness check).
* Hooks:

  * Prompt-ops `Stop` hook checks that docs & runbooks exist for user-facing or operationally-heavy features.
  * Multi-agent quality report is used as a checklist to ensure nothing is missed.

---

## 3. Optional / Subtask Prompt Files (Targeted Runs)

These can be run **out of sequence** for targeted outcomes, or slotted into the main flow as needed.

### ST-logs-error-resolution.prompt.md

**Purpose:**
The specialized error-resolution prompt (like the one we just built) focused on **log-driven diagnosis and fix**.

**Use:**
Any time logs show new startup / runtime errors, especially around registries, imports, or hooks.

---

### ST-hooks-diagnostics-and-tuning.prompt.md

**Purpose:**
Diagnose and tune **hook behaviors**, including chain behavior and timeouts.

**Use:**
When hooks behave unexpectedly, or before large migrations.

---

### ST-ai-chat-builder-feature.prompt.md

**Purpose:**
Focused **AI chat feature build** using personas, chat builder tools, and AI Chat Builder hooks.

**Use:**
When adding or significantly changing AI chat experiences.

---

### ST-migration-and-refactor.prompt.md

**Purpose:**
Safely orchestrate **database / code migrations** and larger refactors with clear rollback plans.

**Use:**
When changing DB schemas, upgrading frameworks, or refactoring core modules.

---

### ST-incident-response-and-regression-triage.prompt.md

**Purpose:**
Use `/incident-response` plus debugging tools to triage and resolve incidents with built-in documentation of root cause.

**Use:**
During production incidents or severe regressions.

---

### ST-prompt-ops-and-prompt-library-curation.prompt.md

**Purpose:**
Curate and optimize the **prompt library itself** (including these `prompt.md` files), ensuring good token discipline and use of prompt-ops hooks.

**Use:**
Periodically, or when you notice drift / repetitive conversations.

---

## 4. Sequencing & Logical Flow

A typical **world-class application development flow** using these prompts might look like:

1. `00-foundation-and-hooks-bootstrap.prompt.md`
2. `01-requirements-and-scope-orchestration.prompt.md`
3. `02-architecture-and-design-blueprint.prompt.md`
4. `03-feature-scaffolding-and-registry-integration.prompt.md`
5. `04-implementation-loop-backend-and-ai.prompt.md`
6. `05-implementation-loop-frontend-and-ux.prompt.md` (if applicable)
7. `06-testing-and-quality-gates.prompt.md`
8. `07-security-hardening-and-compliance.prompt.md`
9. `08-observability-and-performance-ops.prompt.md`
10. `09-docs-release-and-runbooks.prompt.md`

With **subtask prompts** inserted as needed:

* Run `ST-logs-error-resolution.prompt.md` whenever new errors appear.
* Run `ST-ai-chat-builder-feature.prompt.md` for specific chat-related enhancements.
* Run `ST-hooks-diagnostics-and-tuning.prompt.md` if hook behavior or performance is suspect.
* Run `ST-migration-and-refactor.prompt.md` for major structural changes.
* Run `ST-incident-response-and-regression-triage.prompt.md` for incidents.

---

## 5. Validation Principles Across All prompt.md Files

Every `prompt.md` we design will:

* **Explicitly instruct use of hooks**, not just assume them:

  * Acknowledge `PreCompact`, prompt-ops, multi-agent quality hooks, AI Chat Builder hooks.
* **Mandate multi-agent orchestration**:

  * Use the right agents (/commands, skills) for architecture, implementation, testing, security, docs.
* **Enforce token efficiency**:

  * Load key docs once, then use summaries.
  * Encourage context manager patterns before compaction.
  * Avoid full file dumps unless necessary.
* **Include checklists & stop conditions**:

  * So prompt-ops `Stop` hooks and multi-agent `Stop` hooks can act as reliable quality gates.
* **Be production-grade & reusable**:

  * Clear structure: Title block, Objective Summary, Context/Inputs, Agent/Tool Plan, Primary System Prompt, Developer Instructions, Evaluation Criteria, Reasoning Checklist.

---

If you’re happy with this layout, the next step is to start with **`00-foundation-and-hooks-bootstrap.prompt.md`**, and we’ll draft it as a production-ready file you can drop straight into your repo.
