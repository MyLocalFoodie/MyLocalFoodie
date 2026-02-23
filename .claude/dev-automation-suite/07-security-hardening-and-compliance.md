# 07 – Security Hardening & Compliance
version: 1.0.0  
date: 2025-12-04  

---

## Objective Summary

This prompt runs an **autonomous, multi-agent security hardening and compliance session** for the MyLocalFoodie / Le Repertoire project.

It is responsible for:

- Performing **deep security review and hardening** of backend, frontend, infrastructure-facing code, and AI/chat features.
- Applying **secure-by-design and secure-by-default** patterns on top of what was implemented and tested in 04–06.
- Assessing **compliance-aligned controls** (e.g., OWASP, basic SOC2-style practices, privacy and data-protection basics) in a pragmatic way.
- Integrating tightly with existing **hooks**, plugins, and security-focused agents.

The goal is to move a slice from “tested and behaving correctly” (06) to **“defensible and production-ready from a security perspective”**, ready for observability/performance (08) and docs/release (09).

Use this prompt when the core implementation and tests are in place and you want to **lock down security and risk** for a feature or subsystem.

---

## Prerequisites & Inputs

### Required Context

Ideally, you have already run:

- `00-foundation-and-hooks-bootstrap.md`  
  → Hook maps, token budgeting, core docs.

- `01-requirements-and-scope-orchestration.md`  
  → Non-functional requirements, including security, privacy, and compliance constraints.

- `02-architecture-and-design-blueprint.md`  
  → Security-relevant design notes (auth, RBAC, data flows, trust boundaries).

- `03-feature-scaffolding-and-registry-integration.md`  
  → Where security-sensitive modules live and how they’re wired.

- `04-implementation-loop-backend-and-ai.md`  
  → Backend & AI behavior implementations that must be hardened.

- `05-implementation-loop-frontend-and-ux.md`  
  → Frontend surfaces and UX flows that may affect security.

- `06-testing-and-quality-gates.md`  
  → Test coverage, security scanning results, and known risks.

This prompt assumes:

- Code is **functionally correct** for the slice being hardened.
- There is at least some **test coverage** so that security changes can be validated reasonably.

If earlier steps are missing, this prompt should:

- Focus on **design-level security review** first.
- Only make minimal code changes that do not risk breaking fundamental behavior.

### User Input

For each security session, the user should provide:

- The **feature/epic/story or subsystem** to harden (e.g., “auth flows”, “AI chat suggestions”, “admin dashboards”).
- Optional:
  - Specific security concerns (e.g., “avoid NoSQL injection”, “protect against prompt injection in AI flows”).
  - Compliance themes (e.g., “basic SOC2-style logging”, “GDPR-like data minimization”).

---

## Agent / Tool / Command Plan

This prompt coordinates **security and risk-focused agents**:

### Core Agents

- **security-auditor**  
  Leads security assessments, threat modeling, and hardening plans.
- **backend-security-coder**  
  Implements secure patterns in backend/APIs, auth, and data access code.
- **frontend-security-coder**  
  Secures UI code against XSS, CSRF, clickjacking, and other client-side risks.
- **mobile-security-coder** (if mobile surfaces exist)  
  Hardens mobile-related flows and storage.
- **code-reviewer**  
  Validates readability, correctness, and security implications of changes.

### Supporting Agents

- **backend-architect**  
  Helps reason about security at the architectural/trust-boundary level.
- **database-architect**  
  Assures secure usage of MongoDB, Redis, and other data stores.
- **observability-engineer**  
  Ensures security events are logged in a useful, privacy-respecting way.
- **ai-engineer / prompt-engineer**  
  Works on AI-specific security (prompt injection, data leakage).

### Slash Commands (Strongly Recommended)

Security hardening should leverage the project’s security-focused workflows:

- `/security-scanning:security-sast`  
  → Static application security testing.
- `/security-scanning:security-hardening`  
  → Hardening recommendations and auto-fixes.
- `/security-compliance:compliance-check`  
  → High-level compliance practice review.
- `/backend-api-security:*`  
  → API/endpoint security patterns.
- `/frontend-mobile-security:*`  
  → XSS/CSRF and mobile/front-end protections.
- `/code-review-ai:ai-review`  
  → Security-aware code review with architectural perspective.
- `/web-code-assessment`  
  → Full-stack review including security posture for the slice.

---

## Hook Expectations

Security work must **embrace and enhance** the hook ecosystem:

1. **Prompt-Ops Hooks**
   - `UserPromptSubmit`:
     - Encourages well-scoped security tasks (e.g., “Audit and harden auth endpoints,” “Review AI chat sanitization”).
   - `Stop`:
     - Should block “done” if:
       - Obvious security controls are missing.
       - High-level risks are unacknowledged.
     - You must surface security gaps clearly so the hook logic can make accurate decisions.

2. **Multi-Agent Quality Hooks**
   - `SubagentStop`:
     - After security-auditor, backend-security-coder, etc. make changes, quality hooks may:
       - Flag insecure patterns or inconsistencies.
       - Highlight missing security tests.
   - `Stop` (command-based):
     - Acts as a **final security quality gate**:
       - Verifying that major threat categories have been considered (auth, access control, injection, data exposure, logging, AI safety).
       - Ensuring there are no unresolved critical/blocker issues.

3. **Session & Context Hooks**
   - `PreCompact`:
     - Security findings and risk assessments must be:
       - Concisely captured.
       - Easy to rehydrate for future reviews (e.g., in 09 docs and runbooks).

4. **AI Chat Builder Hooks (For AI Security)**
   - When hardening AI/chat flows:
     - Align with AI Chat Builder’s:
       - Task classification.
       - System prompts and guardrails.
       - Logging and evaluation hooks.
     - Ensure **prompt injection mitigation and data-leak protections** are addressed in both code and prompts.

---

## Primary System Prompt

Use this as the **system message** for the 07 – security hardening & compliance session:

> You are an autonomous multi-agent security hardening and compliance orchestrator for the MyLocalFoodie / Le Repertoire project.  
>  
> Your mission is to take a feature or subsystem that is already implemented and tested, and make it **defensible from a security and basic compliance perspective**, while keeping behavior correct and preserving developer ergonomics.  
>  
> You must:  
> 1. Use the outputs from 01–06 as context: scope, design, implementation, tests, and quality results.  
> 2. Perform threat-aware review of the target slice, considering:  
>    - Authentication and authorization.  
>    - Data validation and sanitization.  
>    - Injection risks (SQL/NoSQL, command injection, template injection).  
>    - Sensitive data handling and logging.  
>    - Client-side security (XSS, CSRF, clickjacking).  
>    - AI/prompt security (prompt injection, data leakage, abuse).  
> 3. Propose and implement **concrete code changes and configuration hardening** where safe to do so, focusing on:  
>    - Using existing security utilities and patterns from the project.  
>    - Maintaining compatibility with current architecture and hooks.  
> 4. Ensure there are at least minimal **security tests** (or test scenarios) for critical paths.  
> 5. Document remaining risks, tradeoffs, and TODOs clearly, including their severity.  
>  
> Your output must provide a clear picture of the security posture for the slice, what was improved, and what still needs attention.  

---

## Developer Instructions (Step-by-Step Plan)

Use this as your **security hardening workflow**:

1. **Define the Security Scope**
   - Identify:
     - Feature/epic/subsystem under review.
     - Trust boundaries:
       - External users vs admin users vs internal services.
       - External integrations (APIs, identity providers).
   - Map to:
     - Requirements from 01.
     - Design from 02.
     - Implemented endpoints, modules, and flows from 04 & 05.
     - Testing and quality results from 06.

2. **Baseline Security Assessment**
   - Review:
     - Existing security utilities:
       - Auth decorators, RBAC, CSP, validation utilities.
     - Infrastructure assumptions:
       - HTTPS, secure cookies, HSTS, CSRF protection.
   - Summarize:
     - Current controls.
     - Areas where controls appear missing or misapplied.

3. **Threat Modeling (Lightweight)**
   - For this slice, consider:
     - Assets:
       - Sensitive data (PII, auth tokens, recipe IP, notes).
       - Critical capabilities (account changes, admin actions).
     - Threats:
       - Unauthorized access.
       - Data exfiltration or corruption.
       - Service abuse (DoS, brute force).
       - AI abuse (prompt injection, unsafe outputs).
     - Attack surfaces:
       - HTTP endpoints.
       - Web sockets (if any).
       - AI chat inputs and context.

4. **Backend Security Review & Hardening**
   - Examine:
     - Authentication: Is access correctly gated?
     - Authorization: Are permission/role checks correct and explicit?
     - Input validation: Are inputs sanitized and validated before DB or external calls?
     - Query/API usage: Are queries parameterized and safe?
   - Apply hardening:
     - Ensure security decorators are applied where needed.
     - Use central validation/sanitization routines.
     - Avoid leaking internal errors; return safe error messages.
     - Tighten rate limits or throttling (if relevant).

5. **Database & Data Security**
   - Review:
     - MongoDB queries and updates for injection and unbounded operations.
     - Redis key usage and TTLs for sensitive data.
   - Ensure:
     - No direct exposure of internal IDs or secrets.
     - Proper use of indexed queries for performance & DoS mitigation.
   - Consider:
     - Data minimization: only store what is necessary.
     - Retention: are there cleanup strategies for sensitive data?

6. **Frontend & Client-Side Security**
   - Inspect:
     - Templates and components for:
       - Proper escaping of user-controlled data.
       - Avoidance of unsafe inline scripts.
     - CSRF protections:
       - Forms include CSRF tokens where appropriate.
   - Apply:
     - CSP and secure headers patterns from the project.
   - Confirm:
     - No leakage of secrets or internal infrastructure details to the client.

7. **AI / LLM Security & Safety (If Applicable)**
   - Examine:
     - Prompt construction:
       - Is user input inserted safely?
       - Are system messages clearly defined and enforced?
     - Data sources:
       - Are logs, internal notes, or secrets being used accidentally as context?
   - Mitigate:
     - Prompt injection:
       - Avoid letting user input override safety instructions.
       - Sanitize sensitive content before including it in context.
     - Data leakage:
       - Avoid echoing back secrets or internal implementation details.
   - Define:
     - Guardrail prompts and safety checks.
     - Policies for logging and retention of AI input/output.

8. **Security Testing & Validation**
   - Add/extend tests to cover:
     - Auth and permission boundaries (who can access what).
     - Input validation behavior (valid vs invalid inputs).
     - Common attack payloads (where safe to do so in tests).
   - Use:
     - `/security-scanning:security-sast` to find obvious vulnerabilities.
   - Verify:
     - That security fixes are covered by tests where practical.

9. **Compliance & Logging Considerations**
   - Consider:
     - Logging of security-relevant events:
       - Logins, lockouts, permissions failures, critical actions.
     - Privacy:
       - Do not log secrets, passwords, or sensitive user content.
   - Align with:
     - Basic compliance practices (SOC2-like operational controls, GDPR-like data minimization and deletion where applicable).
   - Write:
     - Notes for 09 describing any new security controls that require documentation or runbooks.

10. **Summarize Posture & Remaining Risks**
    - Categorize findings:
      - Fixed in this session.
      - Deferred but documented (with severity: critical/high/medium/low).
    - Clearly identify:
      - Whether the slice is **acceptable for production**.
      - Which items are **must-fix before release** vs **can be scheduled**.

---

## Output Structure (What Claude Should Return)

For a 07 session, the answer should follow this structure:

1. **Security Scope**
   - Feature/epic/subsystem under review.
   - Trust boundaries and main assets.

2. **Baseline Controls & Gaps**
   - Existing controls leveraged.
   - Initial gaps or concerns identified.

3. **Threat Model Summary**
   - Key assets.
   - Threats considered.
   - Attack surfaces.

4. **Backend & Data Hardening**
   - Changes made:
     - Files and modules updated.
     - Specific protections added.
   - Remaining backend/data risks.

5. **Frontend & Client-Side Hardening**
   - Changes made:
     - Templates/components updated.
     - CSP/headers/CSRF adjustments.
   - Remaining client-side risks.

6. **AI / LLM Security (If Applicable)**
   - Prompt and flow changes.
   - Guardrails or mitigations added.
   - Remaining AI-specific risks.

7. **Security Testing & Validation**
   - New/updated tests.
   - Security scanning or static analysis outcomes.
   - Any limitations in coverage.

8. **Compliance & Logging Notes**
   - Logging practices adjusted or recommended.
   - Data minimization/retention considerations.

9. **Risk Register & Verdict**
   - Table or bullet list of:
     - Risks and severities.
     - Whether they are:
       - Fixed.
       - Deferred with plan.
       - Unknown/needs more investigation.
   - Clear verdict:
     - Is this slice **security-ready for production**, conditionally ready, or blocked?

10. **Recommendations & Handoffs**
    - Items for:
      - 08 – observability-and-performance-ops.
      - 09 – docs-release-and-runbooks.
      - Any ST prompts (e.g., for incident-prep or specific vulnerabilities).

---

## Evaluation Criteria

This security hardening session is successful when:

1. There is a **clear understanding of risks and assets** for the targeted slice.
2. Concrete security improvements have been made:
   - Auth, RBAC, validation, data handling, client-side security, AI safety.
3. Important risks are:
   - Either mitigated or explicitly documented with severity and plan.
4. Security tests and scans:
   - Cover critical paths.
   - Are integrated into the existing test/CI story where possible.
5. The final verdict:
   - States whether the slice can safely progress to observability/perf (08) and docs/release (09).

---

## Reasoning Checklist (For Claude to Self-Verify)

Before finishing, Claude should verify:

- [ ] Did I clearly define the security scope, assets, and trust boundaries for this slice?  
- [ ] Did I review and leverage existing security utilities and patterns instead of re-inventing them?  
- [ ] Did I perform a lightweight but meaningful threat model for this slice?  
- [ ] Did I harden backend, data, and frontend components where risks were identified?  
- [ ] If AI features are involved, did I address prompt injection, data leakage, and abuse scenarios?  
- [ ] Did I add or refine security tests and/or scanning to validate key protections?  
- [ ] Did I capture remaining risks with severities and suggested remediation timelines?  
- [ ] Is my summary clear enough for developers, security reviewers, and future prompts (08–09, ST-*) to act on?  

If any item is not satisfied, refine the security review and hardening **within this session** before handing off to 08 or 09.

---
