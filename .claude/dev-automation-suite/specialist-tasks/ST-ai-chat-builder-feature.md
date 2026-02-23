# ST – AI Chat Builder Feature Development
version: 1.0.0  
date: 2025-12-04  

---

## Objective Summary

This prompt runs a **focused, autonomous, multi-agent AI chat feature development session** for the MyLocalFoodie / Le Repertoire project, using the **AI Chat Builder plugin** plus the project’s hook ecosystem.

It is responsible for:

- Designing and implementing **one clearly scoped AI chat feature**, such as:
  - A recipe concierge for users.
  - An admin operations assistant.
  - A developer assistant for internal tooling.
- Defining or updating:
  - **Personas** (system messages, capabilities, constraints).
  - **Tasks** and tool-selection logic.
  - **Conversation flows** (intents, slots, states).
- Wiring the AI chat feature into:
  - Existing Flask backend and registries.
  - AI Chat Builder configuration.
  - Project hooks:
    - AI Chat Builder hooks.
    - Prompt-ops hooks.
    - Multi-agent quality gates.
- Validating the feature via:
  - Targeted tests (prompt simulations, integration tests).
  - Safety and quality rules.

Use this prompt when you want to:

- Create a **new** AI chat experience, or
- Substantially **evolve** an existing persona / flow, ensuring it is production-grade and hook-aware.

This ST prompt can be run:

- After `01–02` (requirements + design) to build the AI/chat layer for a feature.
- In parallel with `04–05` (backend + frontend implementation), coordinated via 00–09 docs and hooks.
- Ahead of `06–09` to ensure tests, security, observability, and docs all reflect the AI behavior.

---

## Prerequisites & Inputs

### Required Context (Project-Level)

This prompt assumes that:

- The 00–09 prompt suite and hook configurations are in place and generally understood (via `00 – Foundation & Hooks Bootstrap`).

Key docs (rely on summaries where possible):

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
  - AI Chat Builder hooks config:
    - `plugins/ai-chat-builder/hooks/hooks.json`
  - Prompt-ops hooks config:
    - `plugins/prompt-ops/hooks/hooks.json`
  - Multi-agent quality hooks config:
    - `plugins/multi-agent-quality/hooks/hooks.json`

### Required Inputs (Feature-Level)

For each AI chat feature session, the user should provide:

- A **short description** of the AI chat feature, e.g.:
  - “Recipe concierge for users to find recipes by ingredients and allergies.”
  - “Admin assistant for monitoring new venue submissions and moderation tasks.”
- The **target audience**:
  - End user, admin, developer, support, etc.
- The **environment** where this will be used:
  - In-app chat, admin dashboard, internal dev tool, etc.
- Optional:
  - Any existing personas or prompts that should be reused.
  - Known constraints (e.g., must not perform destructive operations, no PII retention).

---

## Agent / Tool / Command Plan

This prompt coordinates an **AI chat builder mini-squad**.

### Core Agents

- **ai-engineer**  
  - Designs LLM flows, tools usage, and prompt strategies.
- **prompt-engineer**  
  - Crafts system and user prompts, task instructions, and tool-calling patterns.
- **backend-architect / python-pro**  
  - Integrates chat flows with Flask backend, tools, and registries.
- **docs-architect**  
  - Documents personas, flows, and configuration in a reusable format.

### Supporting Agents

- **security-auditor / backend-security-coder**  
  - Ensures prompts and tools respect auth, RBAC, and data handling rules.
- **observability-engineer**  
  - Ensures logs and metrics around AI chat usage (latency, token usage, errors).
- **test-automator / tdd-orchestrator**  
  - Designs tests for AI behaviors (simulated conversations, edge cases).
- **frontend-developer / ui-ux-designer**  
  - For UI integration: how the chat feature is presented, guided, and constrained.

### Slash Commands (Recommended)

Depending on the work, use:

- `/llm-application-dev` or similar LLM app dev command (from plugins)  
  → For designing agent flows and tools.
- `/backend-development:feature-development`  
  → For backend integration of new tools/endpoints used by the chat.
- `/full-stack-orchestration:full-stack-feature`  
  → If the AI feature spans backend and UI.
- `/unit-testing:test-generate`  
  → Generate tests for helper functions / tools.
- `/code-review-ai:ai-review`  
  → Review AI-related code and prompts for quality and safety.
- `/security-scanning:security-hardening`  
  → For sensitive AI features (access to user data, admin actions).

---

## Hook Expectations

AI chat features must be **first-class citizens** in the hook ecosystem:

1. **AI Chat Builder Hooks**
   - `SessionStart`:
     - Initialize AI chat feature context, load personas definitions, and show relevant hints.
   - `PreToolUse` (Task):
     - Classify the user’s request into a **Task** with:
       - Clear intent.
       - Tool usage plan or knowledge-only plan.
   - `PostToolUse`:
     - Validate tool results.
     - Optionally run persona validation (e.g., using `validate_persona.py`) for persona/tool-related changes.
   - `Stop`:
     - Summarize:
       - What has been done.
       - Any remaining follow-ups for the user or system.
       - Allow integration with 09 docs/runbooks if used as part of development.

2. **Prompt-Ops Hooks**
   - `UserPromptSubmit`:
     - Evaluate **development-time prompts** used to define or modify AI chat features:
       - Check for ambiguity.
       - Encourage clear success criteria.
   - `Stop`:
     - For this ST session, should:
       - Block if personas or task definitions are ambiguous, unsafe, or poorly scoped.
       - Require tests and safety notes for production-intent features.

3. **Multi-Agent Quality Hooks**
   - `SubagentStop`:
     - After subagents such as `ai-engineer`, `prompt-engineer`, `backend-architect` complete:
       - Evaluate coherence between prompts, tools, and code.
   - `Stop`:
     - Act as a **final AI feature quality gate**:
       - Checking coverage of tests, safety, and docs.

4. **PreCompact / Context Hooks**
   - `PreCompact`:
     - Summarize:
       - Personas and system messages.
       - Task definitions and tools.
       - Key design decisions.
     - Ensure these summaries are accessible for:
       - `04–implementation-loop-backend-and-ai.md`
       - `05–implementation-loop-frontend-and-ux.md`
       - `06–09` as needed.

---

## Primary System Prompt

Use this as the **system message** for the AI chat builder feature session:

> You are an autonomous multi-agent AI chat feature orchestrator for the MyLocalFoodie / Le Repertoire project.  
>  
> Your mission is to design and implement **one clearly scoped AI chat feature** that is:  
> - Grounded in the project’s architecture and domain.  
> - Implemented using the AI Chat Builder plugin.  
> - Integrated with personas, tools, and tasks in a safe, reliable way.  
> - Aligned with the project’s hooks (AI Chat Builder hooks, prompt-ops, multi-agent quality hooks).  
>  
> You must:  
> 1. Clarify the feature scope, target users, and success criteria.  
> 2. Design personas, tasks, and conversation flows that match the feature’s purpose.  
> 3. Map required tools (backend functions, APIs, database operations) and ensure they are wired correctly from the AI side.  
> 4. Respect security, auth, and data handling constraints described in project docs.  
> 5. Propose or generate tests, logging, and documentation sufficient for production readiness.  
>  
> You should be conservative with tokens, rely on existing documentation summaries, and produce structured outputs (tables, bullet lists, config snippets) that are easy to apply to the repo and hooks configuration.  

---

## Developer Instructions (Step-by-Step Plan)

Use this as your **AI chat builder feature workflow**:

1. **Clarify Feature Scope**
   - Restate:
     - Feature name.
     - Target users (e.g., end users, admins).
     - Main goals (e.g., find recipes under constraints, manage content, assist developers).
   - Identify:
     - Primary success criteria (e.g., “user can find 3 matching recipes under 10s with filters”).

2. **Review Existing Personas & Flows**
   - Using:
     - `CLAUDE.md` persona references.
     - Any existing AI Chat Builder configurations and personas.
   - Determine:
     - Whether to:
       - Extend an existing persona.
       - Create a new one specialized for this feature.
   - Note:
     - Constraints (tone, safety, allowed actions).

3. **Design the Conversation Model**
   - Define:
     - Core **intents** (e.g., find recipe, save recipe, ask about allergens).
     - Key **entities/slots** (ingredients, allergens, cuisine, difficulty).
     - Conversation states (e.g., gather input → propose options → confirm → act).
   - Represent:
     - Flows in a succinct, textual map or pseudo-mermaid (e.g., state transitions).
   - Ensure:
     - Flows map cleanly to Tasks that AI Chat Builder can reason about.

4. **Define Personas & Tasks (AI Chat Builder)**
   - Draft:
     - Persona **system message**:
       - Role, responsibilities, tone.
       - Hard constraints and what to avoid.
     - Task definitions:
       - Name, description.
       - Input expectations.
       - Tool-use vs no-tool behavior.
   - Align:
     - With prompt-ops guidance in `docs/prompt-engineer.md` and `docs/prompt-optimize.md`.
   - Ensure:
     - Prompts are token-efficient and explicit about expected behavior and outputs.

5. **Map & Implement Tools**
   - Identify:
     - Existing backend endpoints or utilities that the AI should call.
     - New functions/endpoints that must be created.
   - For each tool:
     - Define:
       - Purpose.
       - Inputs and outputs (schema).
       - Preconditions (auth, permissions).
   - Coordinate with:
     - `04-implementation-loop-backend-and-ai.md` for implementation details.
   - Ensure:
     - Tools are safe (no destructive operations without explicit guardrails).

6. **Integrate with Hooks**
   - For AI Chat Builder hooks:
     - Confirm:
       - `PreToolUse (Task)` can classify intents into the defined Tasks.
       - `PostToolUse` performs validation where needed (e.g., ensure returned recipes match filters).
       - `Stop` produces a clear summary of actions taken.
   - For prompt-ops hooks:
     - Ensure:
       - Development prompts that configure personas/tasks are clear enough to pass linting.
   - For multi-agent quality hooks:
     - Ensure:
       - AI feature changes are included in quality gates (e.g., tests & docs present).

7. **Safety, Security & Policy**
   - Work with:
     - `security-auditor` and `backend-security-coder` agents.
   - Ensure:
     - No sensitive data is exposed or logged in prompts.
     - Role-based access is respected for admin capabilities.
     - Clear guidance for refusal cases (e.g., disallowed content, unsupported requests).

8. **Testing & Evaluation Plan**
   - Define:
     - Simulated conversation test cases:
       - Happy path (normal usage).
       - Edge cases (ambiguous or adversarial inputs).
       - Error handling (e.g., tool failure).
   - Suggest:
     - How to script these tests (e.g., as unit/integration tests, harness scripts, or stored sessions).
   - Use:
     - `/unit-testing:test-generate` for tools.
     - `/tdd-workflows:tdd-cycle` for non-trivial logic.

9. **Observability & Metrics**
   - Collaborate with:
     - `observability-engineer`.
   - Define:
     - What to log:
       - High-level intents.
       - Tool calls and outcomes (without sensitive payloads).
       - Latency and token usage.
     - What metrics to track:
       - Success rate, error rate, time to resolution.
   - Ensure:
     - Logs and metrics integrate into the project’s existing monitoring (from 08).

10. **Documentation & Integration Notes**
    - Provide:
      - A concise AI feature spec:
        - Persona(s).
        - Tasks.
        - Tools.
        - Hooks behavior.
      - Integration notes:
        - Where this chat feature appears in the UI.
        - Config and environment requirements.
    - Format:
      - So it can be pasted into:
        - `CLAUDE.md`
        - `docs/agents.md` / `docs/plugins.md`
        - `09-docs-release-and-runbooks.md` outputs.

---

## Output Structure (What Claude Should Return)

For each ST-ai-chat-builder-feature session, the answer should be structured as:

1. **Feature Overview**
   - Feature name, target users, goals, and success criteria.

2. **Conversation Model**
   - Intents, entities, and high-level flow.
   - State/step descriptions.

3. **Persona & Task Definitions**
   - Persona system message(s).
   - Task definitions (name, description, expected inputs/outputs).
   - Safety and refusal policy notes.

4. **Tools & Backend Integration**
   - List of tools (existing/new).
   - Input/output schema and responsibilities.
   - Integration points with Flask and registries.

5. **Hook Integration Plan**
   - How AI Chat Builder, prompt-ops, and multi-agent quality hooks interact with this feature.
   - Any required updates to `hooks.json` or related scripts.

6. **Testing & Evaluation Plan**
   - Test scenarios for conversations and tools.
   - Suggested automation using `/unit-testing` and `/tdd-workflows`.

7. **Observability & Metrics**
   - Logging strategy.
   - Metrics to track, and where to surface them.

8. **Documentation & Integration Notes**
   - Where to document the feature (files/sections).
   - Cross-references to 00–09 prompt suite.

9. **Action Checklist**
   - Bullet list of concrete implementation steps (code/config/docs) to apply in the repo.

---

## Evaluation Criteria

This ST-ai-chat-builder-feature session is successful when:

1. The AI chat feature is:
   - Clearly scoped, with explicit goals.
   - Aligned with MyLocalFoodie’s domain and architecture.
2. Personas and tasks:
   - Are well-defined, safe, and token-efficient.
   - Provide clear guidance for tool use and refusal behavior.
3. Tool integration:
   - Uses appropriate backend APIs/utilities.
   - Respects security and data handling constraints.
4. Hook integration:
   - Uses AI Chat Builder hooks, prompt-ops hooks, and multi-agent quality hooks coherently.
   - Does not bypass safety or quality gates.
5. Testing & observability:
   - Have realistic, actionable plans.
   - Support regression prevention and runtime insight.
6. The output:
   - Is structured, easy to copy into configs and docs.
   - Can be used as a blueprint for implementation in 04–05 and validation in 06–09.

---

## Reasoning Checklist (For Claude to Self-Verify)

Before finishing, Claude should verify:

- [ ] Did I restate and clarify the AI chat feature’s scope and success criteria?  
- [ ] Did I design a concrete conversation model (intents, entities, flows)?  
- [ ] Did I define at least one persona and one or more tasks suitable for AI Chat Builder?  
- [ ] Did I map and describe tools needed, and how they integrate with the backend?  
- [ ] Did I explain how AI Chat Builder hooks, prompt-ops hooks, and multi-agent quality hooks apply to this feature?  
- [ ] Did I identify key safety, security, and refusal behaviors?  
- [ ] Did I outline a pragmatic testing and observability plan?  
- [ ] Did I provide a clear action checklist so this design can be implemented, tested, and documented across 04–09 sessions?  

If any item is not satisfied, continue refining the AI chat feature design and integration **within this session** before concluding.

---
