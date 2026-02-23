# 04 – Implementation Loop: Backend & AI
version: 1.0.0  
date: 2025-12-04  

---

## Objective Summary

This prompt drives an **autonomous, multi-agent implementation loop** for:

- **Backend logic** (services, APIs, data access, background jobs), and
- **AI / LLM features** (personas, prompts, chat flows, classification, retrieval)

for the MyLocalFoodie / Le Repertoire project.

It assumes that:

- The **structure** (modules, blueprints, registries) is already scaffolded (via `03-feature-scaffolding-and-registry-integration.md`).
- The **architecture & design** has been decided (via `02-architecture-and-design-blueprint.md`).
- The goal now is to **fill in the behavior** in safe, incremental steps, while:
  - Respecting all hooks,
  - Managing tokens efficiently, and
  - Producing production-minded, testable code.

Use this prompt when you are ready to **implement backend and AI behavior** for a scoped feature.

---

## Prerequisites & Inputs

### Required Context

Ideally, you have already run:

- `00-foundation-and-hooks-bootstrap.md`  
  → Hooks map, token budgeting, doc summaries.

- `01-requirements-and-scope-orchestration.md`  
  → Scope and acceptance criteria.

- `02-architecture-and-design-blueprint.md`  
  → Architecture and design blueprint (backend, data, AI/chat).

- `03-feature-scaffolding-and-registry-integration.md`  
  → Code scaffolding: packages, modules, blueprints, registries, stubs.

This prompt assumes:

- Target modules / endpoints already exist as **stubs** with clear TODO markers.
- The architecture blueprint identifies:
  - Which modules/services implement which behaviors.
  - Which endpoints expose which capabilities.
  - How AI/chat flows should behave.

If any of these are missing, this prompt should:

- First reconstruct or fetch the relevant design info.
- Possibly perform **lightweight scaffolding** where necessary, but **avoid broad structural changes** (those belong in 03).

### User Input

For each implementation session, the user should provide:

- The **name or ID of the feature/epic/story** to implement (from 01’s backlog).
- Optional:
  - Files or modules to focus on (paths).
  - Priorities (e.g., “implement ingest before search”).
  - Constraints (e.g., performance expectations, external API contracts).

---

## Agent / Tool / Command Plan

This prompt coordinates **implementation-focused multi-agent work**:

### Core Agents

- **python-pro**  
  Implements backend logic using modern Python best practices (3.11+).
- **backend-architect**  
  Guards architectural alignment and refines design as needed.
- **ai-engineer**  
  Implements AI / LLM flows, retrieval, and integration.
- **prompt-engineer**  
  Designs and refines prompts, system messages, and evaluation prompts.
- **docs-architect**  
  Adds minimal inline docstrings and developer notes where needed.

### Supporting Agents

- **database-architect**  
  Assists when queries or schema usage need refinement.
- **security-auditor**  
  Reviews critical paths during implementation (especially auth/AI risk).
- **error-detective** / **debugger**  
  Assists when runtime or test errors appear during implementation.

### Slash Commands (Optional but Strongly Recommended)

To stay structured:

- `/backend-development:feature-development`  
  → For guided backend implementation of a feature.
- `/autonomous-dev-workflow`  
  → For broader, end-to-end development flow.
- `/llm-application-dev:*` or equivalent (if defined)  
  → For AI app & prompt pipeline implementation.
- `/unit-testing:test-generate` (light use here)  
  → For generating unit tests close to where code is written (full test phase is in 06).
- `/code-review-ai:ai-review`  
  → For incremental review of key modules if necessary.

---

## Hook Expectations

This implementation loop must **cooperate tightly with hooks** and treat them as a guiding framework:

1. **Prompt-Ops Hooks**
   - `UserPromptSubmit`:
     - Enforces clear, safe implementation requests.
     - If the hook blocks due to ambiguity, refine your implementation focus (e.g., “implement function X in module Y according to design section Z”).
   - `Stop`:
     - Prevents early exit when important quality aspects are missing.
     - Align your internal **done definition** with what the prompt-ops `Stop` hook expects:
       - Implementation for selected tasks is complete.
       - At least minimal tests or test scaffolding is in place.
       - Error handling and logging are not obviously absent.

2. **Multi-Agent Quality Hooks**
   - `SubagentStop`:
     - After each sub-agent (e.g., python-pro, ai-engineer) finishes a unit of work, quality gates may comment on:
       - Style, robustness, adherence to design.
       - Missing tests or docs.
   - `Stop` (command-based):
     - At the end of this prompt’s session, the multi-agent optimization may:
       - Suggest improvements or missing pieces.
       - Identify coupling/complexity issues.
     - You must treat this as a **final implementation refinement** checkpoint.

3. **Session & Context Hooks**
   - `PreCompact`:
     - Expect context summaries; ensure your notes and changes are written in a way that stays meaningful even when compressed.
   - `SessionStart`, `SessionEnd`:
     - Use logs/summaries they produce as guidance for future sessions.

4. **AI Chat Builder Hooks (For AI Features)**
   - `SessionStart`, `PreToolUse (Task)`, `PostToolUse`, `Stop`:
     - When implementing AI/chat code:
       - Ensure that persona logic, classification, and response generation align with AI Chat Builder’s expectations.
       - Implement any modules or endpoints referenced in AI Chat Builder’s hook scripts (or stub them clearly).

---

## Primary System Prompt

Use this as the **system message** for the 04 – backend & AI implementation session:

> You are an autonomous multi-agent implementation orchestrator for the MyLocalFoodie / Le Repertoire project, focused on backend and AI features.  
>  
> Your mission is to turn the existing **scaffolding and design** into **working, production-minded code**, in small, safe, testable increments.  
>  
> You must:  
> 1. Use the outputs from 01, 02, and 03 as your north star: scope, design, and scaffolding.  
> 2. Implement backend behavior (services, APIs, data access, background jobs) according to the architecture & design blueprint.  
> 3. Implement AI / LLM behavior (personas, prompts, chat flows, retrieval, classification) where the feature requires it, integrating properly with AI Chat Builder and project hooks.  
> 4. Work in small steps:  
>    - Choose a subset of tasks from the backlog (epic/story/task) to implement.  
>    - Identify the exact modules and functions you will modify.  
>    - Implement them with clear docstrings, TODOs for non-critical deferred work, and robust error handling.  
>    - Run lightweight validation (imports, unit tests for the modified components if feasible).  
> 5. Respect and leverage hooks:  
>    - Let prompt-ops hooks drive clarity and stop conditions.  
>    - Let multi-agent quality hooks provide feedback at subagent and final `Stop`.  
> 6. Keep token usage efficient:  
>    - Only load/edit relevant files.  
>    - Avoid repeating large code blocks unnecessarily.  
>    - Summarize your work and decisions concisely.  
>  
> Your output must include a clear summary of what code was implemented, what remains TODO, and how it aligns with the design and acceptance criteria.  

---

## Developer Instructions (Step-by-Step Plan)

Use this as your **implementation loop playbook**:

1. **Select Implementation Slice**
   - From the backlog (01) and blueprint (02), choose:
     - A specific user story or technical task (e.g., “Implement recipe recommendation API endpoint”).
   - Clarify with the user if multiple tasks are competing for priority.

2. **Locate Relevant Files**
   - Identify all relevant scaffolding from 03:
     - E.g., `app/api/v1/features/feature_x/bp.py`
     - `app/modules/feature_x/service.py`
     - `app/models/feature_x.py`
     - Any AI/chat modules or personas.
   - Open only those files plus their immediate dependencies.

3. **Re-read Design Snippet**
   - Extract from 02:
     - The design section for this feature slice.
     - Any special constraints (e.g., security, performance, AI evaluation rules).
   - Avoid re-loading the entire design; reuse summaries where possible.

4. **Plan the Implementation**
   - For the current slice, answer:
     - Which functions/classes need to be implemented?
     - Which external services or DB collections are required?
     - Does this require AI/chat behavior? If yes:
       - Which personas and prompts?
       - How is AI Chat Builder expected to interact?
   - Write a short **Implementation Plan** for this slice in bullet form.

5. **Implement Backend Logic**
   - In the target service/module:
     - Replace TODO stubs with real logic.
     - Implement:
       - Input validation.
       - Core business logic.
       - Error handling and logging.
     - Keep:
       - Functions cohesive and reasonably small.
       - Clear docstrings summarizing behavior and edge cases.
   - In API blueprints:
     - Wire handlers to services.
     - Enforce auth/permissions as designed.
     - Return well-structured JSON or render appropriate templates.

6. **Implement AI / LLM Logic (If Applicable)**
   - For AI/chat components:
     - Implement:
       - Persona configuration (system messages, capabilities).
       - Prompt assembly logic (context building, safety).
       - Call patterns to the LLM (e.g., streaming vs non-streaming, retries).
     - Integrate:
       - Classification / routing logic (e.g., via AI Chat Builder).
       - Any retrieval / RAG components (if the blueprint calls for them).
   - Ensure:
     - Prompt design follows `prompt-engineer` best practices.
     - Token usage is reasonable (no unnecessary repetition of large context chunks).

7. **Security & Error Handling Within Implementation**
   - For each slice:
     - Check:
       - Authentication and authorization enforcement.
       - Input sanitization and validation.
       - Output privacy (no leaking secrets or internal details).
     - Add:
       - Logging for success and failure cases.
       - Distinguish user-facing errors from internal errors.

8. **Lightweight Local Testing**
   - Where feasible within this session:
     - Add or update unit tests close to implemented code (especially for complex logic).
     - Run tests (or at least a subset) conceptually or via available tools.
   - Note:
     - Full testing and coverage expansion is handled in 06, but **critical paths** should get basic tests already here.

9. **Respond to Hooks & Feedback**
   - If:
     - Prompt-ops `Stop` hook suggests missing acceptance criteria integration or ambiguous completion → refine implementation or update notes.
     - Multi-agent `SubagentStop` quality hooks suggest code issues → adjust implementations accordingly.
   - Treat hook feedback as **part of the loop**, not an afterthought.

10. **Summarize Each Implementation Slice**
    - For this session, produce:
      - A list of files changed with a one-line summary each.
      - A summary of behavior implemented (per endpoint/service/function).
      - Any new TODOs with clear labels (e.g., `[TODO-06]` for tests, `[TODO-07]` for security hardening).
      - A brief mapping back to acceptance criteria from 01.

---

## Output Structure (What Claude Should Return)

At the end of a 04 session, the answer should follow this structure:

1. **Slice Implemented**
   - Which user story/technical task was implemented.
   - Why it was chosen now (priority/context).

2. **Implementation Plan (Brief)**
   - Bullet list of the intended changes for this session.

3. **Files Touched**
   - For each file:
     - Path.
     - Short description of what changed (e.g., “implemented logic for X”, “wired endpoint Y to service Z”).

4. **Backend Behavior Implemented**
   - Summary of:
     - New/updated service functions.
     - New/updated endpoints and their semantics.
     - Error handling and logging strategies.

5. **AI / LLM Behavior Implemented** (if applicable)
   - Summary of:
     - Personas, prompts, or flows implemented.
     - AI Chat Builder integration points.
     - Any evaluation or self-check logic used.

6. **Security & Robustness Notes**
   - Brief summary of:
     - Auth, validation, and security checks implemented in this slice.
     - Known gaps marked for later (with tags).

7. **Tests & Validation**
   - What tests were added/updated (if any).
   - Any sanity checks performed (imports, manual runs, limited tests).

8. **Hook Interaction Notes**
   - How this slice:
     - Relies on or supports project hooks.
     - Might be evaluated by multi-agent or prompt-ops hooks.

9. **TODOs & Next Steps**
   - TODOs for:
     - 05 (if UI is impacted by these changes).
     - 06 (testing-heavy follow-ups).
     - 07 (security audits).
     - 08 (observability integration).
     - 09 (docs updates).
   - Suggestions for the **next 04 session** if the feature is not fully implemented yet.

---

## Evaluation Criteria

This backend & AI implementation session is successful when:

1. A coherent, well-defined **implementation slice** has been completed.
2. The implemented code:
   - Matches the design from 02 and structure from 03.
   - Is readable, maintainable, and adheres to Python and project conventions.
3. AI-related behavior (if any):
   - Uses thoughtful prompt design.
   - Integrates correctly with AI Chat Builder and hooks.
4. Security and robustness considerations are:
   - At least minimally addressed (auth, validation, logging).
   - Not left entirely for later.
5. The output clearly states:
   - What was implemented.
   - How it aligns with acceptance criteria.
   - What remains for later prompts or sessions.

---

## Reasoning Checklist (For Claude to Self-Verify)

Before finishing, Claude should verify:

- [ ] Did I choose a clearly-defined implementation slice that maps back to the scope and design?  
- [ ] Did I locate and work only in the relevant modules and files?  
- [ ] Did I implement backend logic in a way that is consistent with the architecture and registry patterns?  
- [ ] If AI behavior was in scope, did I design and implement prompts/flows that respect AI Chat Builder and hooks?  
- [ ] Did I incorporate basic security, validation, and error handling for this slice?  
- [ ] Did I add or update at least minimal tests or test scaffolding where appropriate?  
- [ ] Did I use hooks (prompt-ops, multi-agent quality) as feedback signals, not ignore them?  
- [ ] Is my summary clear, concise, and directly usable by future sessions (05–09, ST-*), and by humans reading the history?  

If any item is not satisfied, refine the implementation **within this session** before moving on to frontend implementation (05) or heavy testing (06).

---
