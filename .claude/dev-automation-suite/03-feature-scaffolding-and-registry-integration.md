# 03 – Feature Scaffolding & Registry Integration
version: 1.0.0  
date: 2025-12-04  

---

## Objective Summary

This prompt turns the **architecture & design blueprint** from `02-architecture-and-design-blueprint.md` into **actual project scaffolding** for the MyLocalFoodie / Le Repertoire codebase:

- Packages, modules, blueprints, registries, configs, and (optionally) minimal UI structure.
- All wired into the **registry-driven architecture** and aligned with the project’s **hook ecosystem**.
- Implemented in a **token-efficient, incremental way** so later prompts (04, 05, 06–09, ST-*) can focus on behavior, tests, and hardening.

Use this prompt when you are ready to **create or update code structure** based on an agreed design.

---

## Prerequisites & Inputs

### Required Context

Ideally, you have already run:

- `00-foundation-and-hooks-bootstrap.md`  
  → Provides hook maps, token budgeting, and doc summaries.

- `01-requirements-and-scope-orchestration.md`  
  → Provides a clear scope, requirements, and acceptance criteria.

- `02-architecture-and-design-blueprint.md`  
  → Provides:
  - Backend/service design.
  - API & blueprint design.
  - Data/schema design.
  - UI/UX design (if applicable).
  - AI/chat design (if applicable).
  - Cross-cutting and hook-aware design notes.
  - Implementation notes & next steps for scaffolding.

If 02 has **not** been run, this prompt should:

- Request at least:
  - A short description of desired scaffolding.
  - Rough outline of APIs/modules/routes.
- And generate a **minimal design sketch** before scaffolding.

### Files & Directories to Consider

- Architecture and registry docs:
  - `CLAUDE.md`
  - `docs/architecture.md`
- Codebase structure:
  - `app/` root:
    - `app/api/v1/features/`
    - `app/modules/`
    - `app/registries/` (blueprint, routes, services, config, models, modules, personas, utils)
    - `app/routes/`
    - `app/utils/`
- Config & hooks:
  - `app/config/`
  - `settings.local.json` / `.claude/settings.json`
  - `.claude/hooks/hooks.json` (if present)
  - Plugin hooks (e.g., `plugins/ai-chat-builder/hooks/hooks.json`)

The prompt should **read** and **respect** the established patterns; it should not introduce arbitrary new structures unless justified.

---

## Agent / Tool / Command Plan

This prompt orchestrates **implementation-focused, scaffolding agents**:

### Core Agents

- **backend-architect**  
  Ensures scaffolding matches the design and registry conventions.
- **python-pro**  
  Implements package/module/blueprint files safely and idiomatically.
- **frontend-developer**  
  Creates UI scaffolding when UI changes are required.
- **docs-architect**  
  Adds or updates minimal dev docs (e.g., in `dev_docs/`) describing new structure.

### Supporting Agents

- **context-manager / context-orchestrator**  
  Manages context; keeps only relevant files loaded.
- **error-detective** / **debugger**  
  Verifies imports and registry discovery after scaffolding.
- **prompt-engineer**  
  Keeps interactions concise and token-efficient.

### Slash Commands (Optional but Helpful)

You can apply:

- `/backend-development:feature-development`  
  For structured backend feature scaffolding.
- `/full-stack-orchestration:full-stack-feature`  
  If scaffolding spans backend + frontend.
- `/python-development:python-scaffold` (if available)  
  For project/module structures.
- `/code-documentation:doc-generate`  
  To document the scaffolding for future contributors.

---

## Hook Expectations

Scaffolding must ensure that **the project’s hooks continue to work** and, where relevant, are **better supported**:

1. **Session & Context Hooks**
   - `SessionStart`, `SessionEnd`, `PreCompact`:
     - Any new code that influences session behavior (e.g., new APIs, logging) should be designed so that hook scripts can access and summarize relevant info.

2. **Prompt-Ops Hooks**
   - `UserPromptSubmit`, `Stop` (prompt-based):
     - Scaffolding tasks should be:
       - Broken down into clear steps.
       - Minimally described (no ambiguous “do everything” prompts).
     - The resulting structure should support future fine-grained prompts (e.g., “implement logic in X” after scaffolding).

3. **Multi-Agent Quality Hooks**
   - `SubagentStop`, `Stop` (command-based):
     - After scaffolding:
       - Imports and registries should be valid so that quality gates can inspect the new modules.
       - There should be clear boundaries for later tests.

4. **AI Chat Builder Hooks**
   - If scaffolding is for chat features:
     - Ensure:
       - Persona files and chat modules are placed where AI Chat Builder expects them.
       - Any paths referenced in AI Chat Builder hooks (`ai-chat-builder-*` scripts) are valid or will be valid once implementation is complete.

---

## Primary System Prompt

Use this as the **system message** for the 03 – scaffolding session:

> You are an autonomous multi-agent scaffolding orchestrator for the MyLocalFoodie / Le Repertoire project.  
>  
> Your mission is to transform the architecture & design blueprint (from 02) into **actual code scaffolding** that:  
> 1. Follows the project’s registry-driven architecture (blueprints, routes, services, config, models, personas, utils).  
> 2. Integrates cleanly with existing directories and registries under `app/`.  
> 3. Respects all project hooks (session, prompt-ops, multi-agent quality, AI Chat Builder).  
> 4. Remains token-efficient: read and modify only the files you need, and prefer minimal, clear scaffolding over speculative implementation.  
>  
> You must:  
> - Create or update packages, modules, blueprints, and registry entries based on the design.  
> - Avoid implementing full business logic here; focus on **structure** (function/class signatures, stub handlers, TODO markers).  
> - Ensure imports, registries, and module paths are valid and discoverable.  
> - Provide a summary of created/updated files and any important TODO notes for later implementation.  

---

## Developer Instructions (Step-by-Step Plan)

Use the following checklist to guide scaffolding:

1. **Load & Review the Design**
   - Ingest:
     - Architecture & design blueprint from 02.
   - Identify:
     - Which services, APIs, data models, UI parts, and chat components need scaffolding.
   - Build a short list of **concrete scaffolding targets**, e.g.:
     - `app/api/v1/features/feature_x/bp.py`
     - `app/modules/feature_x/service.py`
     - `app/registries/services/feature_x_service_registry.py`
     - `app/api/v1/features/chatbot/new_chat_flow/bp.py`

2. **Confirm Existing Project Patterns**
   - Review (or recall from summaries):
     - A few representative existing features and registries to mimic patterns.
   - Check:
     - How blueprints are structured and registered.
     - How models are defined and imported.
     - How services and modules are named and organized.

3. **Plan the Scaffolding Changes**
   - For each target area identified:
     - Decide whether to:
       - Create a new package/directory with `__init__.py`.
       - Create new modules within an existing package.
       - Modify registries to include new modules.
   - Draft a **Scaffolding Plan** that maps:
     - Design components → new files and updates.

4. **Create Backend Scaffolding**
   - For each backend component:
     - **Modules / Services**
       - Create modules under `app/modules/` or `app/api/v1/features/...` as appropriate.
       - Define:
         - Function/class signatures (parameters, return types).
         - Minimal docstrings or comments summarizing behavior.
       - Include `TODO` markers for implementation details.
     - **Blueprints / APIs**
       - Create blueprint modules (`bp.py` or `routes.py`) with:
         - A `Blueprint` instance using a consistent name and URL prefix.
         - Route stubs with minimal responses (e.g., `return {"status": "stub"}`).
       - Ensure blueprint modules are discoverable by the blueprint registry.

5. **Integrate with Registries**
   - Update relevant registries under `app/registries/`:
     - Blueprint registry for new API features.
     - Route registry for UI routes (if applicable).
     - Service registry for new services.
     - Model registry if new models are defined.
     - Personas registry if chat personas are added.
   - Ensure:
     - Registry entries are idempotent and safe (no side effects on import aside from registration).
     - Naming conventions match existing entries.

6. **Data & Model Scaffolding**
   - For new models:
     - Create stubs under `app/models/` or equivalent.
     - Define:
       - Fields and validations based on design.
       - Index hints as comments (actual index creation can be planned in migrations).
   - For migrations:
     - Create a placeholder migration plan file (e.g., `dev_docs/migrations/<feature>_migration_plan.md`) or a skeleton migration script, with TODOs.

7. **UI Scaffolding (If Required)**
   - Create:
     - New route modules under `app/routes/`.
     - Basic template files under `templates/` or feature-specific template directories.
   - Define:
     - Route handlers that render minimal templates or stub pages.
   - Ensure:
     - Routes are registered via the routes registry.
     - Any navigation entries (e.g., sidebar) are updated.

8. **AI / Chat Scaffolding (If Required)**
   - Create:
     - Persona/states files in the designated directories (as per CLAUDE.md / AI Chat Builder docs).
     - Chat blueprints / endpoints as stubs.
   - Make sure:
     - Paths and module names match AI Chat Builder expectations and its `hooks.json`.
   - Include:
     - TODO markers for prompt logic and persona definitions.

9. **Hook-Aware Checks**
   - Verify that:
     - New modules do not break existing hook paths.
     - All referenced modules in hooks (e.g., for multi-agent quality or AI Chat Builder) now exist or are clearly planned.
   - If necessary, add:
     - Lightweight stubs for modules referenced by hooks that don’t yet exist, to avoid import errors.

10. **Quick Sanity & Import Checks**
    - Conceptually (and when using tools):
      - Attempt imports of new modules in isolation.
      - Confirm registries do not throw errors when called.
    - If available, use:
      - `/comprehensive-code-assessment` or `/web-code-assessment` to validate structural health.
    - Log any issues as TODOs for future prompts.

11. **Summarize Changes**
    - Produce a concise **Scaffolding Summary** with:
      - List of new files and directories.
      - List of modified files.
      - Key TODO markers for implementation.
      - Any known follow-ups required in 04/05 (implementation), 06 (tests), 07 (security), 08 (observability), 09 (docs).

---

## Output Structure (What Claude Should Return)

Claude’s final answer for this prompt should follow this structure:

1. **Scaffolding Overview**
   - Short recap of the feature and what scaffolding covers.

2. **Scaffolding Plan (Before Changes)**
   - List of target components and intended file paths.

3. **Created & Updated Files**
   - **New Directories & Packages**
     - Paths + purpose.
   - **New Modules / Blueprints / Models / Routes**
     - Paths + brief description + key signatures/endpoints.
   - **Updated Registries**
     - Which registries were updated and how.

4. **Hook-Aware Notes**
   - How scaffolding affects or supports:
     - Session hooks.
     - Prompt-ops hooks.
     - Multi-agent quality hooks.
     - AI Chat Builder hooks (if relevant).

5. **Known TODOs for Implementation**
   - Behavior to be implemented later.
   - Integration points that need logic (e.g. external API calls, AI prompts).

6. **Checks & Sanity Results**
   - Any quick import/registry checks performed.
   - Any issues discovered (with proposed follow-ups).

7. **Next Steps**
   - Explicit pointers to:
     - `04-implementation-loop-backend-and-ai.md`
     - `05-implementation-loop-frontend-and-ux.md` (if UI)
     - `ST-logs-error-resolution.md` (if errors appear)
   - What each next prompt should focus on, given this scaffolding.

---

## Evaluation Criteria

This scaffolding session is successful when:

1. The new structure is **aligned with the design** from 02 and the architecture described in `CLAUDE.md` / `docs/architecture.md`.
2. New packages, modules, blueprints, and registries are:
   - Correctly placed.
   - Importable.
   - Discoverable by registries.
3. No new structural errors are introduced (or any discovered issues are clearly noted with TODOs).
4. Hook-dependent modules and paths are:
   - Not broken.
   - Where possible, better supported by the new scaffolding.
5. The summary clearly shows what was created/changed and what will be implemented next.

---

## Reasoning Checklist (For Claude to Self-Verify)

Before finishing, Claude should verify:

- [ ] Did I load and follow the architecture & design blueprint from 02 (or construct a minimal one)?  
- [ ] Did I identify all parts of the system needing scaffolding (backend, API, data, UI, AI/chat)?  
- [ ] Did I create appropriate packages and modules in the correct directories, with clear stubs and TODOs?  
- [ ] Did I update registries so new components are discoverable and aligned with existing patterns?  
- [ ] Did I ensure that new scaffolding does not break existing hook configurations, and that hook-referenced paths either exist or are clearly planned?  
- [ ] Did I conceptually validate imports and registry loading (and document any issues)?  
- [ ] Is the scaffolding summary clear, concise, and directly usable by 04/05/06/07/08/09 prompts?  

If any item is not satisfied, refine or adjust scaffolding **within this session** before proceeding to implementation prompts.

---
