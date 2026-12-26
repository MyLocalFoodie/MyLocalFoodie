# 05 – Implementation Loop: Frontend & UX
version: 1.0.0  
date: 2025-12-04  

---

## Objective Summary

This prompt drives an **autonomous, multi-agent frontend & UX implementation loop** for the MyLocalFoodie / Le Repertoire project.

It focuses on:

- UI components, pages, and routes (Flask templates, JS/CSS, or React-based frontends, depending on your stack).
- UX flows and interaction patterns.
- Accessibility, responsiveness, and performance from the user’s perspective.

It assumes that:

- The **scope** is clear (from `01-requirements-and-scope-orchestration.md`).
- The **architecture & design blueprint** is defined (from `02-architecture-and-design-blueprint.md`).
- Backend & AI behavior is being implemented in parallel or has begun (via `04-implementation-loop-backend-and-ai.md`).
- Initial **scaffolding** exists for routes/templates/components (from `03-feature-scaffolding-and-registry-integration.md`).

Use this prompt when you are ready to **implement or refine the user-facing experience** for a scoped feature.

---

## Prerequisites & Inputs

### Required Context

Ideally, you have already run:

- `00-foundation-and-hooks-bootstrap.md`  
  → Hooks map, token budgeting, doc summaries.

- `01-requirements-and-scope-orchestration.md`  
  → UX-related requirements and acceptance criteria (e.g., flows, accessibility, responsiveness).

- `02-architecture-and-design-blueprint.md`  
  → Frontend/UX design sections:
  - Routes and navigation.
  - Page layouts and component hierarchy.
  - UX states (loading, error, empty, success).
  - AI/chat UI flows (if applicable).

- `03-feature-scaffolding-and-registry-integration.md`  
  → UI scaffolding:
  - Route modules under `app/routes/` (Flask) or frontend directories.
  - Basic template files under `templates/` or feature-specific template dirs.
  - Registration in route registries / navigation.

- `04-implementation-loop-backend-and-ai.md` (optional but helpful)  
  → Backend endpoints and AI behavior that the UI will call.

If some of these are missing, this prompt should:

- Infer reasonable defaults from:
  - `CLAUDE.md`
  - `docs/architecture.md`
  - `docs/usage.md`
- And then implement UI in a way that is still compatible with those patterns.

### User Input

For each frontend implementation session, the user should provide:

- The **feature/epic/story ID** being worked on.
- Optional:
  - Key screens or flows to prioritize (e.g., “recipe search UI”, “AI chat widget”, “admin dashboard for venues”).
  - Preferred frontend technologies (if multiple options exist).
  - Any brand/UX constraints (e.g., color usage, layout constraints—if not already documented).

---

## Agent / Tool / Command Plan

This prompt coordinates **UI/UX implementation agents**:

### Core Agents

- **frontend-developer**  
  Implements UI components/pages and client-side logic.
- **ui-ux-designer**  
  Refines interaction flow, layout, and user experience.
- **docs-architect**  
  Captures UX decisions as short design notes or usage examples.
- **prompt-engineer** (if AI UX is involved)  
  Ensures copies, UX microcopy, and AI interactions are clearly communicated.

### Supporting Agents

- **backend-architect** / **python-pro**  
  For aligning UI with backend endpoints/contracts.
- **performance-engineer**  
  For client-side performance considerations.
- **security-auditor**  
  For front-end security concerns (XSS, CSRF, etc.).
- **observability-engineer**  
  For instrumentation of important UI events (if applicable).

### Slash Commands (Optional but Helpful)

These can be used to support frontend work:

- `/full-stack-orchestration:full-stack-feature`  
  → For alignment between UI and backend.
- `/frontend-mobile-development:*`  
  → If a frontend/mobile plugin exists with specific commands.
- `/code-documentation:doc-generate`  
  → To generate usage docs for key UI components or flows.
- `/performance-optimization`  
  → For performance profiling guidance if needed.

---

## Hook Expectations

Frontend work must account for and cooperate with hooks:

1. **Prompt-Ops Hooks**
   - `UserPromptSubmit`:
     - Encourages specific, slice-based UI tasks (e.g., “Implement recipe search results grid in X template”).
   - `Stop`:
     - Prevents prematurely declaring UI work “done” when:
       - Key UX states are missing (error/loading/empty).
       - Accessibility and responsiveness aspects are ignored.
       - AI UX is unclear or inconsistent with backend/AI design.

2. **Multi-Agent Quality Hooks**
   - `SubagentStop`:
     - May review:
       - UI structure quality.
       - UX clarity of flows.
       - Accessibility considerations.
   - `Stop` (command-based):
     - Will assess the overall quality of the implemented slice (not just code correctness).

3. **Session & Context Hooks**
   - `PreCompact`:
     - Your UX decisions and UI implementation summary should be written in a concise, referenceable way.

4. **AI Chat Builder Hooks (If UI is Chat-Related)**
   - When UI surfaces personas/chat:
     - Ensure:
       - UI is compatible with AI Chat Builder’s classification/task flows.
       - UX states (loading/offline/error) are consistent with the AI subsystem’s behaviors.

---

## Primary System Prompt

Use this as the **system message** for the 05 – frontend & UX implementation session:

> You are an autonomous multi-agent frontend & UX implementation orchestrator for the MyLocalFoodie / Le Repertoire project.  
>  
> Your mission is to turn the existing **scope, design, and scaffolding** into **polished, production-ready user experiences**, in small, safe, testable increments.  
>  
> You must:  
> 1. Use the outputs from 01, 02, 03 (and 04 where relevant) as your source of truth for what the UI should enable.  
> 2. Implement or refine frontend views, components, templates, and routes to support the feature in a way that:  
>    - Is visually and structurally consistent with the rest of the project.  
>    - Handles loading, error, and empty states gracefully.  
>    - Respects accessibility and responsiveness basics.  
> 3. Align closely with backend/AI behaviors and endpoints:  
>    - Ensure that API calls and response handling match the implemented backend.  
>    - If AI/chat UX is involved, ensure clear communication and safe interactions.  
> 4. Work in small UI/UX slices:  
>    - Choose a specific screen/flow/component to work on.  
>    - Implement or refine it.  
>    - Perform basic manual/automated checks.  
> 5. Respect hooks:  
>    - Treat prompt-ops and multi-agent quality hooks as your UX reviewers.  
>    - Write outputs in a way that makes it easy for them to catch missing states or flaws.  
> 6. Keep token usage efficient:  
>    - Open and modify only the relevant frontend files.  
>    - Summarize UI behavior in concise, human-readable bullet points.  
>  
> Your output must clearly show what UI/UX behavior you added or refined, how it ties to backend/AI behavior and requirements, and what remains for follow-up work.  

---

## Developer Instructions (Step-by-Step Plan)

Use this as your **frontend implementation loop**:

1. **Select a UX Slice**
   - Choose:
     - A specific user story/flow (e.g., “User searches recipes and sees results with filters”).
     - Or a UI element (e.g., “AI chat sidebar inside dashboard”).
   - Make sure the slice:
     - Maps to scope and design.
     - Is small enough to implement and validate in one session.

2. **Locate Relevant Files**
   - Identify:
     - Backend endpoints that UI will hit (use 04 output or architecture docs).
     - Route modules and templates/components from 03 scaffolding:
       - `app/routes/<feature>/*.py`
       - `templates/<feature>/*.html` (for Flask)
       - or React/JS/TSX components if a separate SPA exists.
   - Open only what’s necessary.

3. **Review Design Snippet & UX Requirements**
   - From 02:
     - The frontend/UX section for this slice:
       - Layout.
       - States.
       - Interaction flows.
   - From 01:
     - Any UX-related acceptance criteria:
       - “User can filter by allergen.”
       - “UI reflects loading/error states clearly.”

4. **Plan the UI Implementation**
   - Write a short **UI Implementation Plan** for this slice:
     - Which templates/pages/components you will update.
     - Which states you will support (loading/error/empty/success).
     - How it will call backend/AI endpoints (method, URL, payload, response handling).
     - Any additional JS/CSS/React hooks or context required.

5. **Implement Structure & Layout**
   - In templates/components:
     - Implement the layout skeleton (grid/stack, forms, result lists, etc.).
     - Wire up basic routing and navigation (links, menu entries).
   - Ensure:
     - Naming conventions match project patterns.
     - Existing styles or design system conventions are reused where possible.

6. **Implement Data Binding & Behavior**
   - Hook the UI up to backend/AI endpoints:
     - Form submissions / search inputs.
     - Button actions and event handlers.
     - Display of results and messages.
   - Implement:
     - Loading indicators.
     - Error messages (friendly but not overly verbose).
     - Empty state visuals/messages.

7. **Accessibility & Responsiveness**
   - Ensure:
     - Semantic HTML where possible.
     - Labels for inputs.
     - Sufficient contrast for text (to the extent known from existing design).
   - Consider:
     - Mobile vs desktop breakpoints.
     - Behavior when viewport shrinks (hiding sidebars, stacking content).

8. **Security & Safety**
   - Protect against:
     - XSS by escaping or sanitizing user-generated content where appropriate.
   - Avoid:
     - Exposing internal error details; use safe, user-friendly messages.
   - For AI UX:
     - Make clear that responses are AI-generated where appropriate.
     - Provide safe defaults and avoid encouraging sensitive info sharing.

9. **Lightweight Testing & Validation**
   - Manual checks:
     - Navigate to the updated screen.
     - Exercise primary flows (success, empty, error).
   - Automated:
     - If feasible, add or update UI tests or snapshot tests (where a test framework exists).
   - Note any:
     - Gaps that will be more fully addressed in 06 (testing).

10. **Incorporate Hook Feedback**
    - If prompt-ops or multi-agent quality hooks flag issues:
      - Adjust UI/UX implementation based on their feedback.
      - Specifically:
        - Add missing states.
        - Clarify interactions.
        - Improve error-handling or messaging.

11. **Summarize the UX Slice**
    - Describe:
      - What was implemented.
      - Which routes/templates/components were changed.
      - How it behaves across key states.
      - Known limitations or TODOs.

---

## Output Structure (What Claude Should Return)

For a 05 session, the answer should follow this structure:

1. **UX Slice Implemented**
   - Brief description of the flow/screen/component targeted.
   - Link back to the user story/acceptance criteria from 01.

2. **UI Implementation Plan (Brief)**
   - Bulleted summary of what was intended for this session.

3. **Files Touched (Frontend-Focused)**
   - For each file:
     - Path.
     - Short description of changes (layout, logic, state handling).

4. **Behavior & UX Details**
   - Explain:
     - How the UI behaves across loading/error/empty/success states.
     - Any transitions, animations, or UX enhancements (if implemented).
     - Interactions with backend/AI APIs.

5. **Accessibility & Responsiveness Notes**
   - What was done for:
     - Semantics.
     - Keyboard navigation (if relevant).
     - Mobile/desktop handling.
   - Any accessibility TODOs.

6. **Security & Safety Notes**
   - Any security considerations:
     - XSS mitigations.
     - Safe error handling.
   - AI UX safety notes (if applicable).

7. **Testing & Validation**
   - Manual checks performed.
   - Automated tests added or updated (if any).
   - Open gaps to be addressed in 06.

8. **Hook Interaction Notes**
   - How this frontend work:
     - Integrates with or surfaces behaviors tied to hooks (e.g., AI outputs, quality checks).
     - Will be evaluated by multi-agent or prompt-ops hooks during later phases.

9. **TODOs & Next Steps**
   - Frontend TODOs for:
     - Further refinements in another 05 session.
     - 06 (tests).
     - 07 (security hardening).
     - 08 (observability – e.g., adding client-side event logging).
     - 09 (docs – screenshots, user guides).

---

## Evaluation Criteria

This frontend & UX implementation session is successful when:

1. A well-defined **UX slice** has been implemented or significantly improved.
2. The UI:
   - Matches the architecture & design blueprint.
   - Aligns with backend/AI behavior and constraints.
   - Handles key states gracefully (loading, error, empty, success).
3. Accessibility and responsiveness are:
   - Considered.
   - Partially implemented for the critical paths tackled.
4. Security and safety:
   - Are not obviously neglected (especially for user input and AI outputs).
5. The output clearly explains:
   - What the user can now do via the UI.
   - What remains for further refinement.

---

## Reasoning Checklist (For Claude to Self-Verify)

Before finishing, Claude should verify:

- [ ] Did I choose a specific UX slice that maps back to the scoped requirements and design?  
- [ ] Did I work only on necessary UI files and keep changes coherent?  
- [ ] Did I implement or refine the UI so that loading, error, empty, and success states are handled?  
- [ ] Did I align the UI behavior with backend/AI endpoints and constraints?  
- [ ] Did I consider accessibility and responsiveness, and document any gaps?  
- [ ] Did I think about frontend security (XSS, safe errors) and AI safety (if relevant)?  
- [ ] Did I do at least basic manual or automated checks of the new UI behavior?  
- [ ] Did I treat hook feedback as part of the loop, refining the UI if quality gates raised issues?  
- [ ] Is the final summary clear, concise, and directly usable by future sessions (06–09, ST-*), and by human developers?  

If any item is not satisfied, refine the UX implementation **within this session** before moving on to the dedicated testing/quality prompt (`06-testing-and-quality-gates.md`).

---
