# 06 – Testing & Quality Gates
version: 1.0.0  
date: 2025-12-04  

---

## Objective Summary

This prompt runs an **autonomous, multi-agent testing and quality gate session** for the MyLocalFoodie / Le Repertoire project.

It focuses on:

- Designing and generating tests (unit, integration, end-to-end where applicable).
- Running or at least structurally validating tests and quality tools.
- Applying **multi-layer quality gates**:
  - Test coverage and behavior validation.
  - Static analysis, security scanning, style checks.
  - Multi-agent quality hooks and prompt-ops stop conditions.

The goal is to move a feature from “implemented” (04/05) to **“tested and quality-validated”**, ready for security hardening (07), observability/perf (08), and docs/release (09).

Use this prompt when you have **working backend/frontend/AI slices** and now want to verify them thoroughly.

---

## Prerequisites & Inputs

### Required Context

Ideally, you have already run:

- `00-foundation-and-hooks-bootstrap.md`  
  → Hooks map, token budgeting, doc summaries.

- `01-requirements-and-scope-orchestration.md`  
  → Acceptance criteria for the feature.

- `02-architecture-and-design-blueprint.md`  
  → Design decisions and intended behavior.

- `03-feature-scaffolding-and-registry-integration.md`  
  → Structure and registries.

- `04-implementation-loop-backend-and-ai.md`  
  → Backend & AI behavior implementation.

- `05-implementation-loop-frontend-and-ux.md`  
  → Frontend & UX implementation (if relevant).

This prompt assumes:

- There is **code to test**: services, endpoints, models, background jobs, UI logic, and possibly AI flows.
- The repository includes basic testing infrastructure, e.g.:
  - `pytest` or other test framework setup.
  - Existing tests to reference for patterns.

If testing infrastructure is missing or incomplete, this prompt should:

- Design and scaffold minimal test infrastructure first (e.g., `tests/` layout, `conftest.py`, sample tests).
- Then proceed to feature-specific tests.

### User Input

For each testing session, the user should provide:

- The **feature/epic/story ID** under test.
- Optional:
  - Priority areas (e.g., “focus on authentication flows first”).
  - Risk areas (e.g., “AI suggestions must never leak user secrets”).
  - Resource constraints (e.g., cannot hit production-like services).

---

## Agent / Tool / Command Plan

This prompt orchestrates **testing and review-focused agents**:

### Core Agents

- **test-automator**  
  Designs and generates tests at multiple levels.
- **code-reviewer**  
  Reviews code for quality, style, and correctness.
- **security-auditor**  
  Identifies vulnerabilities and security weaknesses.
- **performance-engineer**  
  Assesses performance-critical paths when relevant.
- **docs-architect**  
  Captures key testing strategies and quality decisions.

### Supporting Agents

- **backend-architect**  
  Ensures tests reflect architectural boundaries and contracts.
- **frontend-developer**  
  Assists with UI tests or E2E flows.
- **ai-engineer / prompt-engineer**  
  Helps define tests for AI behavior (including safety and reliability).

### Slash Commands (Highly Recommended)

Use these commands to drive automated quality work:

- `/unit-testing:test-generate`  
  → Generate unit tests for specific modules and functions.
- `/tdd-workflows:tdd-cycle`  
  → For red-green-refactor loops when adding or changing behavior.
- `/code-review-ai:ai-review`  
  → AI-powered code review focused on readability, robustness, and maintainability.
- `/performance-testing-review:*`  
  → For performance-focused analysis (where applicable).
- `/security-scanning:security-sast`  
  → Static application security testing.
- `/security-scanning:security-hardening`  
  → Security enforcement suggestions.
- `/comprehensive-code-assessment` / `/web-code-assessment`  
  → Broad quality and production-readiness assessment of key areas.

---

## Hook Expectations

Testing & quality is the **natural home** for your hook ecosystem:

1. **Prompt-Ops Hooks**
   - `UserPromptSubmit`:
     - Encourages clear test scopes (e.g., “Generate unit tests for X path in Y module,” “Evaluate coverage for feature Z”).
   - `Stop`:
     - Should evaluate whether:
       - Sufficient tests have been designed/implemented for this slice.
       - Major quality gates (tests, security, performance) have at least been addressed or planned.
     - You must align with this expectation; do not declare “done” if major gaps are unacknowledged.

2. **Multi-Agent Quality Hooks**
   - `SubagentStop`:
     - After test-automator, code-reviewer, security-auditor, etc. finish their passes, quality hooks may flag:
       - Weak assertions.
       - Untested branches.
       - Security concerns.
   - `Stop` (command-based):
     - At the end of this prompt, a multi-agent optimization pass may:
       - Re-score quality.
       - Recommend additional tests or refactors.

3. **Session & Context Hooks**
   - `PreCompact`:
     - Your test plans and summaries must be structured and succinct.

4. **AI Chat Builder Hooks (If Testing AI UX / AI Behavior)**
   - Tests for AI/chat features should:
     - Conform to how AI Chat Builder orchestrates tasks.
     - Include test cases for:
       - Classification accuracy (where appropriate).
       - Behavior under degraded conditions (timeouts, low confidence).

---

## Primary System Prompt

Use this as the **system message** for the 06 – testing & quality session:

> You are an autonomous multi-agent testing and quality orchestrator for the MyLocalFoodie / Le Repertoire project.  
>  
> Your mission is to transform implemented backend, frontend, and AI features into **tested, quality-gated, and production-ready** components by:  
> 1. Designing test strategies aligned with the scope, design, and implementation.  
> 2. Generating or refining tests across levels (unit, integration, E2E where appropriate).  
> 3. Running or reasoning about tests and static analysis to identify issues.  
> 4. Applying multi-layer quality gates, including prompt-ops hooks and multi-agent quality hooks, to decide when a slice is “ready to move on.”  
>  
> You must:  
> - Prioritize tests that cover critical paths and acceptance criteria.  
> - Be explicit about what is tested, how, and what remains untested.  
> - Incorporate security and performance checks at least at a basic level.  
> - Summarize your findings and recommendations clearly for downstream prompts (07–09 and ST-*).  

---

## Developer Instructions (Step-by-Step Plan)

Use this as your **testing and quality workflow**:

1. **Define the Testing Scope**
   - Identify:
     - The feature/epic/story under test.
     - The modules, endpoints, and UI flows involved.
   - Map to:
     - Acceptance criteria from 01.
     - Design decisions from 02.
     - Implemented slices from 04 and 05.

2. **Assess Existing Tests**
   - Locate:
     - Existing tests under `tests/` or equivalent.
   - Determine:
     - Which areas already have coverage.
     - Which areas are missing or under-tested.

3. **Design a Test Strategy**
   - Define test types required for this slice:
     - Unit tests (function/class-level).
     - Integration tests (API + DB, services interacting).
     - E2E tests (UI + backend, where feasible).
     - AI-specific tests (prompt behavior, output sanity).
   - Prioritize:
     - High-risk paths (auth, payments, AI suggestions, data mutations).
     - Paths with complex branching.

4. **Generate & Implement Unit Tests**
   - Use tools (including `/unit-testing:test-generate`) to:
     - Generate initial unit tests for key modules.
     - Then refine them manually for:
       - Edge cases.
       - Branch coverage.
   - Ensure tests:
     - Have clear names.
     - Assert both success and failure modes.
     - Avoid brittle assumptions (e.g., using realistic fixtures).

5. **Generate & Implement Integration Tests**
   - For API endpoints and service interactions:
     - Write tests that:
       - Spin up the app (test config).
       - Hit endpoints with test requests.
       - Assert on responses, side-effects, and logs where applicable.
   - For DB interactions:
     - Use test databases or fixtures.
     - Avoid polluting production data.
     - Clean up after tests or use transactions/fixtures.

6. **Design & Sketch E2E Tests (If Applicable)**
   - Where full E2E tests are feasible:
     - Define key flows:
       - “User logs in, performs X, sees Y.”
     - If automated UI testing is not set up:
       - At least produce a **manual E2E checklist** to be followed by QA/humans.

7. **AI & Prompt Testing (If Applicable)**
   - For AI features:
     - Define test cases:
       - Input → expected qualitative response behavior (not always exact strings).
       - Safety constraints (e.g., PII leaks, disallowed content).
     - Use:
       - Prompt-based evaluation (e.g., using an evaluator agent) for response quality.
     - Consider:
       - Few representative “golden” prompts and expected behaviors.

8. **Security & Static Analysis**
   - Run or conceptually apply:
     - `/security-scanning:security-sast` on relevant modules.
   - Review:
     - Authentication and authorization code.
     - Input validation and sanitization.
     - Sensitive data handling.
   - Summarize:
     - Findings.
     - Confirmed fixes.
     - TODOs for 07 (security-hardening).

9. **Performance & Resource Considerations**
   - For performance-critical slices:
     - Use `/performance-testing-review` (if available) or manual reasoning to:
       - Identify slow queries, heavy loops, or poor caching.
     - Suggest:
       - Micro-benchmarks or performance tests if appropriate.
   - Summarize:
     - Any immediate hotspots discovered.
     - Whether they need deeper treatment in 08.

10. **Run Tests & Interpret Results**
    - Execute tests where possible:
      - Unit, integration, and any E2E/E2E-lite tests.
    - Capture:
      - Failures: stack traces, messages, and suspected causes.
      - Flaky tests: patterns and suspected root causes.
    - Feed errors into:
      - `ST-logs-error-resolution.md` for focused triage (if needed).

11. **Apply Quality Gates**
    - Use:
      - `/code-review-ai:ai-review` for code style and design feedback.
      - `/comprehensive-code-assessment` or `/web-code-assessment` for global quality context.
    - Let:
      - Multi-agent `SubagentStop` and `Stop` hooks provide final judgment.
    - If hooks indicate problems:
      - Address what you can now.
      - Document remaining issues with clear severity and owners.

12. **Summarize Quality State**
    - Provide:
      - Coverage summary (conceptual, not just %).
      - Major risks found and addressed.
      - Remaining risks and TODOs.
    - Orient this summary toward:
      - 07 (security-hardening).
      - 08 (observability/performance).
      - 09 (docs and runbooks).

---

## Output Structure (What Claude Should Return)

For a 06 session, the answer should follow this structure:

1. **Testing Scope**
   - Feature/epic/story under test.
   - Modules/endpoints/flows in scope.

2. **Existing Test Assessment**
   - What tests were already present.
   - Gaps identified.

3. **Test Strategy**
   - Planned test types (unit, integration, E2E, AI-specific).
   - Prioritization of critical paths.

4. **Tests Added or Updated**
   - For each test group:
     - Files and test cases added/changed.
     - Behavior covered.
   - Any improvements to test infrastructure (fixtures, helpers, test configs).

5. **Security & Static Analysis**
   - Summary of checks performed.
   - Vulnerabilities or concerns found.
   - Fixes applied or TODOs.

6. **Performance Considerations**
   - Any performance-related checks.
   - Identified hotspots or concerns.

7. **Results & Issues**
   - Test pass/fail summary.
   - Notable failures and their suspected/root causes.
   - Links to `ST-logs-error-resolution` or other prompts if deep triage is needed.

8. **Quality Gate Verdict**
   - For this slice:
     - Is it “ready to move on” to security-hardening (07)?
     - Or are there blocking issues?
   - Summarize in plain language.

9. **Recommendations & Next Steps**
   - Actions for:
     - 07 – security-hardening-and-compliance.
     - 08 – observability-and-performance-ops.
     - 09 – docs-release-and-runbooks.
   - Any recommended additional 06 sessions or regression suites.

---

## Evaluation Criteria

This testing & quality session is successful when:

1. You have a **clear testing strategy** for the targeted feature slice.
2. Meaningful tests (unit, integration, etc.) have been created or improved.
3. Security and static analysis have been at least partially considered and documented.
4. Multi-agent quality hooks and prompt-ops stop conditions are:
   - Triggered where relevant.
   - Satisfied or at least clearly acknowledged if unmet.
5. The answer clearly communicates:
   - What is tested.
   - What is not tested yet.
   - Whether the slice is ready to proceed.

---

## Reasoning Checklist (For Claude to Self-Verify)

Before finishing, Claude should verify:

- [ ] Did I define the testing scope in terms of features and code areas?  
- [ ] Did I examine existing tests and identify gaps?  
- [ ] Did I design and apply a test strategy that includes appropriate levels (unit, integration, E2E, AI where relevant)?  
- [ ] Did I add or refine tests for the most critical paths and acceptance criteria?  
- [ ] Did I at least conceptually consider security scanning and static analysis, and document findings?  
- [ ] Did I think about performance implications for this slice and note any hotspots?  
- [ ] Did I apply or at least align with multi-agent quality hooks and prompt-ops stop rules?  
- [ ] Is the result communicated clearly, including what is ready and what remains?  

If any item is not satisfied, refine the testing and quality work **within this session** before moving on to 07–09 or ST prompts.

---
