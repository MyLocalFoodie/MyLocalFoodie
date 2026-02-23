# Token Budget Guide: Development Automation Prompts
version: 1.0.0
date: 2025-12-04

---

## Table of Contents

1. [Token Budget Philosophy](#token-budget-philosophy)
2. [Budget Allocations by Prompt](#budget-allocations-by-prompt)
3. [Budget Tracking Templates](#budget-tracking-templates)
4. [Context Optimization Strategies](#context-optimization-strategies)
5. [Budget Management Best Practices](#budget-management-best-practices)
6. [Emergency Budget Procedures](#emergency-budget-procedures)

---

## Token Budget Philosophy

### **Core Principles**

1. **Efficiency Over Completeness**
   - Use summaries and references instead of full content dumps
   - Load context incrementally, not all at once
   - Leverage PreCompact hooks for automatic compression

2. **Slice-Based Budgeting**
   - Implementation prompts (04, 05) work in small slices
   - Each slice has its own sub-budget
   - Prevents runaway token usage on large features

3. **Context Reuse**
   - Bootstrap session (00) creates reusable summaries
   - Later prompts reference these summaries, not raw docs
   - Each prompt builds on previous outputs

4. **Hook-Driven Compression**
   - PreCompact hooks summarize long conversations
   - Multi-agent Stop hooks consolidate findings
   - Session hooks maintain clean state transitions

### **Total Available Budget**

- **Claude Code Session Limit**: ~200,000 tokens
- **Recommended Core Flow (00-09)**: 183,000 tokens (91.5% of limit)
- **Safety Buffer**: 17,000 tokens (8.5%)

**Why the Buffer?**
- Unexpected hook outputs
- Error messages and retries
- User clarifications
- Emergency context expansion

---

## Budget Allocations by Prompt

### **00-foundation-and-hooks-bootstrap.md**

**Total Budget**: 15,000 tokens

| Component | Budget | Purpose |
|-----------|--------|---------|
| **Input Context** | 5,000 | User request + prior session summary (if resuming) |
| **Doc Summaries** | 6,000 | CLAUDE.md, architecture, hooks, agents, skills, plugins (summarized) |
| **Hook Configuration** | 2,000 | settings.json, hooks.json files inspection |
| **Output** | 2,000 | Session bootstrap report, readiness checklist |

**Budget Tracking Template**:
```markdown
## 00-foundation Token Budget Tracking

| Section | Tokens Used | Budget | Status | Notes |
|---------|-------------|--------|--------|-------|
| User Input | 234 | 5,000 | ✓ | Fresh session start |
| CLAUDE.md Summary | 892 | 1,500 | ✓ | Extracted key concepts only |
| architecture.md Summary | 456 | 1,000 | ✓ | Focus on registry patterns |
| Hook Configs | 1,234 | 2,000 | ✓ | All hook files inspected |
| Bootstrap Report | 1,567 | 2,000 | ⚠️ | Slightly over, acceptable |
| **TOTAL** | **4,383** | **15,000** | **✓** | **29% utilization** |

**Carried Forward to 01**:
- Session Knowledge Sketch (~800 tokens)
- Hook Behavior Map (~600 tokens)
- Token Budget Strategy (~400 tokens)
```

**Optimization Tips**:
- Use bullet points, not paragraphs for doc summaries
- Extract only hook event → effect mappings
- Defer deep plugin details until needed

---

### **01-requirements-and-scope-orchestration.md**

**Total Budget**: 12,000 tokens

| Component | Budget | Purpose |
|-----------|--------|---------|
| **Input Context** | 2,000 | User feature request + session sketch from 00 |
| **Scope Analysis** | 4,000 | Agent-driven requirements elicitation |
| **Backlog Creation** | 3,000 | Epics, stories, tasks breakdown |
| **Scope Capsule** | 1,000 | Ultra-compressed summary for later prompts |
| **Output** | 2,000 | Structured scope document |

**Budget Tracking Template**:
```markdown
## 01-requirements Token Budget Tracking

| Section | Tokens Used | Budget | Status | Notes |
|---------|-------------|--------|--------|-------|
| User Request | 456 | 1,000 | ✓ | "Add recipe recommendation engine" |
| Session Sketch (from 00) | 823 | 1,000 | ✓ | Loaded from .claude/context/ |
| Requirements Elicitation | 2,345 | 4,000 | ✓ | backend-architect + prompt-engineer |
| Backlog Breakdown | 2,678 | 3,000 | ⚠️ | 6 epics, 18 stories |
| Scope Capsule | 234 | 1,000 | ✓ | 3-bullet ultra summary |
| Final Scope Doc | 1,456 | 2,000 | ✓ | Structured markdown output |
| **TOTAL** | **7,992** | **12,000** | **✓** | **67% utilization** |

**Carried Forward to 02**:
- Scope Capsule (234 tokens)
- Acceptance Criteria List (~400 tokens)
- Dependencies & Constraints (~300 tokens)
```

**Optimization Tips**:
- Don't re-read architecture.md; reference the summary from 00
- Use tables for requirements, not prose
- Scope capsule should be ≤ 250 tokens

---

### **02-architecture-and-design-blueprint.md**

**Total Budget**: 20,000 tokens

| Component | Budget | Purpose |
|-----------|--------|---------|
| **Input Context** | 2,500 | Scope capsule + session sketch + user input |
| **Design Work** | 10,000 | Multi-agent architecture design (backend, data, UI, AI) |
| **Diagrams** | 2,500 | Mermaid ERDs, sequence diagrams |
| **Cross-Cutting** | 3,000 | Security, testing, observability design notes |
| **Output Blueprint** | 2,000 | Structured design document |

**Budget Tracking Template**:
```markdown
## 02-architecture Token Budget Tracking

| Section | Tokens Used | Budget | Status | Notes |
|---------|-------------|--------|--------|-------|
| Scope Capsule (from 01) | 234 | 500 | ✓ | Referenced, not re-loaded |
| Session Sketch (from 00) | 156 | 500 | ✓ | Key patterns only |
| User Clarifications | 345 | 1,500 | ✓ | Follow-up questions |
| Backend Design | 3,456 | 4,000 | ✓ | backend-architect + database-architect |
| Data Schema Design | 2,123 | 3,000 | ✓ | MongoDB collections, indices |
| UI/UX Design | 1,567 | 2,000 | ✓ | frontend-developer guidance |
| AI Flow Design | 1,234 | 1,000 | ⚠️ | ai-engineer, complex persona flows |
| Mermaid Diagrams | 1,890 | 2,500 | ✓ | ERD + sequence diagrams |
| Security Notes | 678 | 1,000 | ✓ | Auth, RBAC, validation points |
| Testing Strategy | 567 | 1,000 | ✓ | Test levels and coverage goals |
| Blueprint Output | 1,789 | 2,000 | ✓ | Structured markdown |
| **TOTAL** | **14,039** | **20,000** | **✓** | **70% utilization** |

**Carried Forward to 03**:
- Design Blueprint Reference (file path, not content)
- Key Architectural Decisions (~500 tokens)
- Registry Integration Plan (~400 tokens)
```

**Optimization Tips**:
- Reference scope doc by path: `See .claude/context/feature-X-scope.md`
- Use Mermaid for complex relationships, not lengthy descriptions
- Keep "why" notes short; full ADRs can be separate docs

---

### **03-feature-scaffolding-and-registry-integration.md**

**Total Budget**: 15,000 tokens

| Component | Budget | Purpose |
|-----------|--------|---------|
| **Input Context** | 2,000 | Design blueprint + scope reference + session sketch |
| **Scaffolding Plan** | 3,000 | File/module/registry creation plan |
| **Code Generation** | 7,000 | Stub modules, blueprints, routes, models |
| **Registry Wiring** | 2,000 | Update registries, validate discovery |
| **Output Summary** | 1,000 | Created files list, TODOs, next steps |

**Budget Tracking Template**:
```markdown
## 03-scaffolding Token Budget Tracking

| Section | Tokens Used | Budget | Status | Notes |
|---------|-------------|--------|--------|-------|
| Design Blueprint Ref | 123 | 500 | ✓ | Path + key decisions only |
| Scope Capsule | 234 | 500 | ✓ | Quick sanity check |
| Session Sketch | 156 | 1,000 | ✓ | Registry patterns from 00 |
| Scaffolding Plan | 1,456 | 3,000 | ✓ | python-pro + backend-architect |
| Backend Modules | 3,234 | 3,500 | ✓ | Stub service, BP, registry |
| Data Models | 1,567 | 2,000 | ✓ | MongoEngine models with TODOs |
| UI Routes (if needed) | 1,123 | 1,500 | ✓ | Flask route stubs |
| Registry Updates | 1,234 | 2,000 | ✓ | Blueprint, service, model registries |
| Import Validation | 456 | 1,000 | ✓ | Conceptual check, no errors |
| Summary Output | 678 | 1,000 | ✓ | File list + TODO markers |
| **TOTAL** | **10,261** | **15,000** | **✓** | **68% utilization** |

**Carried Forward to 04/05**:
- File Paths Created (~200 tokens as list)
- TODO Markers (~300 tokens)
- Registry Validation Status (~150 tokens)
```

**Optimization Tips**:
- Generate stub code with clear `# TODO: implement X` comments
- Don't include full file content in summary, just paths
- Validate imports conceptually; full test in 06

---

### **04-implementation-loop-backend-and-ai.md**

**Total Budget**: 25,000 tokens **per implementation slice**

**Slice Definition**: 1-3 related endpoints OR 1 complete service module OR 1 AI flow

| Component | Budget | Purpose |
|-----------|--------|---------|
| **Input Context** | 2,000 | Design + scaffold summary + current slice scope |
| **Slice Planning** | 2,000 | Which TODOs to tackle, dependencies |
| **Backend Implementation** | 12,000 | Actual code writing, logic, validation, error handling |
| **AI/LLM Implementation** | 5,000 | Prompts, flows, persona logic (if applicable) |
| **Lightweight Testing** | 2,000 | Unit tests for critical paths |
| **Slice Summary** | 2,000 | What was done, TODOs remaining, next slice |

**Budget Tracking Template (Per Slice)**:
```markdown
## 04-backend-ai Token Budget Tracking (Slice 2 of 4)

**Slice Scope**: Recipe recommendation API endpoint + ML service integration

| Section | Tokens Used | Budget | Status | Notes |
|---------|-------------|--------|--------|-------|
| Design Reference | 234 | 500 | ✓ | Endpoint spec from 02 |
| Scaffold Reference | 156 | 500 | ✓ | Stub files from 03 |
| Slice Planning | 1,234 | 2,000 | ✓ | python-pro + backend-architect |
| Service Logic | 4,567 | 6,000 | ✓ | Recommendation algorithm |
| API Endpoint | 2,345 | 3,000 | ✓ | Blueprint route + validation |
| AI Integration | 3,456 | 5,000 | ✓ | Prompt construction for suggestions |
| Error Handling | 1,234 | 2,000 | ✓ | Try/except + logging |
| Unit Tests | 1,678 | 2,000 | ⚠️ | 4 tests added |
| Slice Summary | 1,123 | 2,000 | ✓ | Slice 2 complete, 2 more to go |
| **TOTAL** | **16,027** | **25,000** | **✓** | **64% utilization** |

**Carry to Next Slice**:
- Completed Slices: [auth-service ✓, recipe-recommendation ✓]
- Remaining: [search-api, user-profile-api]
- Estimated Slices Remaining: 2 (50,000 tokens budgeted)
```

**Multi-Slice Management**:
```markdown
## Overall 04 Session Tracking (All Slices)

| Slice | Scope | Tokens | Status | Notes |
|-------|-------|--------|--------|-------|
| 1 | Auth service | 14,234 | ✓ | JWT + RBAC |
| 2 | Recipe recommendation | 16,027 | ✓ | ML integration |
| 3 | Search API | Est. 18,000 | Pending | Complex query logic |
| 4 | User profile API | Est. 12,000 | Pending | CRUD operations |
| **TOTAL** | **4 slices** | **60,261** | **50%** | **Within budget** |

**Total Budget for 04**: 25,000 × 4 = 100,000 tokens
**Actual Usage**: 60,261 tokens
**Buffer**: 39,739 tokens
```

**Optimization Tips**:
- One slice per session to stay focused
- Reference previous slice outputs by path, not content
- Use TODO markers liberally to defer non-critical work
- Each slice should be independently testable

---

### **05-implementation-loop-frontend-and-ux.md**

**Total Budget**: 25,000 tokens **per UI slice**

**Slice Definition**: 1-2 related components OR 1 complete page/view OR 1 UX flow

| Component | Budget | Purpose |
|-----------|--------|---------|
| **Input Context** | 2,000 | Design + scaffold + backend API contracts |
| **Slice Planning** | 2,000 | Which components/flows to implement |
| **UI Implementation** | 12,000 | Templates, components, routes, state logic |
| **Accessibility & UX** | 3,000 | A11y, responsiveness, loading/error states |
| **Frontend Validation** | 2,000 | Basic manual checks, UI tests if available |
| **Slice Summary** | 2,000 | Screenshots/flow description, TODOs, next slice |

**Budget Tracking Template (Per Slice)**:
```markdown
## 05-frontend-ux Token Budget Tracking (Slice 1 of 3)

**Slice Scope**: Recipe search page with filters and results grid

| Section | Tokens Used | Budget | Status | Notes |
|---------|-------------|--------|--------|-------|
| UI Design Reference | 345 | 500 | ✓ | Wireframes from 02 |
| Backend API Contracts | 234 | 500 | ✓ | /api/v1/recipes/search spec |
| Scaffold Reference | 123 | 500 | ✓ | Route stub from 03 |
| Slice Planning | 1,456 | 2,000 | ✓ | frontend-developer + ui-ux-designer |
| Search Form Component | 3,234 | 4,000 | ✓ | Input fields + validation |
| Filter Sidebar | 2,456 | 3,000 | ✓ | Allergen, dietary filters |
| Results Grid | 3,567 | 4,000 | ✓ | Recipe cards with lazy load |
| Loading/Error States | 1,234 | 2,000 | ✓ | Spinners + error messages |
| Responsiveness | 1,123 | 2,000 | ✓ | Mobile breakpoints |
| A11y (basic) | 678 | 1,000 | ✓ | Labels, ARIA where needed |
| Manual Validation | 456 | 1,000 | ✓ | Tested in browser |
| Slice Summary | 890 | 2,000 | ✓ | Screenshots + UX notes |
| **TOTAL** | **15,796** | **25,000** | **✓** | **63% utilization** |

**Carry to Next Slice**:
- Completed Pages: [search ✓]
- Remaining: [recipe-detail, user-profile]
- Estimated Slices Remaining: 2 (50,000 tokens budgeted)
```

**Optimization Tips**:
- Reuse component patterns from existing UI (reference, don't copy)
- Screenshots can be referenced by path, not embedded
- UX notes as bullets, not lengthy descriptions

---

### **06-testing-and-quality-gates.md**

**Total Budget**: 20,000 tokens

| Component | Budget | Purpose |
|-----------|--------|---------|
| **Input Context** | 2,000 | Implementation summaries from 04/05 + scope |
| **Test Strategy** | 3,000 | Test levels, priorities, coverage goals |
| **Unit Test Generation** | 7,000 | test-automator generates tests for backend/AI |
| **Integration Tests** | 3,000 | API tests, service interaction tests |
| **Security Scanning** | 2,000 | SAST results summary |
| **Quality Report** | 3,000 | Coverage summary, issues found, verdict |

**Budget Tracking Template**:
```markdown
## 06-testing Token Budget Tracking

| Section | Tokens Used | Budget | Status | Notes |
|---------|-------------|--------|--------|-------|
| Implementation Summary | 567 | 1,000 | ✓ | Reference to 04/05 outputs |
| Scope Acceptance Criteria | 345 | 1,000 | ✓ | From 01-requirements |
| Test Strategy Design | 2,345 | 3,000 | ✓ | test-automator + code-reviewer |
| Unit Tests (Backend) | 4,567 | 4,000 | ⚠️ | 37 tests generated |
| Unit Tests (AI) | 1,234 | 2,000 | ✓ | Prompt behavior tests |
| Integration Tests | 2,456 | 3,000 | ✓ | 12 API endpoint tests |
| UI Tests (basic) | 678 | 1,000 | ✓ | Snapshot tests for components |
| SAST Results | 1,234 | 2,000 | ✓ | security-auditor scan |
| Code Review | 1,456 | 2,000 | ✓ | code-reviewer findings |
| Quality Report | 2,123 | 3,000 | ✓ | Pass/fail summary, TODOs |
| **TOTAL** | **17,005** | **20,000** | **✓** | **85% utilization** |

**Quality Gate Verdict**:
- ✓ All critical paths tested
- ✓ No high-severity security issues
- ⚠️ Coverage at 78% (target 80%), acceptable
- → Ready for 07-security
```

**Optimization Tips**:
- Use test framework's concise output format
- SAST results: summary only, detailed logs in separate file
- Coverage as %, not line-by-line

---

### **07-security-hardening-and-compliance.md**

**Total Budget**: 18,000 tokens

| Component | Budget | Purpose |
|-----------|--------|---------|
| **Input Context** | 2,000 | Test results + implementation summary + scope |
| **Threat Modeling** | 3,000 | Lightweight STRIDE or similar analysis |
| **Backend Hardening** | 5,000 | Auth, validation, injection prevention |
| **Frontend Hardening** | 3,000 | XSS, CSRF, CSP enforcement |
| **AI Security** | 2,000 | Prompt injection, data leakage mitigations |
| **Security Report** | 3,000 | Risk register, mitigations, verdict |

**Budget Tracking Template**:
```markdown
## 07-security Token Budget Tracking

| Section | Tokens Used | Budget | Status | Notes |
|---------|-------------|--------|--------|-------|
| Test Results Reference | 234 | 500 | ✓ | SAST summary from 06 |
| Implementation Summary | 345 | 1,000 | ✓ | Security-sensitive paths |
| Scope & Requirements | 234 | 500 | ✓ | Compliance needs from 01 |
| Threat Model | 2,456 | 3,000 | ✓ | security-auditor STRIDE analysis |
| Backend Audit | 3,567 | 4,000 | ✓ | backend-security-coder review |
| Auth/RBAC Hardening | 1,234 | 1,000 | ⚠️ | Added rate limiting |
| Frontend Audit | 2,345 | 3,000 | ✓ | frontend-security-coder review |
| AI Security Review | 1,567 | 2,000 | ✓ | Prompt injection tests |
| Risk Register | 1,890 | 2,000 | ✓ | 3 high, 7 medium, 12 low |
| Mitigations Applied | 1,456 | 1,500 | ✓ | Fixed all high-severity |
| Security Verdict | 1,234 | 2,000 | ✓ | Production-ready with notes |
| **TOTAL** | **16,562** | **18,000** | **✓** | **92% utilization** |

**Security Posture**:
- ✓ All critical risks mitigated
- ✓ No high-severity vulnerabilities
- ⚠️ 3 medium-severity documented as acceptable
- → Ready for 08-observability
```

**Optimization Tips**:
- Threat model as structured table, not narrative
- Risk register: one line per risk with severity/status
- Don't include full SAST logs; reference by path

---

### **08-observability-and-performance-ops.md**

**Total Budget**: 15,000 tokens

| Component | Budget | Purpose |
|-----------|--------|---------|
| **Input Context** | 1,500 | Implementation + security summary + scope |
| **Signal Design** | 3,000 | Logs, metrics, traces, SLOs |
| **Backend Instrumentation** | 5,000 | Add logging, metrics, spans |
| **DB/Cache Instrumentation** | 2,000 | Query metrics, cache hit rates |
| **Performance Profiling** | 2,000 | Identify bottlenecks, apply optimizations |
| **Ops Report** | 1,500 | Dashboards, alerts, performance summary |

**Budget Tracking Template**:
```markdown
## 08-observability Token Budget Tracking

| Section | Tokens Used | Budget | Status | Notes |
|---------|-------------|--------|--------|-------|
| Implementation Summary | 234 | 500 | ✓ | Critical paths from 04/05 |
| Security Summary | 156 | 500 | ✓ | Logging constraints from 07 |
| Scope & SLOs | 345 | 500 | ✓ | Performance targets from 01 |
| Signal Design | 2,456 | 3,000 | ✓ | observability-engineer plan |
| Logging Added | 2,345 | 2,500 | ✓ | Structured logs with correlation IDs |
| Metrics Added | 1,678 | 1,500 | ⚠️ | Latency, errors, throughput |
| Tracing Spans | 1,234 | 1,000 | ⚠️ | Critical paths instrumented |
| DB Instrumentation | 1,456 | 2,000 | ✓ | Slow query logging |
| Performance Profiling | 1,789 | 2,000 | ✓ | performance-engineer analysis |
| Optimizations Applied | 678 | 1,000 | ✓ | Index added, caching improved |
| Dashboards Designed | 1,123 | 1,500 | ✓ | Grafana/similar spec |
| Ops Report | 1,234 | 1,500 | ✓ | Operational readiness summary |
| **TOTAL** | **14,728** | **15,000** | **✓** | **98% utilization** |

**Operational Readiness**:
- ✓ All critical paths logged
- ✓ Key metrics exposed
- ✓ P95 latency < 300ms (target met)
- → Ready for 09-docs-release
```

**Optimization Tips**:
- Dashboard designs as bullet lists, not full configs
- Performance data as summary tables, not full traces
- Reference existing observability patterns from project

---

### **09-docs-release-and-runbooks.md**

**Total Budget**: 18,000 tokens

| Component | Budget | Purpose |
|-----------|--------|---------|
| **Input Context** | 2,000 | All previous outputs (01-08 summaries) |
| **Developer Docs** | 4,000 | API reference, module docs, code examples |
| **Release Notes** | 2,000 | Changelog, breaking changes, deployment notes |
| **Runbooks** | 5,000 | Normal ops, incident response, recovery procedures |
| **Hook/Workflow Docs** | 2,000 | Document hook usage, agent orchestration |
| **Final Summary** | 3,000 | Docs package, readiness verdict, handoff notes |

**Budget Tracking Template**:
```markdown
## 09-docs-release Token Budget Tracking

| Section | Tokens Used | Budget | Status | Notes |
|---------|-------------|--------|--------|-------|
| Scope Summary | 234 | 500 | ✓ | From 01-requirements |
| Design Summary | 345 | 500 | ✓ | From 02-architecture |
| Implementation Summary | 456 | 1,000 | ✓ | From 04/05 outputs |
| Test/Security Summary | 234 | 500 | ✓ | From 06/07 verdicts |
| Ops Summary | 234 | 500 | ✓ | From 08-observability |
| Developer Docs | 3,456 | 4,000 | ✓ | docs-architect + api-documenter |
| API Reference | 2,345 | 2,000 | ⚠️ | OpenAPI-style endpoint docs |
| Release Notes | 1,678 | 2,000 | ✓ | Changelog format |
| Runbook: Normal Ops | 1,456 | 2,000 | ✓ | Health checks, smoke tests |
| Runbook: Incidents | 2,345 | 2,500 | ✓ | Symptom → signal → action |
| Runbook: Recovery | 1,234 | 1,500 | ✓ | Rollback procedures |
| Hook Documentation | 1,567 | 2,000 | ✓ | Which hooks used, how |
| Final Summary | 2,123 | 3,000 | ✓ | Docs package + readiness |
| **TOTAL** | **17,707** | **18,000** | **✓** | **98% utilization** |

**Release Readiness**:
- ✓ All documentation complete
- ✓ Runbooks validated
- ✓ Release notes approved
- → Feature ready for deployment
```

**Optimization Tips**:
- Link to previous outputs instead of copying
- Runbooks as structured templates, not verbose narratives
- API docs: use OpenAPI schema references where possible

---

## Budget Tracking Templates

### **Session-Level Template**

Use this at the start of a full 00-09 workflow:

```markdown
# Feature: Recipe Recommendation Engine
## Session Token Budget Tracker

**Date Started**: 2025-12-04
**Estimated Total Budget**: 183,000 tokens
**Safety Buffer**: 17,000 tokens

| Prompt | Planned Budget | Actual Usage | Status | % of Total |
|--------|----------------|--------------|--------|------------|
| 00-foundation | 15,000 | 4,383 | ✓ | 2.4% |
| 01-requirements | 12,000 | 7,992 | ✓ | 4.4% |
| 02-architecture | 20,000 | 14,039 | ✓ | 7.7% |
| 03-scaffolding | 15,000 | 10,261 | ✓ | 5.6% |
| 04-backend-ai (4 slices) | 100,000 | 60,261 | ✓ | 32.9% |
| 05-frontend-ux (3 slices) | 75,000 | - | Pending | - |
| 06-testing | 20,000 | - | Pending | - |
| 07-security | 18,000 | - | Pending | - |
| 08-observability | 15,000 | - | Pending | - |
| 09-docs-release | 18,000 | - | Pending | - |
| **TOTAL** | **183,000** | **96,936** | **53%** | **53% complete** |

**Projection**:
- Completed: 96,936 tokens
- Remaining (est.): 55,000 tokens (05) + 86,000 (06-09) = 141,000 tokens
- **Total Projected**: ~152,000 tokens
- **Buffer Remaining**: ~31,000 tokens (✓ safe margin)

**Risk Assessment**: 🟢 Low - well under budget, good progress
```

### **Per-Prompt Template (Embedded in Each Prompt)**

Add this section to each prompt file's output:

```markdown
---
## Token Budget Report

**Prompt**: 04-implementation-loop-backend-and-ai (Slice 2)
**Budget Allocated**: 25,000 tokens
**Actual Usage**: 16,027 tokens
**Utilization**: 64%
**Status**: ✓ Within Budget

### Breakdown

| Category | Budget | Used | Status |
|----------|--------|------|--------|
| Input Context | 2,000 | 390 | ✓ |
| Planning | 2,000 | 1,234 | ✓ |
| Implementation | 17,000 | 12,025 | ✓ |
| Testing | 2,000 | 1,678 | ✓ |
| Output | 2,000 | 1,123 | ✓ |

### Optimization Notes
- Reused design reference by path (saved ~1,500 tokens)
- Stub code with TODOs instead of full impl (saved ~3,000 tokens)
- Next slice can reference this output by path

### Carried Forward to Next Prompt
- Completed functionality summary: 200 tokens
- Open TODOs: 150 tokens
- Registry updates needed: 100 tokens
- **Total**: 450 tokens

---
```

---

## Context Optimization Strategies

### **1. Reference, Don't Copy**

❌ **Bad** (wastes tokens):
```markdown
From the architecture document:
[copies entire 5,000-token design section]
```

✅ **Good** (efficient):
```markdown
See design in `.claude/context/recipe-rec-design.md` section 3.2.
Key decision: Use collaborative filtering + LLM re-ranking.
```

### **2. Summarize Summaries**

**First Pass** (00-foundation):
```markdown
CLAUDE.md Summary (892 tokens):
- Registry-driven architecture (blueprint, routes, services, models, personas)
- 81 agents across 38 plugins
- Hook ecosystem: prompt-ops, multi-agent quality, AI Chat Builder
- Token budget: use summaries, PreCompact hooks
[...more bullets...]
```

**Second Pass** (01-requirements, referencing 00):
```markdown
Architecture (per 00-foundation summary):
- Registry patterns: auto-discovery
- Hooks: will enforce quality gates
- Agents available: backend-architect, ai-engineer, etc.
```

### **3. Use Structured Data**

❌ **Narrative** (verbose):
```markdown
The authentication service needs to implement JWT token generation with a
configurable expiration time that defaults to 3600 seconds. It should also
validate tokens using the secret key from configuration and handle expired
tokens gracefully with appropriate error messages.
```

✅ **Structured** (concise):
```markdown
Auth Service Requirements:
- JWT generation (exp: 3600s default, configurable)
- Token validation (secret from config)
- Expired token handling (401 + clear error message)
```

### **4. Defer Details**

**In Early Prompts** (01-02):
```markdown
AI Flow: Recipe recommendations via LLM
- Input: user preferences, dietary restrictions
- Output: top 10 recipes with explanations
- Prompt design: TBD in 04
```

**In Implementation** (04):
```markdown
[Now include actual prompt template, system message, etc.]
```

### **5. Use File References Aggressively**

**Create Context Files**:
```
.claude/context/
├── session-bootstrap-report.md      # From 00
├── recipe-rec-scope.md               # From 01
├── recipe-rec-design.md              # From 02
├── recipe-rec-scaffold-summary.md   # From 03
├── recipe-rec-impl-slice-1.md       # From 04
├── recipe-rec-impl-slice-2.md       # From 04
└── ...
```

**Reference Them**:
```markdown
For full scope, see `.claude/context/recipe-rec-scope.md`.
Key requirement: P95 latency < 300ms (scope.md section 5.2)
```

### **6. Leverage PreCompact Hooks**

**Before Compaction** (long conversation):
```markdown
[15,000 tokens of back-and-forth discussion, clarifications, iterations]
```

**After PreCompact Hook** (summarized):
```markdown
Compaction Summary (from PreCompact hook):
- Finalized scope: recipe recommendation engine
- Architecture: collaborative filtering + LLM re-ranking
- Key decisions: MongoDB for user prefs, Redis for cache
- Open items: [TODOs listed]
- Token savings: 12,500 tokens → 800-token summary
```

### **7. Bullet-Point Discipline**

❌ **Paragraph Style**:
```markdown
The backend implementation for the recommendation service involves creating
a new module under app/modules/recommendations/ that will house the core
recommendation logic. This module will interact with the MongoDB database
to fetch user preferences and historical recipe interactions...
```

✅ **Bullet Style**:
```markdown
Backend Implementation:
- Module: `app/modules/recommendations/`
- DB: MongoDB (user prefs, interaction history)
- Logic: collaborative filtering algorithm
- Cache: Redis (24h TTL for rec results)
- API: `/api/v1/recipes/recommend` (POST)
```

---

## Budget Management Best Practices

### **1. Early Budget Awareness**

- Run 00-foundation to establish baseline
- Track usage after each prompt
- Project remaining budget after each phase

### **2. Slice Sizing**

**Implementation Prompts (04, 05)**:
- Small slice: 1 endpoint, simple logic → 10,000-15,000 tokens
- Medium slice: 2-3 endpoints, moderate complexity → 15,000-20,000 tokens
- Large slice: Complex logic, AI integration → 20,000-25,000 tokens

**Rule of Thumb**: If a slice estimate exceeds 25,000 tokens, split it.

### **3. Emergency Budget Recovery**

**If Running Low** (<20% budget remaining before completing 09):

1. **Trigger PreCompact Manually**:
   - Summarize last 3-5 exchanges
   - Reduce active context by 50-70%

2. **Reference Everything**:
   - Stop loading full outputs
   - Use file paths exclusively

3. **Skip Optional Sections**:
   - Reduce diagram complexity
   - Defer non-critical TODOs

4. **Use Haiku for Simple Tasks**:
   - If available, switch to Haiku for straightforward operations

### **4. Budget Monitoring Commands**

**Add to Session**:
```markdown
## Budget Check (run periodically)

Current Prompt: 04-backend-ai (slice 2)
Session Total So Far: 96,936 tokens
Remaining Budget: 86,064 tokens
Prompts Left: 05, 06, 07, 08, 09 (est. 141,000 tokens)
Status: ⚠️ May exceed - consider optimization

Actions:
- Reduce 05 slices from 3 to 2
- Combine 08 + 09 if feasible
- Use context files aggressively
```

---

## Emergency Budget Procedures

### **Budget Crisis Protocol**

**Trigger**: Total usage > 150,000 tokens and not yet at 09-docs-release

**Steps**:

1. **Immediate Compaction**:
   ```markdown
   Request: Run PreCompact hook NOW
   Expected: Reduce active context by 60-70%
   Save summary to: .claude/context/emergency-compact-YYYY-MM-DD.md
   ```

2. **Evaluate Remaining Work**:
   ```markdown
   Remaining Prompts: [list]
   Estimated Tokens: [estimate]
   Budget Available: [calculate]
   Gap: [if negative, flag red]
   ```

3. **Triage & Consolidation**:
   - **Can combine?**: 08-observability + 09-docs-release → single "Ops & Docs" pass
   - **Can defer?**: Move non-critical docs to follow-up session
   - **Can simplify?**: Reduce test generation, skip advanced instrumentation

4. **Execute Lean Mode**:
   ```markdown
   Lean Mode Activated:
   - All references by path only
   - No full file dumps
   - Bullet points only, no prose
   - Minimal examples
   - Skip optional diagrams
   ```

5. **Document & Continue**:
   ```markdown
   Budget Crisis Log:
   - Crisis triggered at: 04-backend-ai slice 3
   - Actions taken: [list]
   - Token savings: [estimate]
   - Revised plan: [adjusted workflow]
   ```

### **Post-Crisis Recovery**

**If Feature Complete but Docs Incomplete**:
- Save state to `.claude/context/feature-X-final-state.md`
- Start fresh session for docs only
- Run 00-foundation (minimal) + 09-docs-release

---

## Appendix: Token Estimation Guide

### **Quick Estimation Rules**

| Content Type | Tokens per Unit |
|--------------|-----------------|
| Simple sentence | ~15-25 tokens |
| Code line (Python) | ~8-15 tokens |
| Markdown heading | ~5-10 tokens |
| Bullet point | ~10-20 tokens |
| JSON object (small) | ~20-40 tokens |
| File path reference | ~5-10 tokens |
| Mermaid diagram line | ~10-20 tokens |

### **Example Calculations**

**Scope Document** (01-requirements):
```
Problem Statement: 5 sentences = ~100 tokens
Functional Reqs: 10 bullets = ~200 tokens
Non-Functional: 5 bullets = ~100 tokens
Acceptance Criteria: 8 bullets = ~160 tokens
Backlog: 15 stories × 20 tokens = ~300 tokens
Total: ~860 tokens
```

**API Design** (02-architecture):
```
Endpoint: 1 path + method + description = ~50 tokens
Request schema: 5 fields × 15 tokens = ~75 tokens
Response schema: 8 fields × 15 tokens = ~120 tokens
Error codes: 3 × 20 tokens = ~60 tokens
Total per endpoint: ~305 tokens
For 6 endpoints: ~1,830 tokens
```

**Code Stub** (03-scaffolding):
```
Class definition: ~50 tokens
Method signatures: 5 × 30 tokens = ~150 tokens
Docstrings: 5 × 40 tokens = ~200 tokens
TODO markers: 5 × 20 tokens = ~100 tokens
Total per module: ~500 tokens
For 10 modules: ~5,000 tokens
```

---

**Last Updated**: 2025-12-04
**Version**: 1.0.0
**Maintained By**: Development Automation Team
