---
description: Autonomous multi-agent development workflow with planning and build phases
tags: [development, planning, build, full-stack, code-review, autonomous, orchestration]
---

# /autonomous-dev-workflow — Collaborative Planning & Build

Execute comprehensive development tasks with two distinct phases: (1) **Parallel multi-agent planning**, (2) **Autonomous build** with real-time code-review validation.

> **Argument variants:**  
> - Planning: `--plan "<task>"` or `--plans "<task>"`  
> - Build: `--build "<task>"` or default when no switch is provided

---

## Command Modes

### Mode 1: Planning Phase
Parallel multi-agent planning session to architect and design the solution before implementation.

**Invocation**
```bash
/autonomous-dev-workflow --plan "Build user authentication system"
/autonomous-dev-workflow --plans "Create REST API for product catalog"
```

### Mode 2: Build Phase
Autonomous development with systematic real-time code review ensuring error-free, correctly configured code.

**Invocation**
```bash
/autonomous-dev-workflow --build "Build user authentication system"
/autonomous-dev-workflow "Create REST API for product catalog"  # Default mode
```

---

## Tech Stack Defaults (project-aware)

- **Frontend:** HTML, Tailwind CSS, Vanilla JavaScript  
- **Backend:** Flask 2.3 + Jinja2 templates, Flask-WTF forms  
- **Data:** MongoDB (mongoengine/motor/pymongo), Redis (cache/sessions)  
- **Auth:** bcrypt for hashing, JWT via PyJWT, optional Google OAuth (google-auth, requests-oauthlib)  
- **Ops:** python-dotenv, gunicorn, requests  
These defaults inform architecture, implementation, validation, and code-review gates in both modes. fileciteturn0file9

---

## MODE 1: AUTONOMOUS PLANNING PHASE

### Phase 1: Task Analysis & Context Loading

**Initial Setup**
1. Load project context from `.claude/context/`
2. Read `.claude/CLAUDE.md` for project standards
3. Analyze user-assigned task and requirements
4. Identify affected systems and technologies
5. Establish success criteria and deliverables

**Coordination Agent:** `full-stack-orchestration`

**Tasks**
- Parse user task requirements  
- Identify required technologies and frameworks  
- Determine which specialist agents to activate  
- Establish inter-agent collaboration protocol  
- Define planning deliverables

> Uses context orchestration, persistence, and restoration patterns. fileciteturn0file6 fileciteturn0file5 fileciteturn0file4

---

### Phase 2: Parallel Multi-Agent Planning

#### Backend Architecture Planning
**Agent:** `backend-development` → `backend-architect` (Opus)  
**Skills:** `api-design-principles`, `architecture-patterns`, `microservices-patterns`

**Planning Tasks**
- Analyze backend requirements from user task  
- Design API architecture (**Flask REST style**; Blueprints; or GraphQL if selected)  
- Plan endpoint structure and routes  
- Design request/response schemas  
- Plan authentication and authorization (JWT, session, OAuth)  
- Design error handling strategy  
- Plan validation and sanitization (Flask-WTF/WTForms, custom validators)  
- Document API contracts (OpenAPI generation pipeline)  
- Design service layer architecture  
- Plan integration points (MongoDB, Redis, external APIs)  
- Estimate backend complexity

**Deliverable:** Backend Architecture Plan
```markdown
# Backend Architecture Plan

## API Design
- Endpoints: [List with methods]
- Authentication: [JWT/OAuth2/session strategy]
- Authorization: [RBAC/ABAC approach]
- Validation: [Flask-WTF/WTForms/Marshmallow/Custom]

## Service Architecture
- Layers: [Blueprints, Services, Data Access]
- Patterns: [Factory, Adapter, Repository]

## Database Integration
- Collections/Schema changes needed: [Yes/No]
- ODM/Driver usage: [mongoengine/motor/pymongo strategy]

## Error Handling
- Exception hierarchy
- Error response format

## Estimated Complexity: [Low/Medium/High]
## Estimated Time: [X hours/days]
```

#### Frontend Architecture Planning
**Agent:** `full-stack-orchestration` → `frontend-developer` (Sonnet)

**Planning Tasks**
- Analyze frontend requirements  
- Design component hierarchy (HTML partials, JS modules)  
- Plan state management (vanilla JS module state; lightweight patterns)  
- Design routing and navigation (server-rendered routes, progressive enhancement)  
- Plan UI/UX patterns (Tailwind utility strategy, component library)  
- Design form validation strategy (HTML5 + JS + server)  
- Plan API integration (fetch/AJAX patterns)  
- Design error handling and user feedback  
- Plan responsive design approach  
- Identify reusable components  
- Estimate frontend complexity

**Deliverable:** Frontend Architecture Plan
```markdown
# Frontend Architecture Plan

## Component Structure
- Pages: [List]
- Components: [List with hierarchy]
- Shared components: [List]

## State Management
- Approach: [Module pattern / small store]
- Global state: [What's global]
- Local state: [What's local]

## API Integration
- API calls: [Where and how]
- Error handling: [Strategy]
- Loading states: [Strategy]

## Routing
- Routes: [List]
- Navigation: [Approach]

## Estimated Complexity: [Low/Medium/High]
## Estimated Time: [X hours/days]
```

#### Python Development Planning
**Agent:** `python-development` → `python-pro` (Sonnet)  
**Skills:** `async-python-patterns`, `python-testing-patterns`, `python-performance-optimization`, `python-packaging`

**Planning Tasks**
- Analyze Python-specific requirements  
- Plan module structure and organization  
- Design async usage (Flask async views if applicable)  
- Plan type hints approach  
- Design testing strategy (pytest)  
- Plan dependency management (requirements/constraints)  
- Performance optimization approach  
- Packaging structure (if applicable)  
- Estimate effort

**Deliverable:** Python Development Plan
```markdown
# Python Development Plan

## Module Structure
- Packages: [List]
- Modules: [List]
- File organization: [Structure]

## Async Strategy
- Async endpoints: [List]
- Sync vs Async: [Decision criteria]

## Type Hints
- Coverage target: [Percentage]
- Approach: [Strategy]

## Testing
- Unit tests: [Coverage target]
- Integration tests: [Strategy]
- Fixtures: [Approach]

## Dependencies
- New dependencies: [List]
- Virtual environment: [.venv setup]

## Estimated Complexity: [Low/Medium/High]
## Estimated Time: [X hours/days]
```

#### JavaScript/TypeScript Planning
**Agent:** `javascript-typescript` → `typescript-pro` (Sonnet)  
**Skills:** `typescript-advanced-types`, `javascript-testing-patterns`, `modern-javascript-patterns`

**Planning Tasks**
- Analyze JS/TS requirements  
- Plan TypeScript usage (optional) or JSDoc types  
- Design component patterns (vanilla modules)  
- Testing strategy (Vitest/Jest if used)  
- Modern features (ES modules, async/await)  
- Error handling and bundling (esbuild/rollup optional)  
- Performance optimizations  
- Estimate effort

**Deliverable:** JavaScript/TypeScript Development Plan
```markdown
# JavaScript/TypeScript Development Plan

## Type System
- Interface definitions: [List]
- Type usage: [Strategy]
- Generics: [Where applicable]

## Component Patterns
- Functional modules: [Approach]
- Utilities/hooks-like helpers: [Planned]

## Backend Patterns (if Node.js tools used)
- Middleware: [Planned]
- Error handling: [Strategy]

## Testing
- Jest/Vitest: [Choice]
- Coverage target: [Percentage]
- Test structure: [Organization]

## Modern Features
- ES6+ features: [Which to use]
- Async/await: [Usage pattern]

## Estimated Complexity: [Low/Medium/High]
## Estimated Time: [X hours/days]
```

#### API Scaffolding Planning
**Agent:** `api-scaffolding` → `flask-pro` (Sonnet)  
**Skills:** `blueprints`, `flask-templates`, `wtforms`, `jwt-auth`

**Planning Tasks**
- Design API scaffold structure (application factory, Blueprints)  
- Plan route organization  
- Plan schemas (pydantic optional, or Marshmallow/dataclasses)  
- Dependency setup (config, DI pattern if used)  
- Middleware/Before-request handlers  
- Database integration (MongoDB clients/ODM)  
- Authentication setup (JWT, OAuth via google-auth)  
- API docs generation approach (OpenAPI via doc tool)  
- Testing scaffold  
- Estimate effort

**Deliverable:** API Scaffolding Plan
```markdown
# API Scaffolding Plan

## Project Structure
- Directory layout: [Structure]
- Module organization: [Plan]

## Route Organization
- Blueprints: [Organization]
- Endpoint grouping: [Strategy]

## Models/Schemas
- Data models: [List]
- Request/response schemas: [Plan]

## Middleware
- AuthN/Z: [Middleware/Decorators]
- CORS: [Configuration]
- Logging: [Middleware]
- Rate limiting: [Approach]

## Database
- ODM/Driver: [mongoengine/motor/pymongo]
- Migrations: [Strategy for schema evolution]

## Documentation
- OpenAPI: [Generation pipeline]
- Examples: [Plan]

## Estimated Complexity: [Low/Medium/High]
## Estimated Time: [X hours/days]
```

#### LLM Application Planning (if applicable)
**Agent:** `llm-application-dev` → `ai-engineer` (Opus)  
**Skills:** `prompt-engineering-patterns`, `rag-implementation`, `llm-evaluation`  
> Prompt systems and safety leverage dedicated prompt engineering playbooks. fileciteturn0file8

**Deliverable:** LLM Application Plan
```markdown
# LLM Application Plan

## LLM Integration
- Provider: [OpenAI/Anthropic/etc]
- Models: [Which models]
- API approach: [Direct/LangChain/etc]

## Prompt Engineering
- Prompt templates: [Planned]
- Few-shot examples: [Strategy]
- Prompt optimization: [Approach]

## RAG (if applicable)
- Vector database: [Choice]
- Embedding strategy: [Approach]
- Retrieval strategy: [Plan]

## Context Management
- Context window: [Management]
- Memory: [Strategy]

## Evaluation
- Metrics: [Which to track]
- Testing: [Strategy]

## Cost Management
- Token optimization: [Strategy]
- Caching: [Approach]

## Estimated Complexity: [Low/Medium/High]
## Estimated Time: [X hours/days]
```

#### Code Review Strategy Planning
**Agent:** `code-review-ai` → `code-reviewer` (Opus)  
**Skills:** `code-review-excellence`  
> Uses multi-agent consolidated review with critical/important/minor findings. fileciteturn0file1

**Deliverable:** Code Review Strategy
```markdown
# Code Review Strategy

## Review Checkpoints
- After each module: [Yes/No]
- After each feature: [Yes/No]
- Continuous during development: [Yes]

## Quality Criteria
- Code standards: [List]
- Security checks: [List]
- Performance checks: [List]
- Test coverage: [Minimum %]

## Review Process
- Trigger: [When to review]
- Scope: [What to review]
- Feedback format: [How to provide]

## Validation Gates
- Block on critical issues: [Yes/No]
- Auto-fix minor issues: [Yes/No]

## Success Criteria
- Zero critical issues
- All tests passing
- Coverage ≥ [X%]
- Security validated
```

---

### Phase 3: Plan Integration & Synthesis
**Coordination Agent:** `full-stack-orchestration`

**Tasks**
- Collect all agent plans  
- Identify dependencies  
- Resolve conflicts and overlaps  
- Create integrated development plan  
- Establish build order and phases  
- Calculate total effort  
- Identify risks and mitigations  
- Produce comprehensive project plan

**Deliverable:** Integrated Development Plan
```markdown
# Integrated Development Plan

## Task Overview
**User Task:** [Original task description]
**Estimated Total Effort:** [X hours/days]
**Complexity:** [Low/Medium/High]
**Risk Level:** [Low/Medium/High]

## Technology Stack
- Backend: [Flask + Python]
- Frontend: [HTML + Tailwind + Vanilla JS]
- Database: [MongoDB]
- Cache/Session: [Redis]
- Testing: [pytest, JS test runner]

## Architecture Overview
[High-level architecture diagram description]

## Development Phases
### Phase 1: Foundation ([X hours])
- DB schema/collections setup
- API scaffolding (Flask app factory + Blueprints)
- Authentication setup (JWT/OAuth)
- Base component structure

### Phase 2: Core Implementation ([X hours])
- Backend endpoints
- Frontend components
- Business logic
- LLM integration (if applicable)

### Phase 3: Testing & Validation ([X hours])
- Unit tests
- Integration tests
- E2E tests
- Code review

### Phase 4: Polish & Documentation ([X hours])
- Documentation
- Error handling refinement
- Performance optimization
- Final review

## Dependencies & Execution Order
1. [First task] (no dependencies)
2. [Second task] (depends on: 1)
3. [Third task] (depends on: 1, 2)
...

## Risk Assessment
### High Risk Items
- [Item]: [Mitigation]

### Medium Risk Items
- [Item]: [Mitigation]

## Success Criteria
- [ ] All functionality implemented
- [ ] Tests passing (≥80% coverage)
- [ ] Code reviewed and approved
- [ ] Documentation complete
- [ ] Performance requirements met
- [ ] Security validated

## Next Steps
Ready to proceed to BUILD phase: [Yes/No]
Recommended adjustments: [If any]
```

### Phase 4: Plan Review & Approval
**Agent:** `code-reviewer` (Opus)  
- Review integrated plan, validate completeness, detect architectural issues, verify estimates, approve or request revisions.  
**Output:** GO/NO-GO decision for build phase

---

## MODE 2: AUTONOMOUS BUILD PHASE

### Phase 1: Build Preparation
**Initial Setup**
1. Load integrated development plan (or generate one if skipped)  
2. Set up development environment  
3. Initialize code review checkpoints  
4. Establish quality gates  
5. Configure real-time validation

**Coordination Agent:** `full-stack-orchestration`

**Tasks**
- Parse development plan  
- Activate required agents in sequence  
- Set up code review integration  
- Configure validation gates  
- Initialize progress tracking

---

### Phase 2: Foundation Layer Development

#### Database Setup (if required)
**Agent:** `backend-development` → `database-architect` (Opus)  
**Tasks**
- Create/update collections & indexes  
- Generate migration/seed scripts  
- Create data models (mongoengine/pymongo)  
- Configure connection pooling  
- Build data-access layer

**Real-Time Review Checkpoint:** `code-reviewer` (Opus)  
Validates schema, migration safety, model patterns, indexes, security (injection prevention).  
**Gate:** Must pass before proceeding

#### API Scaffolding
**Agent:** `api-scaffolding` → `flask-pro` (Sonnet)  
**Tasks**
- Generate project structure (app factory, Blueprints)  
- Set up routers/endpoints (scaffolds)  
- Configure middleware (CORS, logging)  
- Set up authentication framework (PyJWT, OAuth)  
- API documentation (OpenAPI)  
- Base schemas/serializers

**Review Checkpoint:** `code-reviewer` (Opus)  
Validates structure, configuration, security, organization, best practices.  
**Gate:** Must pass

---

### Phase 3: Backend Development
**Agents:** `python-pro` (Sonnet) + `flask-pro` (Sonnet)  
**Skills:** async patterns, testing, performance, API design, error handling

**Tasks**
- Implement endpoints & business logic  
- Validation and error handling  
- AuthN/Z  
- Logging & metrics  
- Caching/rate limiting

**Continuous Review:** `code-reviewer` (Opus)  
Frequency: After each endpoint/module

Validates code quality, security, performance, types, async correctness, validation, and tests.  
Auto-fix minor issues; block on critical.

**Process**
```
Developer Agent: Implements endpoint A
    ↓
Code Reviewer: Reviews endpoint A
    ↓
Issues? → Yes → Fix → Re-review
    ↓ No
Proceed to next endpoint
```

---

### Phase 4: Frontend Development (if applicable)
**Agent:** `frontend-developer` (Sonnet)

**Tasks**
- Build pages/components (HTML/Tailwind/JS modules)  
- State management (lightweight)  
- Routing/navigation  
- Forms with validation  
- API integration (fetch)  
- Error handling & loading states  
- Responsive design & a11y

**Continuous Review:** `code-reviewer` (Opus)

---

### Phase 5: LLM/AI Integration (if applicable)
**Agent:** `ai-engineer` (Opus)

**Tasks**
- LLM API integration  
- Prompt templates & engineering  
- RAG pipeline (if needed)  
- Context management & fallbacks  
- Response validation & cost optimization

**Review:** `code-reviewer` (Opus) — prompt quality/safety, error handling, cost, context, security.  
> Prompt systems derive from dedicated prompt engineering standards. fileciteturn0file8

---

### Phase 6: Testing Implementation
**Agent:** `test-automator` (Sonnet)

**Tasks**
- Unit, integration, E2E tests  
- Edge cases & fixtures  
- Test data management  
- Performance tests

**Continuous Review:** `code-reviewer` (Opus)  
Gate: All tests pass (≥80% coverage)

---

### Phase 7: Documentation
**Agent:** `docs-architect` (Opus)  
Generates API docs, architecture diagrams, user/developer guides, troubleshooting.  
> Documentation generation leverages the **Documentation Generator**. fileciteturn0file0

**Review:** `code-reviewer` (Opus)

---

### Phase 8: Final Validation & Quality Gates

#### Security Scan
**Agent:** `security-auditor` (Opus)  
- OWASP checks, authN/Z, input validation, secrets management

#### Performance Validation
**Agent:** `performance-engineer` (Opus)  
- Response times, resource usage, caching effectiveness

#### Final Code Review
**Agent:** `code-reviewer` (Opus)  
- Comprehensive validation and readiness

**Final Gate Criteria**
- ✓ Tests ≥ 80%  
- ✓ Zero critical security issues  
- ✓ Zero critical code quality issues  
- ✓ Performance targets met  
- ✓ Documentation complete  
- ✓ Review approved

---

### Phase 9: Build Report & Handoff
**Agent:** `docs-architect` (Opus)

**Generate Build Completion Report**
```markdown
# Build Completion Report

## Task Summary
**Original Task:** [User task]
**Status:** [Complete/Partial]
**Duration:** [Actual time]
**Estimated vs Actual:** [Comparison]

## Implementation Summary
### Backend
- Endpoints implemented: [Count]
- Models created: [Count]
- Tests: [Count] ([Coverage%])

### Frontend (if applicable)
- Components: [Count]
- Pages: [Count]
- Tests: [Count] ([Coverage%])

### AI/LLM (if applicable)
- Integrations: [Count]
- Prompts: [Count]

## Code Review Summary
**Total Reviews:** [Count]
**Issues Found:** [Count]
**Issues Fixed:** [Count]
**Critical Issues:** [Count - should be 0]

### Review Categories
- Security: [Pass/Fail]
- Performance: [Pass/Fail]
- Code Quality: [Pass/Fail]
- Testing: [Pass/Fail]
- Documentation: [Pass/Fail]

## Quality Metrics
- Test Coverage: [X%]
- Code Quality Score: [X/100]
- Security Score: [X/100]
- Performance Score: [X/100]

## Files Created/Modified
- New files: [Count]
- Modified files: [Count]
- Lines of code: [Count]

## Testing Results
- Unit tests: [Passing/Total]
- Integration tests: [Passing/Total]
- E2E tests: [Passing/Total]
- Total: [Passing/Total] ([Percentage%])

## Documentation
- API documentation: [Complete/Partial]
- Code documentation: [Complete/Partial]
- User guides: [Complete/Partial]

## Deployment Readiness
- [ ] All tests passing
- [ ] Security validated
- [ ] Performance acceptable
- [ ] Documentation complete
- [ ] Code reviewed and approved

**Status:** [Ready for Deployment / Needs Minor Fixes / Needs Major Fixes]

## Known Issues/Limitations
- [List]

## Next Steps
1. [Recommended actions]

## Handoff Checklist
- [ ] Code committed to repository
- [ ] All dependencies documented
- [ ] Environment variables documented
- [ ] Deployment instructions provided
- [ ] Monitoring setup recommended
```
---

## Real-Time Code Review Integration

### Review Trigger Points
During development:
1. After each module/component completion  
2. After each endpoint implementation  
3. After significant code blocks  
4. Before moving to next phase  
5. On demand

> Orchestrated via **Multi-Agent Review** consolidation. fileciteturn0file1

### Review Process Flow
```
Developer Agent: Writes code
    ↓
Automatic Trigger: Code completion detected
    ↓
Code Review Agent: Analyzes code
    ↓
Decision Tree:
    ├─ No Issues → Continue
    ├─ Minor → Auto-fix → Continue
    ├─ Medium → Feedback → Fix → Re-review
    └─ Critical → Block → Fix → Re-review
```

### Review Criteria

**Security**
- No injection vulnerabilities  
- Input validation  
- Secure authN/Z  
- No secrets in code  
- Safe error handling

**Code Quality**
- Project standards  
- Naming & structure  
- No duplication  
- Reasonable complexity  
- Robust error handling  
- Type safety

**Performance**
- Efficient algorithms  
- Proper async usage  
- No N+1 queries  
- Appropriate caching  
- Resource management

**Testing**
- Adequate tests  
- Edge cases  
- Proper mocks/fixtures  
- Passing CI

### Review Feedback Format
```markdown
## Code Review: [Module/Component Name]

### Summary
Overall assessment: [Approved/Needs Revision/Blocked]

### Issues Found
#### Critical (Must Fix)
- [Issue] in `file.py:line`
  - Problem: [What's wrong]
  - Fix: [How to fix]
  - Security/Performance/Quality concern

#### Medium (Should Fix)
- [Issue] in `file.py:line`
  - Suggestion: [How to improve]

#### Minor (Consider)
- [Issue] in `file.py:line`
  - Note: [Optional improvement]

### Strengths
- [What was done well]

### Action Required
- [Specific actions needed before proceeding]
```

---

## Execution Protocol

**Token Budget Management**
- Use `.venv` for Python  
- Respect ignored directories  
- Efficient context loading  
- Targeted file operations  
- Progressive agent activation  
- Maintain CLAUDE.md compliance

**Autonomy Requirements**
- **Planning:** Fully autonomous parallel planning  
- **Build:** Autonomous development with mandatory review gates  
- Agents self-coordinate; human approves major decisions

**Quality Gates**
- Planning: Integrated plan delivered  
- Build: Continuous review validation  
- Final: All quality criteria met

**Safety Protocols**
- Code review blocks critical issues  
- Tests must pass to progress  
- Security validation required  
- Rollback capability maintained  
- Git commits after each validated module

---


> See **Appendix** file for Deliverables, Success Criteria, Usage Examples, Model Orchestration, Optimization & Review, Invocation Summary, Notes, and File References.
