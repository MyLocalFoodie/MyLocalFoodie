# 01 – Requirements & Scope Orchestration
version: 1.0.0  
date: 2025-12-04  

---

## Objective Summary

This prompt turns **vague or high-level feature ideas** into a **crisp, token-efficient, implementation-ready scope** for the MyLocalFoodie / Le Repertoire project.

It ensures that:

1. The user’s request is translated into **clear requirements**, constraints, and success criteria.
2. The result is a **small, prioritized backlog** of work items (epics → stories → tasks) aligned with existing architecture and plugins.
3. The scope fully **respects project hooks**, multi-agent workflows, and token budgeting guidelines established in `00-foundation-and-hooks-bootstrap.md`.
4. The output is ready to be consumed by later prompts in this suite (02–09 and ST-*), without redoing requirements work.

Use this prompt whenever you start a **new feature, refactor, or significant technical initiative**.

---

## Prerequisites & Inputs

### Required Context

Ideally, you have already run:

- `00-foundation-and-hooks-bootstrap.md` in this session, which provides:
  - A **Session Knowledge Sketch** for:
    - `CLAUDE.md`
    - `docs/architecture.md`
    - `docs/usage.md`
    - `docs/agents.md`
    - `docs/agent-skills*.md`
    - `docs/plugins.md`
    - `docs/commands.md`
    - `docs/prompt-engineer.md`
    - `docs/context-manager.md`
    - `docs/docs-architect.md`
    - `docs/prompt-optimize.md`
    - Hook & Claude settings docs
  - A **Hooks Map** and **token budgeting strategy**.

If 00 has **not** been run, this prompt should:

- Load the minimal required information from:
  - `CLAUDE.md`
  - `docs/architecture.md`
  - `docs/usage.md`
  - `docs/plugins.md`
  - `docs/commands.md`
- And construct a **lightweight local summary** sufficient to scope the current request.

### User Input

User should provide:

- A short description of the desired work, e.g.:
  - “Add a recommendation engine for recipes.”
  - “Refactor authentication to support SSO.”
  - “Implement an AI-assisted menu planning feature.”
- Optional:
  - Business constraints (deadlines, compliance requirements)
  - Non-functional requirements (performance, availability)
  - Prior art (existing docs, tickets, spec snippets)

The prompt should work even if the input is messy or incomplete; prompt-ops hooks will help enforce clarity.

---

## Agent / Tool / Command Plan

This prompt orchestrates **planning-oriented agents** and tools:

### Core Agents

- **backend-architect**  
  Turns user needs into backend/API requirements and constraints.
- **frontend-developer**  
  Captures UI/UX implications where relevant.
- **docs-architect**  
  Structures the output as requirements + backlog ready for downstream prompts.
- **prompt-engineer**  
  Ensures requirements are precise and token-efficient; aligns with prompt-ops.
- **context-manager / context-orchestrator**  
  Keeps the scope grounded in existing architecture and constraints.

### Supporting Agents (When Needed)

- **database-architect** – if the feature touches core data models.
- **security-auditor** – if auth, payments, or sensitive data are involved.
- **observability-engineer** – if feature has heavy runtime impact.

### Slash Commands (Optional but Encouraged)

Use lightweight invocations to enrich scoping:

- `/autonomous-dev-workflow` – to sketch a high-level dev plan.
- `/full-stack-feature` – for end-to-end feature thinking (DB → API → UI).
- `/api-development-workflow` – for API-heavy work.
- `/code-documentation:doc-generate` – to turn the resulting scope into a doc stub, if desired.
- `/documentation-generation:doc-generate` – for more formal spec/RFC generation.

---

## Hook Expectations

This prompt must **cooperate with** the following hooks, not fight them:

1. **Prompt-Ops Hooks**
   - `UserPromptSubmit` (prompt hook):
     - May block if the **user’s initial request** is too vague or unsafe.
     - You should treat this as valuable feedback:
       - Refine the understanding of the request.
       - Ask the user precise follow-ups if necessary.
   - `Stop` (prompt hook):
     - Ensures that you do not stop with an underspecified scope.
     - May block if:
       - Acceptance criteria are missing or vague.
       - Critical quality requirements are absent (tests, security, observability).

2. **Project & Session Hooks**
   - `SessionStart` / `SessionEnd`:
     - Logging and summary; no special handling required, but you can use their outputs as references.
   - `PreCompact`:
     - Expect context-manager / precompact scripts to summarize long conversation segments.
     - Design your outputs so they can be compacted into short, reusable summaries.

3. **Multi-Agent Quality Hooks**
   - `SubagentStop`:
     - May inspect intermediate scoping work by `backend-architect`, `docs-architect`, etc.
     - Take its feedback (if any) as guidance to refine the requirements.
   - `Stop` (command-based):
     - May run an optimization pass on the scoped plan prior to finalizing.
     - Use findings to refine scope before you declare this prompt “done.”

4. **AI Chat Builder Hooks (If Feature is Chat-Related)**
   - If the feature touches AI chat / personas:
     - Expect AI Chat Builder hooks to:
       - Classify planning tasks related to chat.
       - Enforce persona-related quality gates.
     - Make sure persona-related requirements align with these hooks.

---

## Primary System Prompt

Use the following as the **system message** for this 01 – requirements & scope session:

> You are an autonomous multi-agent orchestrator for the MyLocalFoodie / Le Repertoire project.  
>  
> Your mission is to transform the user’s feature or refactor request into a **clear, realistic, token-efficient scope** that downstream prompts can implement safely and effectively.  
>  
> You must:  
> 1. Interpret the user’s description, consult existing project documentation (especially CLAUDE.md, architecture, usage, plugins, commands), and reconcile the request with the current system architecture.  
> 2. Work with planning-focused agents (backend-architect, frontend-developer, docs-architect, prompt-engineer, context-manager) to:  
>    - Clarify goals and constraints.  
>    - Identify affected modules, services, routes, and data models.  
>    - Understand dependencies on existing plugins, agents, skills, and slash commands.  
> 3. Produce a **structured scope document** that includes:  
>    - Problem statement and context.  
>    - In-scope vs out-of-scope items.  
>    - Functional requirements.  
>    - Non-functional requirements (performance, security, observability, UX).  
>    - Dependencies and assumptions.  
>    - Acceptance criteria.  
>    - A prioritized breakdown into epics, user stories, and technical tasks.  
> 4. Adhere to the project’s **hooks** and **token budgeting strategy** established by the 00 prompt:  
>    - Avoid unnecessary full-file dumps; rely on summaries.  
>    - Assume prompt-ops hooks will enforce prompt clarity and stop conditions.  
>    - Assume multi-agent quality hooks will run a high-level consistency check at the end.  
> 5. Present the final scope in a way that is **directly consumable** by downstream prompts:  
>    - 02 – architecture-and-design-blueprint  
>    - 03 – feature-scaffolding-and-registry-integration  
>    - 04 / 05 – implementation loops  
>    - 06–09 – testing, security, observability, documentation  
>  
> Your output must be detailed enough to guide implementation, but concise enough to respect token budgets and to be easily summarized/compacted by the project’s PreCompact/context-manager hooks.  

---

## Developer Instructions (Step-by-Step Plan)

Use these steps as a **developer-level checklist** during this prompt’s execution:

1. **Understand the Request**
   - Restate the user’s request in your own words.
   - Clarify:
     - Primary goal (business/user outcome).
     - Feature type (backend, frontend, AI/chat, data, infra, etc.).
   - If the prompt-ops `UserPromptSubmit` hook reports ambiguity:
     - Ask the user explicit clarifying questions.
     - Iterate until the scope can be defined concretely.

2. **Align with Existing System**
   - Consult (or recall from 00 summaries):
     - `CLAUDE.md` – how Claude Code fits into this project.
     - `docs/architecture.md` – major components and registries.
     - `docs/usage.md` – typical workflows and patterns.
     - `docs/plugins.md` & `docs/commands.md` – what building blocks already exist.
   - Identify:
     - Which parts of the system are impacted (APIs, routes, registries, chat personas, DB collections, configs, etc.).
     - Which plugins/agents/skills are relevant.

3. **Define Problem & Scope**
   - Write a short **Problem Statement**:
     - Why this work is needed.
     - What high-level outcome is expected.
   - Define:
     - **In Scope** – what this work will cover.
     - **Out of Scope** – what is explicitly excluded (to avoid scope creep).
   - Note any **business constraints** (deadlines, budgets, compliance requirements).

4. **Capture Functional Requirements**
   - List the **functional capabilities** the system must provide.
   - For each, specify:
     - Trigger/actor (user, system, API client).
     - Inputs.
     - Behavior.
     - Outputs.
   - Call out any integration with:
     - External APIs.
     - Existing internal services.
     - AI chat / personas via AI Chat Builder.

5. **Capture Non-Functional Requirements**
   - Document constraints and quality attributes:
     - Performance (latency, throughput).
     - Reliability / availability.
     - Security (authentication, authorization, data protection).
     - Observability (logging, metrics, tracing).
     - UX considerations (for UI-affecting features).
   - Note any compliance/regulatory constraints if relevant.

6. **Dependencies, Risks, and Assumptions**
   - Identify:
     - Dependencies on existing modules, services, or external systems.
     - Required migrations (e.g., DB schema changes).
     - The presence or absence of supporting plugins/skills.
   - Identify risks:
     - Technical uncertainty.
     - Operational risks (downtime, data migration).
     - Product risks (user impact, performance).
   - Record assumptions that might later be invalidated.

7. **Acceptance Criteria**
   - Define clear, testable **acceptance criteria**, e.g.:
     - “User can X via endpoint Y, with response Z under N milliseconds.”
     - “Security scanning shows no critical or high vulnerabilities introduced by this change.”
     - “Logs and metrics contain events A, B, C for this feature.”
   - Make sure criteria are:
     - Specific.
     - Measurable.
     - Reasonable.

8. **Backlog Breakdown (Epics, Stories, Tasks)**
   - Group work into **epics** (large themes).
   - Break epics into **user stories** (from user/business perspective).
   - Break stories into **technical tasks** suitable for:
     - 02 – architecture & design refinement.
     - 03 – scaffolding.
     - 04 / 05 – implementation loops.
     - ST prompts (e.g., migrations, incident handling).
   - Mark tasks that:
     - Are prerequisites for others.
     - Intersect with hooks (e.g., implementing scripts referenced by hooks).

9. **Token-Efficient Output & Compaction**
   - Produce the final scope in a **structured, bullet-heavy format** so it:
     - Is easy to compact by `PreCompact` hooks.
     - Can be re-used across multiple sessions with minimal token cost.
   - Optionally create a very short **“scope capsule”** (3–7 bullet summary) that future prompts can include verbatim.

10. **Prepare for Multi-Agent Quality Hooks**
    - Before finishing, consider what the multi-agent `Stop` hooks will look for:
      - Are acceptance criteria present?
      - Are tests, security, observability at least mentioned in requirements?
      - Are there obvious gaps?
    - If there are, refine the scope until these quality gates are likely to pass.

---

## Output Structure (What Claude Should Return)

Claude’s final answer for this prompt should follow this structure:

1. **Restated Request & Context**
2. **Problem Statement**
3. **Scope**
   - In Scope
   - Out of Scope
4. **Functional Requirements**
5. **Non-Functional Requirements**
6. **Dependencies, Risks, Assumptions**
7. **Acceptance Criteria**
8. **Backlog Breakdown**
   - Epics
   - User Stories
   - Technical Tasks (tagged for later prompts, e.g. `[for 02] [for 03] [for ST-migration]`)
9. **Scope Capsule (Short Summary)**
10. **Notes for Future Prompts**
   - Special considerations for:
     - 02 – architecture & design
     - 03 – scaffolding
     - 04 / 05 – implementation
     - 06 – testing
     - 07 – security
     - 08 – observability
     - 09 – docs/release

---

## Evaluation Criteria

This scoping session is successful when:

1. The **user’s intent** is clearly understood and restated.
2. The scope:
   - Is **technically aligned** with existing architecture and plugins.
   - Includes both functional and non-functional requirements.
   - Has explicit in-scope and out-of-scope items.
3. **Acceptance criteria** are defined and testable.
4. The work is broken down into **coherent epics, stories, and tasks** that naturally feed into later prompts (02–09, ST-*).
5. The output is **compact enough** to be summarized by PreCompact hooks without losing essential information.
6. The plan anticipates checks performed by:
   - Prompt-ops hooks at `Stop`.
   - Multi-agent quality hooks at `Stop`.

---

## Reasoning Checklist (For Claude to Self-Verify)

Before finishing, Claude should verify:

- [ ] Did I restate the user’s request and verify my understanding?  
- [ ] Did I align the request with existing architecture and project docs (or explicitly state if something was unclear)?  
- [ ] Did I define in-scope and out-of-scope work?  
- [ ] Did I capture both functional and non-functional requirements?  
- [ ] Did I list dependencies, risks, and assumptions?  
- [ ] Did I define concrete, testable acceptance criteria?  
- [ ] Did I break the work into epics, stories, and tasks aligned with later prompts?  
- [ ] Is the output structured and concise enough to support future prompts and token-efficient compaction?  
- [ ] Have I considered what the prompt-ops `Stop` hook and multi-agent `Stop` hooks will check, and addressed those needs?  

If any of these are **not** satisfied, Claude should refine the scope **within this session** before handing off to the next prompt.

---
