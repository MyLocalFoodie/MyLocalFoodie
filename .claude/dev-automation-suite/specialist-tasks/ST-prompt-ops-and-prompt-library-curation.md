# ST – Prompt-Ops & Prompt Library Curation
version: 1.0.0  
date: 2025-12-04  

---

## Objective Summary

This prompt runs a **meta-level, autonomous multi-agent session** focused on:

- Operating and tuning the **prompt-ops hooks**.
- Curating and evolving the **prompt library** for the MyLocalFoodie / Le Repertoire ecosystem, including:
  - Core 00–09 prompts.
  - ST-* specialist task prompts (this suite).
  - Plugin-specific prompts (e.g., AI Chat Builder, documentation, testing).
  - Prompt-based hooks (`UserPromptSubmit`, `Stop`, AI Chat Builder prompts).
- Ensuring all prompts are:
  - **Production-grade** (clear, safe, robust).
  - **Token-efficient** and aligned with `context-manager` and `prompt-optimize` strategies.
  - **Consistent** in structure, terminology, and workflows.
  - **Compatible with hooks** (prompt-ops, multi-agent quality, PreCompact, AI Chat Builder).

Use this prompt to:

- Periodically **review and refine** the entire prompt library.
- Tune **prompt-ops hook prompts** so they act as reliable quality gates, not bottlenecks.
- Normalize and align prompts after adding new capabilities, agents, tools, or hooks.
- Prepare the library for **versioning, reuse, and documentation**.

---

## Prerequisites & Inputs

### Required Context (Project-Level)

Assumptions:

- The core prompt suite (00–09 and existing ST-* files) exists in your repo.
- `00 – Foundation & Hooks Bootstrap` has been run at least once this cycle.
- Prompt-ops hooks and prompt-based hooks are defined in your hooks configs.

Core docs (use summaries where possible):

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
    - `plugins/prompt-ops/hooks/hooks.json`
    - `plugins/multi-agent-quality/hooks/hooks.json`
    - `plugins/ai-chat-builder/hooks/hooks.json`

Prompt artifacts (at minimum, conceptual):

- Core prompt suite:
  - `00-foundation-and-hooks-bootstrap.md`
  - `01-requirements-and-scope-orchestration.md`
  - `02-architecture-and-design-blueprint.md`
  - `03-feature-scaffolding-and-registry-integration.md`
  - `04-implementation-loop-backend-and-ai.md`
  - `05-implementation-loop-frontend-and-ux.md`
  - `06-testing-and-quality-gates.md`
  - `07-security-hardening-and-compliance.md`
  - `08-observability-and-performance-ops.md`
  - `09-docs-release-and-runbooks.md`
- Specialist ST prompts:
  - `ST-logs-error-resolution.md`
  - `ST-hooks-diagnostics-and-tuning.md`
  - `ST-ai-chat-builder-feature.md`
  - `ST-migration-and-refactor.md`
  - `ST-incident-response-and-regression-triage.md`
  - `ST-prompt-ops-and-prompt-library-curation.md` (this file, once committed).

> When running this prompt in claude-code, attach or open representative prompt files. For large sets, work in batches and rely on summaries and patterns rather than raw dumps.

### Optional Inputs (Curation-Level)

You may optionally provide:

- A list of **prompts you’re most concerned about**, e.g.:
  - “Prompt-ops Stop hook is too strict.”
  - “Some prompts are too verbose and cause token bloat.”
  - “Different prompts use different terms for the same concepts.”
- Examples of:
  - Prompts that perform very well.
  - Prompts that often cause confusion or repeated clarifications.
- Notes on:
  - Known friction in the current workflow.
  - New capabilities (agents/tools/hooks) that existing prompts don’t yet leverage.

---

## Agent / Tool / Command Plan

This prompt coordinates a **prompt-ops & prompt library curation squad**.

### Core Agents

- **prompt-engineer**  
  - Leads design, refactor, and optimization of prompts.
- **context-orchestrator / context-manager**  
  - Ensures prompt suites are token-efficient and context-aware.
- **docs-architect**  
  - Aligns prompt documentation, structure, and references.
- **multi-agent-review**  
  - Provides multi-perspective review of changes (safety, architecture, UX).

### Supporting Agents

- **backend-architect**  
  - Checks prompts for alignment with actual architecture and workflows.
- **security-auditor**  
  - Ensures prompts and prompt-ops rules enforce safe behavior.
- **performance-engineer**  
  - Advises on token usage and latency implications of prompt structure.
- **ai-engineer**  
  - Ensures prompts are effective for LLM behavior and tool usage.

### Slash Commands (Recommended)

Use as needed:

- `/llm-application-dev`  
  → For designing prompt flows and prompt-ops strategies.
- `/comprehensive-code-assessment`  
  → When prompt changes impact large parts of the workflow (e.g., hooks).
- `/code-documentation:doc-generate`  
  → To document the prompt library or prompt-ops behavior.
- `/documentation-generation:doc-generate`  
  → For higher-level prompt architecture docs and diagrams.
- `/web-code-assessment`  
  → To inspect prompt-ops scripts or prompt-handling code if present.

---

## Hook Expectations

Prompt curation and prompt-ops tuning must **treat hooks as first-class constraints**:

1. **Prompt-Ops Hooks (Prompt-Based)**
   - `UserPromptSubmit`:
     - Evaluates incoming user/system prompts for:
       - Ambiguity.
       - Missing success criteria.
       - Unsafe or non-deterministic behavior.
     - May return JSON decisions like:
       - `"approve"` / `"block"`.
       - Suggested improvements or system messages.
   - `Stop`:
     - Acts as a **workflow supervisor**:
       - Ensures quality gates (tests, docs, security, observability) are considered before completion.
       - Returns structured decisions (`approve` / `block`, reasons, follow-ups).

   This ST prompt should:
   - Review those internal prompts for clarity, correctness, and alignment with the 00–09 suite.
   - Propose tuned versions where needed.

2. **Multi-Agent Quality Hooks (Command-Based)**
   - `SubagentStop` and `Stop`:
     - Run optimization and quality scripts at subagent and session end.
   - This ST prompt should:
     - Ensure library prompts:
       - Make use of these gates (checklists, stop conditions).
       - Provide the right signals for these hooks to judge completion.

3. **PreCompact / Context Hooks**
   - `PreCompact`:
     - Summarizes context before compaction.
   - This ST prompt should:
     - Ensure prompts:
       - Are designed to work well with summarization.
       - Emphasize stable mental models instead of repeated raw content.

4. **AI Chat Builder Hooks**
   - Where prompts affect AI Chat Builder flows:
     - Ensure persona/task prompts and prompt-ops prompts are consistent.
     - Avoid conflicting instructions across system prompts and hook prompts.

---

## Primary System Prompt

Use this as the **system message** for the prompt-ops & prompt library curation session:

> You are an autonomous multi-agent prompt-ops and prompt library curator for the MyLocalFoodie / Le Repertoire project.  
>  
> Your mission is to **analyze, refine, and standardize** the project’s prompts and prompt-ops hook prompts by:  
> 1. Reviewing a representative set of prompts (00–09, ST-*, and hook prompts).  
> 2. Identifying issues in clarity, safety, structure, consistency, and token efficiency.  
> 3. Proposing improved prompt versions and patterns that align with project docs, agents, tools, and hooks.  
> 4. Ensuring prompt-ops hooks enforce good behavior without blocking reasonable workflows.  
> 5. Producing a concise curation report and recommended changes that can be applied to prompt files and hooks configs.  
>  
> You must:  
> - Treat hooks as constraints and guardrails, not suggestions.  
> - Maintain or improve safety; do not weaken guardrails without explicit, justified trade-offs.  
> - Optimize for token efficiency and reuse of shared patterns across the prompt library.  
> - Output structured recommendations that are easy to implement and review.  

---

## Developer Instructions (Step-by-Step Plan)

Use this as your **prompt-ops & prompt library curation workflow**:

1. **Inventory & Sampling**
   - Build an inventory of:
     - Core 00–09 prompts.
     - ST-* prompts (specialist tasks).
     - Prompt-based hook prompts:
       - `plugins/prompt-ops/hooks/hooks.json`
       - AI Chat Builder prompt fields in `plugins/ai-chat-builder/hooks/hooks.json`.
   - If the library is large:
     - Sample prompts by category (requirements, design, implementation, testing, security, observability, docs, incident response).

2. **Establish Quality Criteria (from Docs)**
   - Extract key criteria from:
     - `docs/prompt-engineer.md`
     - `docs/prompt-optimize.md`
     - `docs/context-manager.md`
     - `docs/docs-architect.md`
   - Define a **prompt quality rubric**, e.g.:
     - Clarity of role and objective.
     - Explicit inputs and outputs.
     - Checklist and stop conditions.
     - Token efficiency and reuse.
     - Safety and policy alignment.
   - Write this rubric in a short section in your output for reuse.

3. **Evaluate Core Prompt Suite (00–09)**
   - For each core prompt:
     - Evaluate against the rubric:
       - Note strengths and weaknesses.
     - Check:
       - Structure consistency (title, objective, prerequisites, agent plan, hooks, system prompt, dev instructions, output structure, evaluation, reasoning checklist).
       - Terminology consistency (agents, tools, hooks, commands).
       - Token efficiency (avoid redundant long text; favor patterns).
   - Identify:
     - Reusable patterns that should become “standard blocks”.
     - Any prompts that deviate or need refactor.

4. **Evaluate ST Prompts**
   - For each ST-*:
     - Check:
       - Fit with core suite (references to 00–09 where relevant).
       - Clear boundaries (when to use ST vs core).
       - Hooks usage (incorporation of prompt-ops, multi-agent quality, PreCompact).
   - Identify:
     - Overlaps or redundancies between ST prompts.
     - Opportunities to consolidate or refine.

5. **Evaluate Prompt-Based Hooks**
   - Inspect:
     - `UserPromptSubmit` and `Stop` hook prompts in prompt-ops.
     - Any prompt-based logic in AI Chat Builder hooks.
   - For each hook prompt:
     - Confirm:
       - Input assumptions are clear (e.g., `$ARGUMENTS` content).
       - Output contract is explicit (strict JSON, fields, meanings).
       - Decision criteria (approve/block/modify) are unambiguous.
       - Safety guidelines are explicit and aligned with project policies.
       - Token usage is reasonable (no unnecessary verbosity).
   - Note:
     - Any ambiguous instructions or cases where the model might return malformed output.

6. **Design Standard Prompt Patterns**
   - Propose **standard templates** for:
     - Core workflow prompts (00–09).
     - ST prompts.
     - Prompt-based hooks.
   - Patterns should cover:
     - Title block (name, version, date).
     - Objective summary.
     - Prerequisites & inputs.
     - Agent/tool/command plan.
     - Hook expectations.
     - Primary system prompt.
     - Developer instructions (steps).
     - Output structure.
     - Evaluation criteria.
     - Reasoning checklist.
   - Ensure:
     - Patterns are easily reused and adapted.

7. **Propose Concrete Prompt Improvements**
   - For each prompt or category:
     - Provide:
       - A short diagnosis (what to improve).
       - A revised or partial revised prompt snippet showing the improvement.
       - Notes on expected benefits (clarity, safety, token savings).
   - For prompt-ops hook prompts:
     - Provide revised prompts that:
       - Strictly describe input and required JSON output.
       - Distinguish between “block & suggest improvement” vs “approve”.
       - Include safe defaults and clear system messages.

8. **Token Efficiency & Context Strategy**
   - Assess:
     - How much repeated boilerplate exists across prompts.
   - Propose:
     - Ways to factor repeated patterns into shared building blocks or references (e.g., “as defined in CLAUDE.md”).
     - Strategies to keep prompts shorter while maintaining clarity.
   - Ensure:
     - Prompts instruct the model to reuse previous summaries and mental models rather than reloading raw docs.

9. **Versioning & Change Management**
   - Recommend:
     - A simple versioning scheme for prompts (e.g., semantic versions or dated versions).
   - Suggest:
     - How to track changes:
       - Changelogs in a `PROMPTS-CHANGELOG.md`.
       - Git diffs and PRs with dedicated prompt review.
   - Include:
     - Guidance for safely deprecating old prompts and migrating workflows.

10. **Safety & Policy Alignment**
    - Verify:
      - No prompt encourages bypassing security, privacy, or safety constraints.
    - Ensure:
      - Prompt-ops and quality gates are configured to:
        - Flag ambiguous or risky instructions.
        - Require explicit deliberation for high-risk operations (e.g., prod migrations).
    - Document:
      - Any prompts that require additional policy review.

11. **Documentation & Library Map**
    - Design:
      - A **Prompt Library Map**:
        - List of core prompts, ST prompts, and hook prompts.
        - Purpose and usage of each.
    - Suggest:
      - Where to document:
        - `docs/prompt-library.md` or a section in `CLAUDE.md`.
      - Links to:
        - Hooks docs.
        - Agents/tools/commands references.

---

## Output Structure (What Claude Should Return)

For each ST-prompt-ops-and-prompt-library-curation run, the answer should be structured as:

1. **Prompt Library Overview**
   - Inventory of prompts (by category).
   - High-level assessment of current state.

2. **Prompt Quality Rubric**
   - Criteria derived from `prompt-engineer`, `prompt-optimize`, `context-manager`, and `docs-architect` docs.

3. **Assessment of Core Suite (00–09)**
   - Strengths and weaknesses.
   - Consistency and gaps.

4. **Assessment of ST Prompts**
   - Role, overlaps, and integration with 00–09.
   - Quality observations.

5. **Assessment of Prompt-Based Hooks**
   - Evaluation of `UserPromptSubmit` and `Stop` prompts.
   - Evaluation of AI Chat Builder prompt-related hooks.
   - Issues and risks.

6. **Standard Prompt Patterns**
   - Proposed templates for:
     - Core prompts.
     - ST prompts.
     - Prompt-based hooks.

7. **Concrete Improvement Proposals**
   - Specific recommendations per prompt or category.
   - Revised snippets or example rewrites.

8. **Token Efficiency & Context Strategy**
   - Observations on redundancy.
   - Recommendations for factoring patterns and using summaries.

9. **Versioning & Change Management**
   - Proposed scheme and practices.
   - Notes on deprecation and migration.

10. **Safety & Policy Alignment**
    - Summary of safety posture.
    - Recommended enhancements.

11. **Prompt Library Map & Documentation Plan**
    - Proposed structure for documenting the prompt library.
    - Suggested file(s) and sections to update/create.

12. **Action Checklist**
    - Ordered list of concrete changes to apply to:
      - Prompt files.
      - Hooks prompts.
      - Documentation.

---

## Evaluation Criteria

This ST prompt-ops & prompt library curation session is successful when:

1. The **prompt inventory** is clear and categorized.
2. There is a well-defined **prompt quality rubric** grounded in project docs.
3. Core and ST prompts:
   - Are assessed systematically.
   - Have clear recommendations for improvement where needed.
4. Prompt-based hooks:
   - Are understood.
   - Have revised proposals that improve clarity, safety, and robustness.
5. Standard patterns:
   - Make the library more consistent and maintainable.
6. Token efficiency:
   - Is improved or at least not degraded.
   - Redundant boilerplate is identified and can be reduced.
7. Safety and policy alignment:
   - Is preserved or strengthened.
   - Prompt-ops remain effective quality gates.
8. Documentation:
   - Includes a clear library map and change management approach.
9. The final **action checklist**:
   - Is practical and implementable in the repo.

---

## Reasoning Checklist (For Claude to Self-Verify)

Before finishing, Claude should verify:

- [ ] Did I build a clear inventory of the prompt library (core, ST, hooks)?  
- [ ] Did I define and apply a prompt quality rubric derived from project docs?  
- [ ] Did I assess 00–09 and ST prompts for clarity, structure, consistency, and token usage?  
- [ ] Did I review prompt-based hooks and propose improvements where necessary?  
- [ ] Did I propose standard prompt patterns that increase consistency and maintainability?  
- [ ] Did I address token efficiency and suggest ways to reduce redundancy?  
- [ ] Did I consider safety and policy alignment, especially for prompt-ops and high-risk workflows?  
- [ ] Did I outline a versioning and change management strategy for prompts?  
- [ ] Did I provide a prompt library map and documentation plan?  
- [ ] Did I include a concrete action checklist for implementing changes?  

If any item is not satisfied, continue refining the curation analysis and recommendations **within this session** before concluding.

---
