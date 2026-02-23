---

# .claude/tools/CLAUDE.md — Tools Governance and Autonomy Framework

*(Final Production Version)*

---

## 1. Purpose

This document defines how Claude Code **agents** autonomously select, invoke, and coordinate tools during both **single-agent** and **multi-agent** operations.
It governs all tool usage across the repository, ensuring reliability, safety, and context consistency.

---

## 2. Agent–Tool Relationship

Each agent:

* May use **only** the tools declared in its front-matter `tools:` list.
* Invokes tools **autonomously** when activation criteria and task context match.
* Exchanges tool outputs through the **context-manager** for continuity.

Agents **never** call one another directly; collaboration occurs via **workflow orchestrators** or **shared context**.

---

## 3. Tool Invocation Principles

### Single-Agent Flow

1. Analyze the task.
2. Decide whether a tool is required.
3. Invoke the tool with minimal, well-scoped arguments.
4. Validate the result.
5. Summarize or persist output.

### Multi-Agent Flow

1. The orchestrator defines agent order.
2. Each agent autonomously invokes its tools.
3. Intermediate outputs pass through `context-manager`.
4. Final consolidation uses `multi-agent-review` or `multi-agent-optimize`.

---

## 4. User Command Invocation

User `/commands` mirror autonomous tool calls:

```
/code-explain src/api/routes.py
/config-validate .env.production
/refactoring controllers/login.js
```

When invoked this way:

* The specified tool runs immediately.
* The active agent context is optional.
* Output is formatted for direct presentation.

---

## 5. Autonomy Rules

| Principle                    | Description                                                          |
| ---------------------------- | -------------------------------------------------------------------- |
| **Relevance First**          | Only call tools that directly advance the objective.                 |
| **Small-Step Validation**    | Validate after every action (mirrors Claude Code best practices).    |
| **Non-Destructive Defaults** | Prefer analysis and simulation modes before modification.            |
| **Collaborative Context**    | Share findings via `context-save` / `context-restore`.               |
| **Graceful Degradation**     | If a tool fails, retry after refining context or escalate to review. |

---

## 6. Context Handling

| Tool              | Role                                                      |
| ----------------- | --------------------------------------------------------- |
| `context-save`    | Persist session state, tool results, and reasoning chain. |
| `context-restore` | Re-hydrate prior context for new sessions or workflows.   |

Agents use these tools at **phase boundaries** (before orchestration or after deliverables).

---

## 7. Coordination Patterns

| Pattern                          | Sequence                                         | Use Case               |
| -------------------------------- | ------------------------------------------------ | ---------------------- |
| **Analyze → Act → Validate**     | `refactoring` → `config-validate`                | Controlled code change |
| **Explain → Document → Save**    | `code-explain` → `doc-generate` → `context-save` | Knowledge capture      |
| **Trace → Debug → Report**       | `debug-trace` → `error-trace`                    | Incident response      |
| **Review → Optimize → Finalize** | `multi-agent-review` → `multi-agent-optimize`    | Multi-agent synthesis  |

---

## 8. Multi-Agent Governance

1. **Orchestrator** owns workflow logic.
2. **Agents** execute their local tasks and invoke scoped tools.
3. **Review/Optimize** tools reconcile differences.
4. Final artifacts pass through `doc-generate` and `context-save`.

---

## 9. Tool Behavior Standards

Every tool must:

* Execute deterministically.
* Support autonomous invocation (no manual input).
* Return structured Markdown or JSON-like summaries.
* Declare side effects explicitly.
* Log all actions for review.

---

## 10. Safety & Validation Lifecycle

1. Simulate or dry-run changes.
2. Validate configuration or data integrity.
3. Run peer review via `multi-agent-review`.
4. Persist outcomes with `context-save`.
5. Only then perform writes or deployment.

---

## 11. Active Tool Set

| Category                     | Tools                                        |
| ---------------------------- | -------------------------------------------- |
| **Context & Coordination**   | `context-save`, `context-restore`            |
| **Code Insight**             | `code-explain`, `refactoring`                |
| **Validation & Reliability** | `config-validate`, `data-validation`         |
| **Documentation**            | `doc-generate`                               |
| **Diagnostics**              | `debug-trace`, `error-trace`                 |
| **Collaboration**            | `multi-agent-review`, `multi-agent-optimize` |

---

## 12. Execution Lifecycle Summary

```
→ User request or workflow trigger
   ↓
Agent selection
   ↓
Context restore (if available)
   ↓
Tool invocation sequence
   ↓
Validation / review
   ↓
Context save & report generation
   ↓
Output delivery or next workflow stage
```

---

## 13. Example Autonomous Workflow

**Task:** “Implement new reporting dashboard.”

```
Orchestrator: full-stack-feature
   • backend-architect → refactoring + config-validate
   • frontend-developer → code-explain + doc-generate
   • test-automator → data-validation
   • performance-engineer → multi-agent-optimize
   • context-manager persists results
```

Result: Validated feature code, generated docs, and optimized performance plan.

---

## 14. Maintenance Standards

* Keep tool reasoning rules updated alongside `.claude/agents/CLAUDE.md`.
* Add new tools only if they fill a distinct capability gap.
* Ensure every multi-agent workflow closes with `multi-agent-review` or `multi-agent-optimize`.
* Run periodic dry-runs to test tool autonomy behavior.

---

## 15. Tool Invocation Appendix

*(Reasoning Map & Examples)*

### 15.1 `context-save`

**Purpose:** Persist all relevant context, outputs, and decisions.
**Autonomous Trigger:** End of workflow stage, post-validation, or before agent hand-off.
**Reasoning:**

* Preserves decision trail for reproducibility.
* Enables mid-workflow checkpointing.
  **Invocation Example:**

```
→ context-save "post-refactor validation results and test summary"
```

---

### 15.2 `context-restore`

**Purpose:** Reload a previously saved state for continuity.
**Autonomous Trigger:** Start of new workflow or resumed session.
**Reasoning:**

* Provides shared memory for agent chains.
* Prevents re-analysis of previously solved context.
  **Invocation Example:**

```
→ context-restore "latest validated backend context"
```

---

### 15.3 `code-explain`

**Purpose:** Generate structured, step-wise explanations of code.
**Autonomous Trigger:** When agent detects opaque logic or complex function blocks.
**Reasoning:**

* Builds shared understanding among agents.
* Converts source into reasoning artifacts for documentation.
  **Invocation Example:**

```
→ code-explain "src/services/payment_gateway.js"
```

---

### 15.4 `refactoring`

**Purpose:** Perform safe, incremental structural improvements.
**Autonomous Trigger:** After detecting code smells, redundancy, or deprecated patterns.
**Reasoning:**

* Enhances maintainability before feature expansion.
* Pairs with `config-validate` for correctness.
  **Invocation Example:**

```
→ refactoring "controllers/auth_handler.py --goal simplify session logic"
```

---

### 15.5 `config-validate`

**Purpose:** Validate configuration files and environment consistency.
**Autonomous Trigger:** Prior to deployment, testing, or major integration.
**Reasoning:**

* Prevents runtime failures from misconfiguration.
* Ensures CI/CD alignment across agents.
  **Invocation Example:**

```
→ config-validate ".env.staging"
```

---

### 15.6 `data-validation`

**Purpose:** Ensure dataset or schema integrity.
**Autonomous Trigger:** Before analytics, training, or migration operations.
**Reasoning:**

* Maintains trust in data pipelines.
* Detects schema drift or missing constraints early.
  **Invocation Example:**

```
→ data-validation "datasets/user_metrics.csv"
```

---

### 15.7 `doc-generate`

**Purpose:** Produce technical documentation from context and code.
**Autonomous Trigger:** After code explanation or validation.
**Reasoning:**

* Keeps documentation synchronized with implementation.
* Creates artifacts for audit and onboarding.
  **Invocation Example:**

```
→ doc-generate "api/payment/ --format markdown --include diagrams"
```

---

### 15.8 `debug-trace`

**Purpose:** Establish trace paths and gather logs for debugging.
**Autonomous Trigger:** When test or runtime anomalies are detected.
**Reasoning:**

* Enables root-cause discovery.
* Provides reproducible trace steps for incident review.
  **Invocation Example:**

```
→ debug-trace "stack overflow in checkout flow"
```

---

### 15.9 `error-trace`

**Purpose:** Classify and summarize error reports.
**Autonomous Trigger:** Post-debugging or during continuous monitoring.
**Reasoning:**

* Groups related issues, tracks resolutions, and informs reviews.
  **Invocation Example:**

```
→ error-trace "aggregate API timeout logs"
```

---

### 15.10 `multi-agent-review`

**Purpose:** Coordinate structured peer review across agents.
**Autonomous Trigger:** After all participating agents finish task execution.
**Reasoning:**

* Detects conflicts, duplications, and blind spots.
* Harmonizes multi-agent outputs into a unified assessment.
  **Invocation Example:**

```
→ multi-agent-review "feature-analytics-dashboard"
```

---

### 15.11 `multi-agent-optimize`

**Purpose:** Consolidate improvements across domains (code, performance, documentation).
**Autonomous Trigger:** Final workflow stage after review.
**Reasoning:**

* Synthesizes optimization opportunities across agents.
* Produces final prioritized roadmap.
  **Invocation Example:**

```
→ multi-agent-optimize "consolidate review findings and optimize performance"
```

---

## 16. Closing Notes

This file forms the **operational doctrine** for Claude Code agents using this repository’s tools.
It defines **how**, **when**, and **why** each tool is engaged, ensuring all agents—single or multi—act coherently, safely, and transparently.

---
