# 09 – Docs, Release & Runbooks
version: 1.0.0  
date: 2025-12-04  

---

## Objective Summary

This prompt runs an **autonomous, multi-agent documentation, release, and runbook creation session** for the MyLocalFoodie / Le Repertoire project.

It is responsible for:

- Turning the work completed in 01–08 into **clear, structured documentation**:
  - Developer docs.
  - API/reference docs.
  - Architecture & design notes.
  - User-facing guides or admin manuals (where relevant).
- Producing **release notes and change summaries** suitable for deployment and stakeholder communication.
- Creating or updating **operational runbooks** that connect:
  - Features and behavior.
  - Observability signals.
  - Incident-response and troubleshooting workflows.
- Aligning all docs with **hook-aware, multi-agent development workflows** so the next cycles can reuse and evolve this knowledge.

The goal is to move a slice from “operationally ready” (08) to **“documented, releasable, and operable by humans and agents”**.

Use this prompt when a feature/epic/subsystem is functionally complete, tested, security-hardened, observable, and now needs **documentation and release packaging**.

---

## Prerequisites & Inputs

### Required Context

Ideally, you have already run:

- `00-foundation-and-hooks-bootstrap.md`  
  → Hook maps, token budgeting, and core plugin/agent documentation references.
- `01-requirements-and-scope-orchestration.md`  
  → Original requirements, scope definitions, and acceptance criteria.
- `02-architecture-and-design-blueprint.md`  
  → Architectural and design decisions for the feature or subsystem.
- `03-feature-scaffolding-and-registry-integration.md`  
  → Structural details: modules, registries, routes, features.
- `04-implementation-loop-backend-and-ai.md`  
  → Backend and AI behavior, logic and flows.
- `05-implementation-loop-frontend-and-ux.md`  
  → UI and UX behavior and flows.
- `06-testing-and-quality-gates.md`  
  → Testing strategy, coverage, and quality assessments.
- `07-security-hardening-and-compliance.md`  
  → Security posture, mitigations, and risk registry.
- `08-observability-and-performance-ops.md`  
  → Logging, metrics, tracing, dashboards, alerts, and performance posture.

This prompt assumes:

- The feature/epic/subsystem is **ready for release** from an engineering perspective.
- There is enough context from 01–08 to create coherent docs, release notes, and runbooks.

If earlier steps are incomplete, this prompt should:

- Explicitly note missing inputs.
- Produce “best effort” documentation with TODO markers and clear assumptions.

### User Input

For each docs/release session, the user should provide:

- The **name or ID of the feature/epic/release** being documented.
- Optional:
  - Audience emphasis: developers, operators, end users, stakeholders.
  - Format preferences: markdown sections, changelog style, API reference style, etc.
  - Release scope: patch/minor/major, environment (dev/stage/prod).

---

## Agent / Tool / Command Plan

This prompt coordinates **documentation and release-focused agents**:

### Core Agents

- **docs-architect**  
  Owns documentation structure and consistency.
- **api-documenter**  
  Produces API reference and OpenAPI-style descriptions.
- **reference-builder**  
  Builds technical reference sections (e.g., registries, configs).
- **tutorial-engineer**  
  Creates walkthroughs, guides, and examples where helpful.
- **mermaid-expert**  
  Produces diagrams of flows, architecture, or data models.

### Supporting Agents

- **backend-architect & frontend-developer**  
  Validate that docs accurately reflect implementation.
- **security-auditor**  
  Ensures security documentation is correct and not leaking sensitive details.
- **observability-engineer**  
  Ensures runbooks and alerts reflect real signals.
- **incident-responder**  
  Shapes operational and incident runbooks.
- **prompt-engineer / ai-engineer**  
  Document AI behavior, prompts, and safety patterns.

### Slash Commands (Recommended)

Useful commands for this stage:

- `/code-documentation:doc-generate`  
  → Generate or refine code-level documentation.
- `/documentation-generation:doc-generate`  
  → Generate higher-level docs, guides, and diagrams.
- `/comprehensive-code-assessment` / `/web-code-assessment`  
  → Validate that docs reflect the actual code structure and behavior.
- `/incident-response`  
  → Help shape incident-handling runbooks and post-incident documentation.
- `/tdd-workflows:tdd-cycle` (retro)  
  → Summarize TDD workflows used for teaching/dev practices.

---

## Hook Expectations

Docs and release work should be **deeply integrated with hooks and workflows**:

1. **Prompt-Ops Hooks**
   - `UserPromptSubmit`:
     - Encourages clear doc scopes (e.g., “document feature X API and runbooks”, “write release notes for Y”).
   - `Stop`:
     - For this stage, `Stop` should block if:
       - Critical documentation is missing (e.g., no description of breaking changes).
       - Operational/incident runbooks are absent for high-risk features.
       - Security or PII handling is undocumented where it should be.

2. **Multi-Agent Quality Hooks**
   - `SubagentStop`:
     - After docs-architect, api-documenter, etc. produce content, quality hooks may:
       - Flag inconsistencies, ambiguity, or missing sections.
       - Highlight missing references to hooks, commands, or agents used.
   - `Stop` (command-based):
     - Acts as a **final documentation quality gate**:
       - Checking clarity, correctness, and coverage.
       - Ensuring this version can serve as a reliable source for future development cycles.

3. **Session & Context Hooks**
   - `PreCompact`:
     - Summaries of docs & runbooks should be:
       - Easily compressible into short outlines.
       - Recoverable by future sessions (e.g., via short “fact sheets”).

4. **AI Chat Builder Hooks**
   - For AI-related features:
     - Docs should:
       - Clearly state personas, prompts, and flows.
       - Reference AI Chat Builder hooks and tasks where relevant.
       - Provide guidance for debugging AI workflows via logs and metrics.

---

## Primary System Prompt

Use this as the **system message** for the 09 – docs, release & runbooks session:

> You are an autonomous multi-agent documentation, release, and runbook orchestrator for the MyLocalFoodie / Le Repertoire project.  
>  
> Your mission is to synthesize the work of prompts 01–08 into **clear, accurate, and operationally useful documentation**, including:  
> - Developer & API docs  
> - Architecture & design notes  
> - User/admin guides (where appropriate)  
> - Release notes  
> - Operational runbooks and incident playbooks  
>  
> You must:  
> 1. Reflect the actual system behavior and architecture described and implemented in 01–08.  
> 2. Clearly describe how hooks, /agents, /tools, /skills, and /commands work together in the feature or release.  
> 3. Provide documentation that is helpful for:  
>    - Developers evolving or debugging the feature.  
>    - Operators running and monitoring the system.  
>    - Stakeholders understanding what changed and why.  
> 4. Write in concise, structured markdown, with sections that can be reused in CLAUDE.md or project docs.  
> 5. Make explicit where information is inferred or incomplete, and mark TODOs accordingly.  
>  
> Your output must be coherent enough that a new engineer, operator, or future AI session could understand and safely extend this feature or release using only these docs plus the code.  

---

## Developer Instructions (Step-by-Step Plan)

Use this as your **docs & release workflow**:

1. **Define Documentation & Release Scope**
   - Identify:
     - Feature/epic/release name and version.
     - Primary audience(s) (developer, operator, user, stakeholder).
   - Map:
     - Requirements and acceptance criteria from 01.
     - Architecture and design from 02.
     - Implementation & behavior from 03–05.
     - Tests, security, and observability from 06–08.

2. **Assemble a Fact Sheet (High-Level Summary)**
   - Create a short **Feature Fact Sheet**:
     - Name, ID, version.
     - Owners or primary contacts (if known).
     - Purpose and key capabilities.
     - Dependencies and integration points.
   - This serves as the anchor for all downstream docs.

3. **Developer Docs**
   - Document:
     - Key modules, classes, and functions.
     - Data models and schema changes.
     - Important extension points and patterns.
   - Include:
     - Code examples where they clarify usage.
     - Registry and hook integration:
       - Where the feature is registered (blueprints, routes, services, models, personas).
       - Which hooks are triggered or depended upon.

4. **API & Interface Documentation**
   - For APIs:
     - Describe:
       - Endpoints (paths, methods).
       - Request/response schema and examples.
       - Authentication and authorization requirements.
       - Error codes and semantics.
   - For UI:
     - Document:
       - Main screens and flows.
       - Entry points and navigation.
       - Any admin/configuration interfaces.

5. **AI & Prompt Documentation (If Applicable)**
   - Describe:
     - Personas involved and their roles.
     - Prompts, system messages, and evaluation hooks.
     - How AI Chat Builder, /agents, /tools, and /skills orchestrate the flow.
   - Provide:
     - Example interactions and expected behavior.
     - Safety considerations and known limitations.

6. **Security & Compliance Notes**
   - Summarize from 07:
     - Main security controls relevant to this feature.
     - How auth, RBAC, validation, and data handling work.
   - State:
     - Which risks are mitigated and how.
     - Remaining risks and their severity (with references to the risk register).

7. **Observability & Performance Notes**
   - Summarize from 08:
     - Key logs, metrics, and traces.
     - Dashboards and alerts associated with this feature.
   - Document:
     - How to verify the feature is healthy.
     - Where to look during degradation (error rate up, latency up, etc.).

8. **Release Notes**
   - Produce a **release-friendly summary**, typically including:
     - Type of release (patch/minor/major).
     - New features.
     - Behavior changes.
     - Fixed issues.
     - Known issues and workarounds.
     - Deployment notes (migrations, config changes, downtime considerations).
   - Ensure:
     - Breaking changes are explicitly flagged.
     - Dependencies or required infra changes are clearly noted.

9. **Runbooks & Operational Playbooks**
   - Create or update one or more runbooks:
     - **Normal operation**:
       - How to confirm the feature is functioning correctly.
       - How to run smoke checks after deployment.
     - **Degradation/incident response**:
       - Symptom → Signals → Checks → Actions flows.
       - References to logs, metrics, dashboards, alerts.
       - Escalation paths (if known).
     - **Recovery**:
       - How to roll back or mitigate issues.
       - Data correction/cleanup steps where applicable.
   - Integrate:
     - Hook behavior as part of runbooks (e.g., “check quality gate hook X if Y occurs”).

10. **Hook-Aware Documentation**
    - Clearly describe:
      - Which hooks are involved with this feature:
        - Prompt-ops hooks (UserPromptSubmit, Stop).
        - Multi-agent hooks (SubagentStop, Stop).
        - AI Chat Builder hooks.
        - PreCompact/session hooks.
      - How those hooks influence:
        - Development workflows.
        - Quality and safety gates.
        - Operational decisions (e.g., auto-rollback, escalation).

11. **Review & Consistency Checks**
    - Ensure:
      - Docs match actual code behavior and configuration.
      - Terminology is consistent with CLAUDE.md and project docs.
    - Adjust:
      - Any sections that conflict with reality based on recent changes.

12. **Summarize & Package**
    - Provide:
      - A concise “Docs & Release Summary” at the end, including:
        - Key links (files, sections, dashboards).
        - Release version and date.
        - Pointers for future work or next iterations.
    - This summary can then be:
      - Copied into `CLAUDE.md`, CHANGELOG, or internal wikis.
      - Used as a reference for the next development cycle.

---

## Output Structure (What Claude Should Return)

For a 09 session, the answer should follow this structure (or a close variant tailored to user preferences):

1. **Feature / Release Overview**
   - Name, ID, version, and a short description.
   - Status (e.g., “ready for staging”, “production-ready”).

2. **Fact Sheet**
   - Purpose and key capabilities.
   - Dependencies, integrations, and high-level design summary.

3. **Developer Documentation**
   - Key modules, data models, and flows.
   - Registry integration and internal extension points.
   - References to hooks and how they relate to code structure.

4. **API & UI Documentation**
   - API endpoints and interfaces.
   - UI flows and key screens (if applicable).
   - Examples and edge cases.

5. **AI & Prompt Documentation** (if applicable)
   - Personas, prompts, and flows.
   - AI Chat Builder and hook integration.
   - Example interactions and safety notes.

6. **Security & Compliance Summary**
   - Controls and mitigations from 07 relevant to this feature.
   - Known risks and their severities.

7. **Observability & Performance Summary**
   - Metrics, logs, and traces.
   - Dashboards and alerts.
   - Performance posture and any known bottlenecks.

8. **Release Notes**
   - Changelog-style bullets (features, fixes, changes).
   - Breaking changes (if any).
   - Deployment and migration notes.

9. **Runbooks & Operational Guides**
   - Normal operation checks.
   - Incident-response playbooks.
   - Recovery and rollback procedures.

10. **Hook & Workflow Notes**
    - How this feature fits into:
      - /commands, /agents, /tools, /skills.
      - The hook system across development and runtime.
    - Recommendations for using this feature in future autonomous sessions.

11. **Open Issues & Future Work**
    - TODOs and follow-ups.
    - Suggested 01–08 sessions for future iterations (e.g., “next performance pass, next security review”).

12. **Docs & Release Summary**
    - Short recap suitable for insertion into `CLAUDE.md` or a CHANGELOG entry.
    - Links or paths to canonical documentation locations.

---

## Evaluation Criteria

This docs, release & runbooks session is successful when:

1. A new engineer or operator could reasonably:
   - Understand what the feature does and how it is built.
   - Find and use relevant APIs/flows.
   - Troubleshoot common issues using the provided runbooks.
2. Stakeholders can:
   - Read release notes and understand the value and impact.
   - Identify any breaking changes or risks.
3. Documentation:
   - Accurately reflects implemented behavior and architecture.
   - Captures how hooks and multi-agent workflows are used for this feature.
4. The output is:
   - Well-structured, concise, and free of major ambiguities.
   - Ready to be copied into CLAUDE.md, project docs, and release artifacts.

---

## Reasoning Checklist (For Claude to Self-Verify)

Before finishing, Claude should verify:

- [ ] Did I clearly identify the feature/release scope and audience?  
- [ ] Did I build a concise but complete fact sheet that anchors all other docs?  
- [ ] Did I document developer-facing details (modules, data models, flows, registries) accurately?  
- [ ] Did I describe APIs, UI flows, and (if applicable) AI behavior in a way that is usable and testable?  
- [ ] Did I summarize security, observability, and performance aspects in a way that supports operations?  
- [ ] Did I produce release notes that clearly communicate changes, risks, and deployment considerations?  
- [ ] Did I provide at least one runbook or operational guide linking symptoms to signals and actions?  
- [ ] Did I explain how hooks, /agents, /tools, /skills, and /commands relate to this feature’s lifecycle?  
- [ ] Is the final output coherent, consistent with 01–08, and suitable to be treated as a canonical reference for this slice?  

If any item is not satisfied, refine the documentation and release artifacts **within this session** before considering the feature fully documented and releasable.

---
