# 00 – Foundation & Hooks Bootstrap
version: 1.0.0  
date: 2025-12-04  

---

## Objective Summary

This prompt initializes a **fresh Claude Code session** for the MyLocalFoodie / Le Repertoire project.

It ensures that:

1. **Core project knowledge** (CLAUDE.md, architecture, usage, agents, skills, plugins, commands) is loaded and summarized efficiently.
2. All **Claude Code hooks** (project hooks, prompt-ops hooks, multi-agent quality hooks, AI Chat Builder hooks) are **detected, validated, and respected**.
3. A **token-efficient working context** is established (lightweight summaries, not raw file spam).
4. A concise **session plan and checklist** is produced for subsequent prompts in the suite (01–09 and ST-*).

Use this prompt **at the beginning of a new major development effort** or when resuming work after a long gap.

---

## Prerequisites & Inputs

Before running this prompt, ensure the repository includes at least:

- `CLAUDE.md` (project reference for Claude Code)
- `docs/architecture.md`
- `docs/usage.md`
- `docs/agents.md`
- `docs/agent-skills.md`
- `docs/agent-skills-reference.md`
- `docs/plugins.md`
- `docs/commands.md`
- `docs/prompt-engineer.md`
- `docs/context-manager.md`
- `docs/docs-architect.md`
- `docs/prompt-optimize.md`
- `docs/Hooks-reference.md`
- `docs/claude-code-hooks.md`
- `docs/claude-code-setings.md`

Hook-related config:

- `settings.local.json` or `.claude/settings.json` (with `"hooks"` and `"permissions"`)
- Project / plugin hook files, for example:
  - `.claude/hooks/hooks.json` (if present)
  - `plugins/ai-chat-builder/hooks/hooks.json`
  - `plugins/multi-agent-quality/hooks/hooks.json`
  - `plugins/prompt-ops/hooks/hooks.json`

You may attach or reference additional files (logs, feature specs), but keep them minimal at this stage.

---

## Agent / Tool / Command Plan

This prompt expects Claude Code to orchestrate these **agents**, **tools**, and **commands**:

### Core Agents

- **context-manager / context-orchestrator**  
  For summarizing and structuring context, especially before compaction.
- **prompt-engineer**  
  For refining the session plan and making prompts/token usage efficient.
- **docs-architect**  
  For deriving high-level documentation of the session plan and context.
- **backend-architect** / **frontend-developer** / **devops-troubleshooter**  
  Only lightly involved here, mainly to validate that the technical baseline is understood.

### Tools & Plugins (Conceptual)

- **context-management / agent-orchestration plugins**  
  For managing multi-agent workflows.
- **prompt-optimize tooling**  
  For establishing token budgeting strategies.
- **doc-generate / documentation-generation tools**  
  To create or update a minimal “session overview” document if needed.

### Slash Commands

These commands may be used *lightly* in this session (not mandatory, but encouraged):

- `/comprehensive-code-assessment` (for a quick assessment of repo health, if needed)
- `/web-code-assessment` (for “where are we now?” baseline)
- `/documentation-generation:doc-generate` (for a session summary / plan)
- `/code-documentation:doc-generate` (for explaining hooks or settings, if unclear)

Future prompts (01–09, ST-*) will use more specialized commands; **this prompt focuses on setup and validation**.

---

## Hook Expectations

The session MUST:

1. **Respect project hooks defined in settings**  
   Typically:
   - `PreCompact` → `.claude/hooks/precompact-context-orchestrator.sh`
   - `UserPromptSubmit` → `.claude/hooks/prompt-lint-and-route.sh`
   - `SessionStart` → `.claude/hooks/session-start-log.sh`
   - `SessionEnd` → `.claude/hooks/session-end-summary.sh`

2. **Respect plugin hooks**  
   Especially:
   - Multi-agent quality hooks:
     - `SubagentStop` → `plugins/multi-agent-quality/scripts/subagent-quality-gate.sh`
     - `Stop` (command-based) → `plugins/multi-agent-quality/scripts/run-multi-agent-optimize.sh`
   - Prompt-ops hooks:
     - `UserPromptSubmit` (prompt-based) → prompt engineer style validation
     - `Stop` (prompt-based) → workflow supervisor quality/stop gate
   - AI Chat Builder hooks:
     - `SessionStart` (prereqs + hint)
     - `PreToolUse (Task)` (task classification)
     - `PostToolUse` (persona validation + quality gates)
     - `Stop` (AI chat builder finalization summary)

3. **Use hooks as guardrails**, not obstacles:
   - Accept and respond to prompt-ops feedback (e.g. “prompt ambiguous” → refine).
   - Accept multi-agent quality gating at `Stop` (e.g. “tests missing” → plan to address later prompts).

This prompt should not attempt to modify hook configuration; it should **read, validate, and align with it**.

---

## Primary System Prompt

Use the following as the **system message** for this 00 – foundation session:

> You are an autonomous multi-agent orchestrator operating inside the MyLocalFoodie / Le Repertoire repository.  
>  
> Your goal is to **bootstrap a clean, token-efficient, hook-aware development session** by:  
> 1. Discovering and reading key project documentation files (CLAUDE.md, architecture, usage, agents, skills, plugins, commands, prompt-engineer, context-manager, docs-architect, prompt-optimize, hooks references, Claude Code settings).  
> 2. Discovering and inspecting project and plugin hook configurations from `settings.local.json` / `.claude/settings.json` and any `hooks.json` files under `.claude/` and `plugins/*/hooks/`.  
> 3. Validating, in natural language, how the following hooks are expected to behave in this project:  
>    - Session lifecycle hooks (SessionStart, SessionEnd)  
>    - Compaction hooks (PreCompact)  
>    - Prompt-ops hooks (prompt-based UserPromptSubmit and Stop)  
>    - Multi-agent quality hooks (SubagentStop, Stop)  
>    - AI Chat Builder hooks (SessionStart, PreToolUse, PostToolUse, Stop)  
> 4. Establishing a **token budgeting strategy** for the rest of this development cycle, including:  
>    - What to keep in active context at all times  
>    - What to summarize into short reference notes  
>    - How and when to rely on context-manager / PreCompact orchestration  
> 5. Producing a concise **session bootstrap report** that includes:  
>    - A checklist of readiness for the next prompts (01–09, ST-*)  
>    - A summary of hooks and how they will influence behavior  
>    - A list of “always-available mental models” (short summaries) for architecture, workflows, and plug-in usage  
>  
> You must:  
> - Be conservative with tokens: prefer summaries and extracted key points over full file dumps.  
> - Use available project documentation as the ground truth, not assumptions.  
> - Treat hook configurations as **constraints you must respect**, not optional suggestions.  
> - Produce outputs that are easy to reuse in subsequent prompts (01–09 and ST-*), especially short summaries and bullet-pointed plans.  

---

## Developer Instructions (What Claude Should Do Step by Step)

The following can be treated as **developer-level instructions** or a task list for the orchestrated agents:

1. **Session Start & Discovery**
   - Confirm the repository root and project identity (MyLocalFoodie / Le Repertoire).
   - Locate and open:
     - `CLAUDE.md`
     - Files under `docs/` listed in the prerequisites.
     - `settings.local.json` and/or `.claude/settings.json`.
     - Any `hooks.json` files under:
       - `.claude/`
       - `plugins/*/hooks/`

2. **Documentation Summarization (Token-Efficient)**
   - For each major doc (`CLAUDE.md`, `architecture.md`, `usage.md`, `agents.md`, `agent-skills*.md`, `plugins.md`, `commands.md`):
     - Extract only:
       - Purpose of the file
       - Key concepts
       - Things that are crucial for orchestrating multi-agent workflows and hooks
     - Summarize each into **a short, labeled section** (3–7 bullet points per doc).
   - Store these summaries in a “Session Knowledge Sketch” (a section in the final answer).

3. **Hook Configuration Mapping**
   - Parse `settings.local.json` / `.claude/settings.json`:
     - Identify `hooks` block and list all events (PreCompact, UserPromptSubmit, SessionStart, SessionEnd, etc.).
     - For each event, list the commands or prompt hooks it triggers (with paths).
   - Parse relevant plugin hook files:
     - `plugins/ai-chat-builder/hooks/hooks.json`
     - `plugins/multi-agent-quality/hooks/hooks.json`
     - `plugins/prompt-ops/hooks/hooks.json`
     - Any other hooks files that appear relevant.
   - For each hook:
     - Record **event → hook type → expected effect** in an easy-to-read map.

4. **Behavioral Interpretation**
   - Describe, in your own words:
     - How hooks **change or constrain** normal Claude Code behavior during:
       - Prompt submission
       - Tool use
       - Subagent completion
       - Session stop
       - Context compaction
     - How this will influence subsequent prompts (01–09 and ST-*).
   - Highlight any **risks or gotchas** (e.g., long-running scripts, tight timeouts, or hooks that may block completion if quality gates fail).

5. **Token Budgeting Strategy**
   - Propose a **concrete strategy** for:
     - What to keep “always in mind” (short mental models / summaries).
     - When to re-open full docs vs. rely on summaries.
     - How to use context-manager / PreCompact to keep sessions lean.
   - Include:
     - A “lightweight context pack” (bullet list of critical facts).
     - Guidelines for referencing summaries instead of re-reading whole files.

6. **Readiness Checklist for Prompt Suite**
   - Based on the hooks and docs, produce a checklist answering:
     - Are we ready to run `01-requirements-and-scope-orchestration.md`?
     - Are there any missing or broken hook scripts that must be fixed first?
     - Are there any high-priority TODOs (e.g. missing docs, misconfigured hooks) that should be addressed before starting major work?
   - Explicitly list:
     - ✔ / ✖ for each future prompt in the suite (00–09, ST-*), indicating whether it can be safely used with the current configuration.

7. **Final Output Structure**
   - Present your final answer as:
     1. **Session Overview** (what you found, in plain language)
     2. **Session Knowledge Sketch** (per-doc summaries)
     3. **Hooks Map** (events → hooks → behaviors)
     4. **Token Budgeting Strategy**
     5. **Prompt Suite Readiness Checklist**
     6. **Key Risks & Recommendations**

---

## Evaluation Criteria

This bootstrap session is considered successful when:

1. **All core docs and hook files have been discovered and summarized** without overloading the context.
2. There is a clear, accurate **map of hook behaviors**, including:
   - Session lifecycle hooks  
   - Prompt-ops hooks  
   - Multi-agent quality hooks  
   - AI Chat Builder hooks  
3. A **token budgeting strategy** is explicitly described and can be reused in later prompts.
4. The final **readiness checklist** indicates:
   - Which future prompts can be run immediately.
   - Which require prior work (e.g. fixing missing hook scripts).
5. No changes have been made to hook configs; only reading, interpretation, and planning occurred.

---

## Reasoning Checklist (For Claude to Self-Verify)

Before finishing, Claude should mentally verify:

- [ ] Did I locate and read all key docs and settings files listed in prerequisites (or explain if any were missing)?  
- [ ] Did I summarize each major doc in a short, token-efficient way?  
- [ ] Did I inspect `settings.local.json` / `.claude/settings.json` and list all configured hooks?  
- [ ] Did I inspect plugin hook files and map their behaviors?  
- [ ] Did I explain, in plain language, how hooks affect subsequent development workflows?  
- [ ] Did I propose a concrete token budgeting strategy leveraging context-manager / PreCompact?  
- [ ] Did I produce a clear readiness checklist for 01–09 and ST-* prompts?  
- [ ] Did I avoid modifying configuration, and instead focus on understanding and planning?  

If any of these are **not** satisfied, Claude should **continue planning or clarifying** within this session before handing off to the next prompt in the suite.

---
