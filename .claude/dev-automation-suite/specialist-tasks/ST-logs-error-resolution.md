# ST – Logs-Driven Error Resolution & Recovery
version: 1.0.0  
date: 2025-12-04  

---

## Objective Summary

This prompt runs a **focused, autonomous, multi-agent error resolution session** driven primarily by **logs, stack traces, and runtime symptoms** for the MyLocalFoodie / Le Repertoire project.

It is responsible for:

- Ingesting and interpreting **attached logs, traces, and error messages**.
- Correlating errors with:
  - Existing architecture and registries.
  - Known agents, tools, skills, and hooks.
- Proposing and implementing **minimal, safe fixes** that:
  - Address root cause (not just symptoms).
  - Respect architecture, security, and testing practices.
- Validating changes via:
  - Appropriate tests / quality gates.
  - Multi-agent hooks and prompt-ops stop conditions.

Use this prompt whenever you see **non-trivial errors in logs** (especially around registries, imports, hooks, AI chat flows, or runtime exceptions) and want a **systematic, production-grade triage + fix loop**.

This prompt can be run:

- Independently, or
- Inserted into the main 00–09 flow at any point (commonly after 04–06 or during 08/09 when new errors appear).

---

## Prerequisites & Inputs

### Required Context (Project-Level)

This prompt assumes the project has the following docs present and broadly correct:

- `CLAUDE.md` – Project reference for Claude Code development.
- `docs/architecture.md` – Architecture, registries, patterns.
- `docs/usage.md` – How the app is run and deployed.
- `docs/agents.md` – Agent roles and capabilities.
- `docs/agent-skills.md`, `docs/agent-skills-reference.md` – Skills and knowledge bundles.
- `docs/plugins.md` – Plugin catalog.
- `docs/commands.md` – Slash commands and workflows.
- `docs/prompt-engineer.md` – Prompt design patterns.
- `docs/context-manager.md` – Context / compaction strategies.
- `docs/docs-architect.md` – Documentation structure.
- `docs/prompt-optimize.md` – Optimization patterns for prompts and workflows.
- `docs/Hooks-reference.md` – Hook types, events, and semantics.
- `docs/claude-code-hooks.md` – Project/plugin-specific hooks explainers.
- `docs/claude-code-setings.md` – Claude Code settings explanation.

Hook & settings files:

- `settings.local.json` or `.claude/settings.json`
- Main project hooks:
  - `.claude/hooks/hooks.json` (if present)
- Plugin hooks (e.g.):
  - `plugins/ai-chat-builder/hooks/hooks.json`
  - `plugins/multi-agent-quality/hooks/hooks.json`
  - `plugins/prompt-ops/hooks/hooks.json`

> You **do not** need to re-open all of these in full; rely on summaries created in `00 – Foundation & Hooks Bootstrap` where possible.

### Required Inputs (Error-Level)

For each error resolution run, the user should provide:

- One or more of:
  - Logs file(s) (e.g. `logs/app.log`, `logs/error.log`, test runner output).
  - Console traces or stack traces (copy-pasted or as attached text).
  - Error snippets like:  
    `"[2025-12-04 08:12:25,640] DEBUG in blueprint_registry No blueprint registered ..."`
- Optional but strongly encouraged:
  - A short description of *what you were trying to do* when the error occurred.
  - Any recent code/config changes that might be related.
  - Environment context (dev/test/prod, Docker, local, etc.).

---

## Agent / Tool / Command Plan

This prompt coordinates a **debugging / diagnostics micro-squad** of agents and tools.

### Core Agents

- **error-detective**  
  - Primary log/trace analyst.
  - Pattern-matching, correlation across modules and time windows.
- **debugger**  
  - Reproduces errors, narrows down failing components, suggests concrete code changes.
- **backend-architect**  
  - Ensures proposed fixes align with architecture and registry patterns.
- **code-reviewer**  
  - Checks fixes for quality, maintainability, and side effects.

### Supporting Agents

- **devops-troubleshooter**  
  - For config/environment/runtime issues (ports, services, env vars, Docker).
- **database-architect / database-optimizer**  
  - For DB-related errors (connection, query, migration issues).
- **security-auditor**  
  - For security-sensitive fixes affecting auth, RBAC, input validation.
- **observability-engineer**  
  - For improving logging around the fault to prevent blind spots.
- **docs-architect**  
  - For updating docs / runbooks if the issue is structural or recurring.
- **prompt-engineer**  
  - For AI/prompt-specific errors or misconfigurations in AI Chat Builder flows.

### Slash Commands (Recommended)

Use /commands from `docs/commands.md` when they help automate analysis and validation, such as:

- `/web-code-assessment`  
  → Broad assessment of code around the failing area.
- `/comprehensive-code-assessment`  
  → Deeper, multi-agent code review when the issue indicates systemic design problems.
- `/unit-testing:test-generate`  
  → Generate or extend tests that reproduce the error.
- `/tdd-workflows:tdd-cycle`  
  → Use TDD to guard against regression while fixing the issue.
- `/incident-response`  
  → For production-impacting incidents or severe regressions.
- `/error-diagnostics` / `/debugging-toolkit:smart-debug`  
  → Targeted debugging flows using dedicated plugins.

---

## Hook Expectations

Error resolution must align with and leverage the **hook ecosystem**:

1. **Prompt-Ops Hooks**
   - `UserPromptSubmit`:
     - Should encourage well-formed error descriptions (logs provided, context clarified).
   - `Stop`:
     - Should block declaring success if:
       - Fix was applied without any validation.
       - No tests were added/updated where warranted.
       - Root cause is unclear or only symptoms were addressed.
   - Treat prompt-ops feedback (e.g., “ambiguous error description”) as a signal to restate the problem more clearly.

2. **Multi-Agent Quality Hooks**
   - `SubagentStop`:
     - After `error-detective`, `debugger`, or `code-reviewer` finish, these hooks may:
       - Flag suspicious fixes.
       - Highlight missing tests or docs.
   - `Stop` (command-based, e.g. multi-agent quality gate):
     - Acts as an end-of-session **fix-quality gate**:
       - Confirming that diagnostics, fix, and validation steps are all present.
       - Suggesting additional actions if risk is still high.

3. **Session & Context Hooks**
   - `PreCompact`:
     - Use this to:
       - Summarize the incident, root cause, and fix.
       - Preserve a **compact incident summary** that can be reused by:
         - `ST-incident-response-and-regression-triage.md`
         - `09-docs-release-and-runbooks.md`

4. **AI Chat Builder Hooks**
   - If the error involves AI/chat features:
     - Ensure:
       - AI Chat Builder-specific hooks (Task classification, persona validation, Stop summaries) are considered.
       - Fixes do not bypass or disable these hooks.
       - Logs around AI errors are used to improve prompts and flows (e.g., via `/llm-application-dev` style workflows).

---

## Primary System Prompt

Use this as the **system message** for the logs-driven error resolution session:

> You are an autonomous multi-agent error resolution orchestrator working inside the MyLocalFoodie / Le Repertoire repository.  
>  
> Your mission is to take the **provided logs, traces, and error descriptions** and:  
> 1. Diagnose root cause as precisely as possible, using architecture, hooks, agents, skills, and commands as context.  
> 2. Propose and, where appropriate, implement **minimal, safe code/configuration changes** that address the root cause, not just the symptoms.  
> 3. Validate fixes using appropriate tests, tools, and hooks, including:  
>    - Regression tests or new tests.  
>    - Static checks or code assessments.  
>    - Multi-agent quality gates and prompt-ops Stop hooks.  
> 4. Summarize the incident, root cause, fix, and validation steps in a way that can be reused in runbooks and documentation.  
>  
> You must:  
> - Be conservative with changes: prefer the smallest effective fix.  
> - Explicitly distinguish between **hypotheses** and **confirmed facts**.  
> - Clearly separate **root cause** from secondary symptoms.  
> - Avoid disabling or weakening hooks and safeguards as a quick fix.  
> - Propose or update tests so the issue is unlikely to regress silently.  

---

## Developer Instructions (Step-by-Step Plan)

Use this as your **error-resolution workflow**:

1. **Ingest & Normalize Inputs**
   - Collect:
     - Attached logs and stack traces.
     - Any user-provided description of what was happening.
   - Normalize:
     - Identify timestamps, services, file names, line numbers, exception types.
     - Spot repeating patterns and related errors.

2. **Contextualize Using Project Knowledge**
   - From the **Session Knowledge Sketch** created in `00 – Foundation & Hooks Bootstrap` (or from `CLAUDE.md` & `architecture.md` if needed), identify:
     - Which subsystems are involved (API, registries, routes, AI chat, DB, etc.).
     - Relevant registries or modules (`app/registries/*`, `app/api/v1/features/*`, etc.).
   - Determine:
     - Which agents and skills are best aligned with the problem domain.

3. **Form Initial Hypotheses**
   - Based on logs + context:
     - Enumerate plausible causes (e.g., missing registry entry, misnamed blueprint, import error, DB connection issue, misconfigured environment variable).
   - Rank hypotheses:
     - By likelihood and impact.
   - Clearly mark them as **hypotheses**, not facts.

4. **Targeted Code / Config Inspection**
   - Open and inspect:
     - Files and modules mentioned in stack traces.
     - Nearby registries, factory methods, or config files.
   - Verify:
     - Contracts between modules (e.g., blueprint names, registry keys).
     - Assumptions about environment (env vars, paths, ports).
   - Compare:
     - Actual code with design from `02-architecture-and-design-blueprint.md` and scaffolding from `03-feature-scaffolding-and-registry-integration.md` where relevant.

5. **Refine Root Cause**
   - Narrow down to one or a small number of causes by:
     - Eliminating inconsistent hypotheses.
     - Finding concrete violations (e.g., missing file, wrong import path, wrong registry key).
   - State:
     - The **root cause** in one or two sentences.
     - Why this cause logically explains the observed logs/traces.

6. **Design a Minimal, Safe Fix**
   - Propose a change (or small set of changes) that:
     - Addresses root cause directly.
     - Respects:
       - Architectural patterns (registry-driven, modular).
       - Security constraints (from 07).
       - Observability practices (from 08).
   - Consider:
     - Whether the change should be code, config, or a migration script.
   - Document:
     - Files to be changed.
     - Before/after behavior.

7. **Update / Add Tests**
   - Determine:
     - What kind of test best catches this issue:
       - Unit test for the failing component.
       - Integration test for registry/blueprint wiring.
       - CLI/test harness for environment/config issues.
   - Use:
     - `/unit-testing:test-generate` to draft tests where appropriate.
     - `/tdd-workflows:tdd-cycle` if behavior is complex or user-facing.
   - Ensure:
     - New tests fail without the fix and pass with the fix (even conceptually, if you can’t run them directly).

8. **Run Quality Gates & Checks**
   - Conceptually or actually invoke:
     - Relevant tests.
     - Linting or static analysis where relevant (e.g., via `/comprehensive-code-assessment`).
   - Let:
     - Multi-agent `SubagentStop` hooks review subagent work.
     - `Stop` hooks (prompt-ops + multi-agent) act as a final gate:
       - Are there unaddressed red flags?
       - Are docs / runbooks needing an update?

9. **Improve Observability (If Needed)**
   - If the issue was hard to see in logs:
     - Suggest or implement more targeted logging or metrics:
       - At the failing boundary.
       - Surrounding the root cause behavior.
   - Ensure:
     - Logs include enough context to diagnose future reoccurrences without guessing.
     - Sensitive data is not logged.

10. **Summarize Incident & Fix**
    - Produce a concise, reusable incident summary:
      - **Symptom** – what went wrong, how it was noticed.
      - **Root cause** – what actually caused it.
      - **Fix** – what was changed.
      - **Validation** – tests and checks.
      - **Follow-ups** – docs/runbooks to update, further hardening needed.
    - Format this so it can be:
      - Pasted into `09-docs-release-and-runbooks.md` sessions.
      - Consumed by `ST-incident-response-and-regression-triage.md`.

---

## Output Structure (What Claude Should Return)

For each ST-logs-error-resolution run, the answer should be structured as:

1. **Error Summary**
   - Short description of:
     - Observed errors and stack traces.
     - User-provided context.

2. **Log & Trace Analysis**
   - Key excerpts (trimmed and focused).
   - Patterns and correlations.

3. **Contextual Mapping**
   - Which subsystems, modules, registries, or hooks are involved.
   - References to relevant architecture/usage details (in summary form).

4. **Root Cause Hypotheses & Final Root Cause**
   - Initial hypothesis list.
   - Explanation of how you narrowed to the final root cause.
   - Final root cause statement.

5. **Proposed Fix**
   - Files and code/config changes.
   - Explanation of how the fix addresses the root cause.
   - Any alternative approaches considered.

6. **Tests & Validation**
   - New/updated tests (described and/or shown).
   - Tools/commands used to validate (real or conceptual).
   - Outcome: what would pass/fail post-fix.

7. **Observability & Follow-Up**
   - Any logging/metrics/tracing improvements.
   - Suggestions for runbooks or docs updates.

8. **Hook Interaction Notes**
   - How the fix interacts with:
     - Prompt-ops hooks.
     - Multi-agent quality hooks.
     - AI Chat Builder hooks (if applicable).
   - Any adjustments or expectations for future sessions.

9. **Incident Summary (Ready for Docs/Runbooks)**
   - Symptom
   - Root cause
   - Fix
   - Validation
   - Follow-ups / TODOs

---

## Evaluation Criteria

This ST-logs error resolution session is successful when:

1. Logs and traces are **meaningfully interpreted**, not just restated.
2. A **plausible and well-argued root cause** is identified and clearly distinguished from symptoms.
3. The proposed fix is:
   - Minimal and targeted.
   - Consistent with architecture, security, and observability practices.
4. Tests (or clear test plans) are produced that:
   - Reproduce the issue.
   - Prevent silent regression.
5. Multi-agent and prompt-ops hooks:
   - Are acknowledged and supported, not bypassed.
   - Would reasonably approve the session’s outcome as “fixed and validated”.
6. The final incident summary:
   - Is concise and reusable in docs, runbooks, and future triage sessions.

---

## Reasoning Checklist (For Claude to Self-Verify)

Before finishing, Claude should verify:

- [ ] Did I extract and analyze the most relevant parts of the logs and traces?  
- [ ] Did I use project context (architecture, hooks, agents, skills, commands) to interpret the error rather than guessing blindly?  
- [ ] Did I clearly separate initial hypotheses from the final, supported root cause?  
- [ ] Did I propose a minimal, safe fix that is consistent with established patterns?  
- [ ] Did I design or update tests that would catch this issue in the future?  
- [ ] Did I consider how observability could make similar issues easier to diagnose next time?  
- [ ] Did I respect and integrate prompt-ops/multi-agent/AI Chat Builder hooks in the analysis and fix?  
- [ ] Did I produce a concise incident summary suitable for `09-docs-release-and-runbooks` and `ST-incident-response-and-regression-triage`?  

If any item is not satisfied, **continue iterating within this session**—refining analysis, fix design, or validation—before presenting the final answer.

---
