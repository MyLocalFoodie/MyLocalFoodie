# ST – Hooks Diagnostics & Tuning
version: 1.0.0  
date: 2025-12-04  

---

## Objective Summary

This prompt runs a **targeted, multi-agent hooks diagnostics and tuning session** for the MyLocalFoodie / Le Repertoire project and its Claude Code plugin ecosystem.

It is responsible for:

- Discovering and inspecting **all active hook configurations**:
  - Core Claude Code hooks (`settings.local.json` / `.claude/settings.json`).
  - Project-level `hooks.json` under `.claude/`.
  - Plugin-level `hooks.json` (e.g., AI Chat Builder, multi-agent quality, prompt-ops).
- Diagnosing **hook-related issues**, such as:
  - Hooks not firing or firing in the wrong order.
  - Conflicting or overlapping hooks on the same event.
  - Hooks causing timeouts, loops, or degraded UX.
  - Hooks blocking completion due to overly strict quality gates.
- Proposing **tuning changes** that:
  - Preserve safety and quality.
  - Improve responsiveness and clarity.
  - Align hook behavior with the 00–09 prompt suite and ST-* flows.

Use this prompt when:

- Hook behavior is unclear or appears broken.
- You’ve recently modified `hooks.json` / settings and need validation.
- You’re adding new plugins or refining workflows and want to ensure hooks cooperate cleanly.

This prompt can be run:

- After `00 – Foundation & Hooks Bootstrap` to do a deep hook health pass.
- Anytime you see unexpected behavior: prompts being blocked, missing quality checks, or mis-triggered scripts.

---

## Prerequisites & Inputs

### Required Context (Project-Level)

This prompt assumes the following docs and configs exist (and ideally have already been summarized via `00 – Foundation & Hooks Bootstrap`):

- Project & architecture:
  - `CLAUDE.md`
  - `docs/architecture.md`
  - `docs/usage.md`
- Agents, skills, plugins, commands:
  - `docs/agents.md`
  - `docs/agent-skills.md`
  - `docs/agent-skills-reference.md`
  - `docs/plugins.md`
  - `docs/commands.md`
- Prompt & context strategy:
  - `docs/prompt-engineer.md`
  - `docs/context-manager.md`
  - `docs/docs-architect.md`
  - `docs/prompt-optimize.md`
- Hooks & settings:
  - `docs/Hooks-reference.md`
  - `docs/claude-code-hooks.md`
  - `docs/claude-code-setings.md`
  - `settings.local.json` or `.claude/settings.json`
  - `.claude/hooks/hooks.json` (if present)
  - Plugin hooks:
    - `plugins/ai-chat-builder/hooks/hooks.json`
    - `plugins/multi-agent-quality/hooks/hooks.json`
    - `plugins/prompt-ops/hooks/hooks.json`
    - Any other `*/hooks/hooks.json` discovered in the repo.

> Rely on the **summaries and hook maps** produced in `00 – Foundation & Hooks Bootstrap` where possible to save tokens. Only open full files when needed for detailed tuning.

### Optional Inputs (Hook-Level)

You may optionally provide:

- A short description of the **hook problem** you’re seeing, e.g.:
  - “Prompt-ops Stop hook keeps blocking even when everything is done.”
  - “SubagentStop quality gate doesn’t seem to run for the new plugin.”
  - “AI Chat Builder’s persona validation runs multiple times.”
- Recent changes to `hooks.json` or settings (snippets or diffs).
- Any logs showing hook execution, timeouts, or errors.

---

## Agent / Tool / Command Plan

This prompt coordinates a **hook diagnostics and tuning squad**.

### Core Agents

- **context-orchestrator / context-manager**  
  - Builds and maintains a clean mental model of hook configuration and behavior.
- **prompt-engineer**  
  - Analyzes prompt-based hooks (prompt-ops, AI Chat Builder prompts).
  - Ensures prompts used inside hooks are clear, efficient, and aligned with safety.
- **backend-architect**  
  - Ensures hook scripts and commands align with architecture and tooling.
- **multi-agent-review / code-reviewer**  
  - Reviews proposed hook changes for clarity, maintainability, and risk.

### Supporting Agents

- **debugger / devops-troubleshooter**  
  - For diagnosing hooks that run shell commands or external scripts.
- **observability-engineer**  
  - Ensures hooks are properly logged, and issues can be diagnosed.
- **security-auditor**  
  - Ensures no hooks weaken security or introduce unsafe behavior.
- **docs-architect**  
  - Aligns hook behavior with documentation and the prompt suite.
- **ai-engineer**  
  - For AI Chat Builder hooks and prompt-based hook flows.

### Slash Commands (Recommended)

Use commands from `docs/commands.md` as needed:

- `/web-code-assessment`  
  → Inspect surrounding code for hook scripts, helper utilities.
- `/comprehensive-code-assessment`  
  → When hook behavior affects wide parts of the system.
- `/incident-response`  
  → If a hook misconfiguration has triggered a production incident.
- `/documentation-generation:doc-generate`  
  → Update hook documentation once tuning is done.
- `/code-documentation:doc-generate`  
  → Document specific scripts referenced by hooks.

---

## Hook Expectations & Scope

This prompt should explicitly cover and align the following hook families:

1. **Session Lifecycle Hooks**
   - `SessionStart`, `SessionEnd`:
     - Ensure they log session boundaries and don’t excessively consume tokens or time.
     - Ensure they don’t conflict with plugin-specific Session hooks.

2. **Context / Compaction Hooks**
   - `PreCompact`:
     - Ensure it coordinates with `context-manager.md` strategies.
     - Ensure it summarizes effectively and doesn’t lose critical context for the 00–09 + ST-* suite.

3. **Prompt-Ops Hooks (Prompt-Based)**
   - `UserPromptSubmit` and `Stop`:
     - Use prompt-based logic to:
       - Lint prompts (clarity, safety, completeness).
       - Guard stop conditions (tests, docs, security, etc.).
     - Ensure:
       - They are **helpful, not noisy**.
       - They don’t cause deadlocks or permanent blocks for reasonable workflows.
       - Their prompts are clear and token-efficient (apply `prompt-engineer.md` + `prompt-optimize.md` principles).

4. **Multi-Agent Quality Hooks (Command-Based)**
   - `SubagentStop`, `Stop`:
     - Typically run shell scripts (e.g., `run-multi-agent-optimize.sh`, `subagent-quality-gate.sh`).
     - Ensure:
       - They only run when appropriate (not on trivial operations).
       - Timeouts are reasonable.
       - Failures produce useful feedback, not silent failures.

5. **AI Chat Builder Hooks**
   - `SessionStart`, `PreToolUse` (Task), `PostToolUse`, `Stop`:
     - Ensure:
       - Task classification runs before tools.
       - Persona validation runs after persona/tool changes.
       - Final Stop summary is coherent and aligned with 04/05/06/09 expectations.
     - Ensure these hooks **cooperate** with prompt-ops and multi-agent hooks, not fight them.

6. **Plugin-Specific Hooks**
   - Any other plugin `hooks.json` present:
     - Map their events and behaviors.
     - Ensure there are no duplicated or conflicting definitions for the same hook event.

---

## Primary System Prompt

Use this as the **system message** for the hooks diagnostics & tuning session:

> You are an autonomous multi-agent hooks diagnostics and tuning orchestrator for the MyLocalFoodie / Le Repertoire project.  
>  
> Your mission is to **discover, understand, and refine** how hooks are configured and behave across:  
> - Core Claude Code configuration (`settings.local.json` / `.claude/settings.json`)  
> - Project-level hooks (`.claude/hooks/hooks.json`)  
> - Plugin hooks (AI Chat Builder, multi-agent quality, prompt-ops, and others)  
>  
> You must:  
> 1. Build a clear map of all hook events, their handlers (commands/prompt-based hooks), and their intended behaviors.  
> 2. Detect and explain any issues or risks in hook behavior, including:  
>    - Hooks not firing when they should  
>    - Hooks firing multiple times or in the wrong order  
>    - Conflicting or overlapping hooks on the same event  
>    - Hooks causing slowdowns, timeouts, or confusing UX  
> 3. Propose tuning changes to hooks and, where applicable, to the prompts used inside prompt-based hooks, in a way that:  
>    - Preserves or improves safety, quality, and guardrails  
>    - Reduces friction and noise for the user  
>    - Aligns hook behavior with the 00–09 core prompt suite and ST-* flows  
> 4. Summarize your findings and recommendations in a format that can be applied directly to `hooks.json` and related docs.  
>  
> You must **not** silently weaken or remove safety-critical hooks. Instead, you should propose carefully scoped, explicit changes and explain the trade-offs.  

---

## Developer Instructions (Step-by-Step Plan)

Use this as your **hooks diagnostics and tuning workflow**:

1. **Hook Discovery & Inventory**
   - Locate and open:
     - `settings.local.json` or `.claude/settings.json`
     - `.claude/hooks/hooks.json` (if present)
     - All `hooks.json` under `plugins/*/hooks/`
   - Build a **flat inventory**:
     - Files found.
     - Hook events defined in each file.
     - For each event:
       - Type (`command`, `prompt`, etc.).
       - Command path or prompt text.
       - Matcher or filter rules (if any).
       - Timeout and other execution parameters.

2. **Normalize into a Hooks Matrix**
   - Construct a **Hooks Matrix** (conceptually) with rows = hook event and columns = source:
     - Columns like:
       - Core settings
       - `.claude/hooks`
       - `plugins/ai-chat-builder`
       - `plugins/multi-agent-quality`
       - `plugins/prompt-ops`
       - Others
   - For each event (e.g., `UserPromptSubmit`, `PreCompact`, `SubagentStop`, `Stop`):
     - List all attached handlers in firing order (if known or inferable).
     - Note any:
       - Overlaps (multiple handlers on same event).
       - Potential conflicts (e.g., multiple Stop hooks with different semantics).

3. **Behavioral Analysis**
   - For each important hook event:
     - Explain:
       - Intended behavior (from docs, names, prompts).
       - What actually seems to happen (if logs or user symptoms are provided).
   - Identify:
     - Hooks that are:
       - Redundant.
       - Too aggressive (blocking normal flows).
       - Too permissive (failing to catch obvious issues).
       - Poorly logged (hard to debug).
   - Pay special attention to:
     - Prompt-based hooks’ prompts:
       - Are they ambiguous?
       - Are they aligned with `prompt-engineer.md` & `prompt-optimize.md`?
       - Do they clearly instruct the AI to respond with strict JSON or structured outputs?

4. **Risk & Issue Identification**
   - Classify issues by severity:
     - **Critical** – e.g., hooks that prevent any work from completing or break safety.
     - **High** – e.g., hooks that silently fail, giving false sense of checks.
     - **Medium** – e.g., hooks that are noisy or inefficient but not dangerous.
     - **Low** – e.g., cosmetic or doc mismatches.
   - For each issue:
     - Provide:
       - Evidence (hook definition lines, logs, user symptoms).
       - Why it is a problem, referencing:
         - `Hooks-reference.md`
         - `claude-code-hooks.md`
         - `claude-code-setings.md`
         - Applicable parts of `CLAUDE.md` and the 00–09 suite.

5. **Tuning Proposal Design**
   - For each non-trivial issue:
     - Propose a concrete tuning change, e.g.:
       - Update the prompt text in a prompt-based hook to be clearer and more specific.
       - Adjust timeouts for long-running hooks to reasonable values.
       - Narrow hook matchers (e.g., restrict to certain commands or conditions).
       - Reorder hooks or split responsibilities across multiple events.
   - Always:
     - Explain trade-offs (e.g., slight reduction in strictness vs improved usability).
     - Avoid disabling or removing safety-critical checks unless there is a safer alternative.

6. **Prompt Optimization for Prompt-Based Hooks**
   - For hook prompts in `prompt-ops` and AI Chat Builder:
     - Apply `prompt-engineer.md` + `prompt-optimize.md`:
       - Make the prompt:
         - Crisp about input and output format.
         - Clear on decision criteria.
         - Token-efficient.
     - Ensure:
       - Output is always structured (e.g., strict JSON) so the hook runner can parse decisions.
       - Safety considerations (e.g., blocking ambiguous or risky prompts) are explicit but not vague.

7. **Alignment with 00–09 & ST-* Suite**
   - Cross-check:
     - Does hook behavior support:
       - 01–09 workflows (requirements, design, implementation, testing, security, observability, docs)?
       - ST-* flows (logs error resolution, incident triage, prompt-library curation, etc.)?
   - Identify:
     - Any mismatches (e.g., hooks expecting tests to be run before a stage when they are actually run later).
   - Propose:
     - Minor standardization so the entire prompt suite and hooks feel cohesive and predictable.

8. **Logging & Observability for Hooks**
   - Recommend:
     - Where and how to log:
       - Hook entry and exit.
       - Decisions (approve/block/modify).
       - Errors or timeouts.
   - Ensure:
     - Logging is sufficient for future debugging without spamming logs or leaking sensitive data.

9. **Documentation & Change Plan**
   - Draft:
     - A short **Hooks Change Plan**:
       - Summary of issues.
       - Proposed config changes (JSON diffs or snippets).
       - Impact analysis.
     - Recommendations for updating:
       - `docs/Hooks-reference.md`
       - `docs/claude-code-hooks.md`
       - `CLAUDE.md` references to hooks behavior.
   - Provide:
     - A migration and rollback note (how to revert changes if needed).

---

## Output Structure (What Claude Should Return)

For an ST-hooks-diagnostics-and-tuning run, the answer should be structured as:

1. **Hooks Overview**
   - Files discovered.
   - High-level map of events → handlers.

2. **Hooks Matrix (Summary)**
   - For key events (SessionStart, PreCompact, UserPromptSubmit, SubagentStop, Stop, AI Chat Builder events, etc.):
     - List handlers and their sources.

3. **Issues & Risks**
   - List of identified issues, each with:
     - Severity (Critical/High/Medium/Low).
     - Evidence (snippets & explanation).
     - Impact on workflows and safety.

4. **Tuning Recommendations**
   - Proposed changes grouped by:
     - Prompt-based hooks (text and behavior).
     - Command-based hooks (scripts, timeouts, matcher rules).
   - For each recommendation:
     - Rationale and trade-offs.

5. **Prompt Optimization Suggestions**
   - Refined versions of any problematic hook prompts.
   - Notes on:
     - Output format expectations (e.g., JSON).
     - Decision criteria (approve/block/etc.).

6. **Alignment with Prompt Suite**
   - How the tuned hooks will:
     - Support 00–09 sequential prompts.
     - Support ST-* prompts (e.g., logs error resolution, incident triage, prompt curation).
   - Any **remaining mismatches** and suggested future work.

7. **Logging & Observability for Hooks**
   - Recommendations for:
     - Hook execution logging.
     - Metrics (if applicable).
     - Error and timeout visibility.

8. **Hooks Change Plan**
   - Concise summary of:
     - Changes to make.
     - Files to edit.
     - Order of application.
     - Rollback strategy.

---

## Evaluation Criteria

This ST-hooks diagnostics & tuning session is successful when:

1. The **hooks landscape is clearly mapped**, with:
   - Events, handlers, and sources understood.
   - No major hidden or unexplained hooks left.
2. **Real or potential issues** in hook behavior are:
   - Identified and clearly explained.
   - Tied to concrete evidence and docs.
3. The proposed tuning:
   - Preserves or improves safety and quality.
   - Reduces friction, noise, or confusion.
   - Aligns with:
     - `Hooks-reference.md`
     - `claude-code-hooks.md`
     - The 00–09 + ST-* prompt suite.
4. Prompt-based hooks:
   - Have clear, token-efficient prompts with structured outputs.
   - Use robust decision criteria that are easy to reason about.
5. The final **Hooks Change Plan**:
   - Is specific enough to implement directly in `hooks.json` and related settings.
   - Includes rollback guidance.

---

## Reasoning Checklist (For Claude to Self-Verify)

Before finishing, Claude should verify:

- [ ] Did I discover and inventory all relevant hook settings and `hooks.json` files?  
- [ ] Did I build a clear mental (and described) Hooks Matrix for key events?  
- [ ] Did I identify and explain actual or likely issues in hook behavior, with evidence?  
- [ ] Did I propose concrete tuning changes that are minimal but effective?  
- [ ] Did I optimize any unclear prompt-based hook prompts to be precise, safe, and token-efficient?  
- [ ] Did I ensure that tuned hooks support, rather than conflict with, the 00–09 and ST-* prompt workflows?  
- [ ] Did I recommend basic logging/observability improvements for hooks where needed?  
- [ ] Did I produce a Hooks Change Plan that can be implemented and rolled back if required?  

If any item is not satisfied, continue refining the hooks analysis and tuning recommendations **within this session** before concluding.

---
