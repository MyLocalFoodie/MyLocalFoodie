---
description: End-to-end full-stack feature development with autonomous multi-agent orchestration
tags: [feature-development, full-stack, orchestration, autonomous, testing, security]
---

# Full-Stack Feature Development - Complete Implementation Pipeline

Execute comprehensive feature development from database design through production deployment using autonomous multi-agent orchestration.

## Phase 1: Context & Requirements Analysis

**Initial Setup:**
1. Load project context from `.claude/context/` (latest project-context files)
2. Read feature requirements and specifications
3. Identify affected systems and integration points
4. Establish success criteria and acceptance tests

## Phase 2: Architecture & Design

**Agent Orchestration:**

### Database Architecture
**Agent:** `database-architect` (Opus)
**Skills:** N/A
**Tasks:**
- Analyze existing schema and identify required changes
- Design new tables, relationships, and indexes
- Plan migration strategy (additive, non-breaking)
- Define data validation rules and constraints
- Document schema changes with ERD diagrams

### Backend API Design
**Agent:** `backend-architect` (Opus)
**Skills:** `api-design-principles`, `architecture-patterns`, `microservices-patterns`
**Tasks:**
- Design RESTful/GraphQL API endpoints
- Define request/response schemas
- Plan authentication and authorization requirements
- Design error handling and validation strategies
- Document API contracts and integration points

### Frontend Architecture
**Agent:** `frontend-developer` (Sonnet)
**Skills:** N/A
**Tasks:**
- Design component hierarchy and state management
- Plan routing and navigation flows
- Define UI/UX patterns and interactions
- Identify reusable components and shared logic
- Document component interfaces and props

## Phase 3: Implementation

**Execution Order:** Database → Backend → Frontend (sequential with validation gates)

### Database Implementation
**Agent:** `sql-pro` (Sonnet)
**Skills:** `sql-optimization-patterns`
**Tasks:**
- Generate migration scripts (up/down)
- Implement database functions and stored procedures
- Create indexes for query optimization
- Add constraints and triggers as needed
- Validate migration scripts for syntax and logic

### Backend Implementation
**Agents:** Language-specific based on stack detection
- **Python:** `python-pro` (Sonnet) + `fastapi-pro` (Sonnet) or `django-pro` (Sonnet)
- **JavaScript/TypeScript:** `typescript-pro` (Sonnet)
- **Other:** Auto-detect and deploy appropriate agent

**Skills:**
- Python: `async-python-patterns`, `python-testing-patterns`
- JavaScript: `typescript-advanced-types`, `nodejs-backend-patterns`
- Auth: `auth-implementation-patterns`
- Error Handling: `error-handling-patterns`

**Tasks:**
- Implement API endpoints following design specifications
- Add business logic and data validation
- Implement authentication and authorization
- Add comprehensive error handling and logging
- Implement rate limiting and request validation
- Add caching where appropriate

### Frontend Implementation
**Agents:** Based on framework detection
- **React:** `frontend-developer` (Sonnet)
- **Mobile:** `mobile-developer` (Sonnet) or `flutter-expert` (Sonnet)

**Skills:** `modern-javascript-patterns`

**Tasks:**
- Implement components following design specifications
- Add state management (Context/Redux/Zustand)
- Implement API integration with error handling
- Add form validation and user feedback
- Implement responsive design and accessibility
- Add loading states and optimistic updates

## Phase 4: Testing & Quality Assurance

**Parallel Agent Execution:**

### Automated Testing
**Agent:** `test-automator` (Sonnet)
**Skills:** `python-testing-patterns`, `javascript-testing-patterns`, `e2e-testing-patterns`
**Tasks:**
- Generate unit tests for all new functions/methods
- Create integration tests for API endpoints
- Implement E2E tests for critical user workflows
- Add edge case and error scenario tests
- Ensure minimum 80% code coverage

### Security Audit
**Agent:** `security-auditor` (Opus)
**Skills:** N/A
**Tasks:**
- Scan for OWASP Top 10 vulnerabilities
- Validate authentication and authorization logic
- Check for SQL injection, XSS, CSRF vulnerabilities
- Review input validation and sanitization
- Verify secrets management and credential handling
- Check for security misconfigurations

### Code Quality Review
**Agent:** `code-reviewer` (Opus)
**Skills:** `code-review-excellence`
**Tasks:**
- Review code structure and organization
- Check adherence to SOLID principles
- Validate error handling consistency
- Identify code duplication and tech debt
- Review naming conventions and documentation
- Assess maintainability and readability

## Phase 5: Documentation

**Agent:** `docs-architect` (Opus)
**Tasks:**
- Generate API documentation (OpenAPI/Swagger)
- Document database schema changes
- Create component documentation
- Write integration guides for other developers
- Document configuration requirements
- Add inline code comments for complex logic

## Phase 6: Deployment Preparation

**Parallel Agent Execution:**

### CI/CD Pipeline Setup
**Agent:** `deployment-engineer` (Sonnet)
**Skills:** `deployment-pipeline-design`, `github-actions-templates`, `secrets-management`
**Tasks:**
- Configure CI/CD pipelines (GitHub Actions/GitLab CI)
- Add automated testing in pipeline
- Configure deployment stages (dev/staging/prod)
- Set up automated rollback mechanisms
- Configure environment-specific variables
- Add deployment health checks

### Observability & Monitoring
**Agent:** `observability-engineer` (Opus)
**Skills:** `prometheus-configuration`, `grafana-dashboards`, `distributed-tracing`, `slo-implementation`
**Tasks:**
- Add logging with structured format
- Implement metrics collection (Prometheus/StatsD)
- Add distributed tracing (if applicable)
- Configure error tracking (Sentry/Rollbar)
- Set up alerts for critical failures
- Define SLOs and error budgets
- Create monitoring dashboards

## Phase 7: Validation & Final Review

**Sequential Execution:**

1. **Run all tests** - Ensure 100% passing
2. **Security scan** - Verify no critical vulnerabilities
3. **Performance baseline** - Establish performance metrics
4. **Documentation review** - Verify completeness
5. **Integration testing** - Test with existing systems
6. **Rollback plan** - Document rollback procedures

## Execution Protocol

**Token Budget Management:**
- Use `.venv` for all Python operations
- Respect ignored directories (`.venv`, `__pycache__`)
- Target specific files with line ranges for efficient reading
- Use grep/glob for code discovery
- Maintain context efficiency per CLAUDE.md requirements

**Autonomy Requirements:**
- All agents operate independently within their domains
- Agents use available tools and skills without explicit instruction
- Cross-agent communication through shared context
- Automated decision-making for standard patterns
- Human intervention only for ambiguous requirements

**Quality Gates:**
- Each phase completes before next phase starts
- Validation checks between phases
- Rollback to previous phase if validation fails
- Continuous integration of feedback

**Error Handling:**
- Graceful degradation if agent unavailable
- Fallback to general-purpose agents if specialist unavailable
- Clear error messages with resolution steps
- Automatic retry with exponential backoff

## Deliverables

**Mandatory Outputs:**

1. **Implementation Files**
   - Database migration scripts in appropriate directory
   - Backend code with full implementation
   - Frontend components with styling
   - Test files with comprehensive coverage

2. **Documentation** (Single consolidated file)
   - Location: `.claude/summaries/`
   - Naming: `YYYY-MM-DD_HH-MM_session-NNN.md`
   - Contents:
     - Feature overview and requirements
     - Architecture decisions and rationale
     - Implementation notes and gotchas
     - Testing strategy and coverage
     - Deployment instructions
     - Rollback procedures

3. **Context Updates** (Mandatory per CLAUDE.md)
   - Update project-context.md and project-context.json in `.claude/context/`
   - Save session-context files to `.claude/context/sessions/completed/`

## Success Criteria

**Feature is considered complete when:**
- ✓ All database migrations execute successfully
- ✓ All API endpoints implemented and tested
- ✓ All frontend components render correctly
- ✓ Test coverage ≥ 80%
- ✓ No critical security vulnerabilities
- ✓ Code review approved
- ✓ Documentation complete
- ✓ CI/CD pipeline configured and passing
- ✓ Monitoring and alerting configured
- ✓ Context saved per CLAUDE.md requirements

## Usage Examples

```bash
# Basic invocation
/full-stack-feature

# With specific feature description
/full-stack-feature "User profile management with avatar upload and bio editing"

# Natural language alternative
"Implement user profile feature with avatar upload functionality"
```

## Model Orchestration Pattern

```
Phase 1-2 (Design): Opus agents (database-architect, backend-architect)
Phase 3 (Implementation): Sonnet agents (language-specific pros)
Phase 4 (Testing/QA): Mixed (test-automator: Sonnet, security-auditor: Opus, code-reviewer: Opus)
Phase 5 (Docs): Opus (docs-architect)
Phase 6 (Deployment): Mixed (deployment-engineer: Sonnet, observability-engineer: Opus)
```

**Rationale:** Complex architectural decisions use Opus, implementation and automation use Sonnet for speed and efficiency.

---

**Invocation:** `/full-stack-feature [feature description]`

**Estimated Completion:** 15-45 minutes depending on feature complexity

**Token Budget:** Optimized with progressive agent activation and targeted file operations
