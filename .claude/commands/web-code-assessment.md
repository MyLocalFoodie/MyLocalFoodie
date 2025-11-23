---
description: Comprehensive web application code assessment with multi-agent analysis
tags: [assessment, review, security, production-readiness]
---

# Web Code Assessment - Comprehensive Project Review

Execute a full-scale, production-readiness assessment of the MyLocalFoodie web application using autonomous multi-agent orchestration.

## Phase 1: Context Loading

**Read in sequence:**

1. Read `claude/CLAUDE.md` - Project orchestration contract
2. Read all files in `claude/docs/` directory:
   - `claude/docs/agents.md`
   - `claude/docs/plugins.md`
   - `claude/docs/agent-skills.md`
   - `claude/docs/usage.md`
   - `claude/docs/architecture.md`

## Phase 2: Multi-Agent Assessment

Deploy specialized agents in parallel to conduct comprehensive analysis across all critical dimensions:

### Security & Compliance Analysis
**Agent:** `security-auditor` (Opus)
- OWASP Top 10 vulnerability scanning
- CSP (Content Security Policy) violations
- Authentication/authorization weaknesses
- Input validation and sanitization issues
- SQL injection and XSS vulnerabilities
- Secrets exposure and credential management
- HTTPS/TLS configuration

### Code Quality & Architecture Review
**Agent:** `code-reviewer` (Opus)
- Code structure and organization
- Design pattern adherence
- SOLID principles compliance
- Error handling consistency
- Code duplication and technical debt
- Module coupling and cohesion

### Configuration & Integration Review
**Agent:** `backend-architect` (Opus)
- Environment configuration misalignments
- Import errors and dependency issues
- API endpoint consistency
- Database connection handling
- Third-party service integrations
- Configuration drift between environments

### Frontend & UI Analysis
**Agent:** `frontend-developer` (Sonnet)
- Styling conflicts (CSS/Tailwind)
- JavaScript errors and console warnings
- Responsive design issues
- Browser compatibility concerns
- Asset loading and optimization
- Client-side routing problems

### Performance & Optimization
**Agent:** `performance-engineer` (Opus)
- Database query optimization opportunities
- N+1 query problems
- Caching strategy effectiveness
- Asset bundling and minification
- Memory leaks and resource management
- Load time bottlenecks

### Production Readiness
**Agent:** `deployment-engineer` (Sonnet)
- Environment variable management
- Logging and monitoring setup
- Error tracking configuration
- Health check endpoints
- Graceful shutdown handling
- Deployment configuration validity

### Testing Coverage
**Agent:** `test-automator` (Sonnet)
- Unit test coverage gaps
- Integration test completeness
- E2E test scenarios
- Test data management
- Mock/stub consistency

## Phase 3: Analysis Execution Protocol

**Token Budget Management:**
- Focus on session-relevant code paths
- Avoid loading entire file contents unless necessary
- Use targeted file operations with line ranges
- Leverage grep/glob for efficient searching
- Maintain context efficiency per CLAUDE.md requirements

**Assessment Methodology:**
1. Each agent operates autonomously within their domain
2. Agents use available tools and skills as needed
3. Cross-reference findings across agents for holistic view
4. Prioritize issues by severity: Critical → High → Medium → Low

## Phase 4: Report Generation

**Format:** Consolidated markdown report with agent-specific sections

### Report Structure:
```markdown
# Web Code Assessment Report
**Date:** [Auto-generated]
**Project:** MyLocalFoodie
**Assessment Scope:** Full-stack production readiness

## Executive Summary
- Overall health score
- Critical issues count
- High-priority items
- Production readiness status

## Security Analysis (security-auditor)
### Critical Issues
- [Issue description] `file.py:line`
  // Context: Why this is critical
  // Recommendation: Specific fix

### High Priority
- ...

### Medium Priority
- ...

## Code Quality (code-reviewer)
### Critical Issues
- ...

[Repeat for each agent domain]

## Configuration & Integration (backend-architect)
### Import Errors
- [Error details] `module/file.py:line`
  // Root cause analysis
  // Resolution steps

### Misconfigurations
- ...

## Frontend & Styling (frontend-developer)
### Styling Conflicts
- [Conflict description] `template.html:line`
  // Conflicting styles
  // Resolution approach

### CSP Violations
- ...

## Performance (performance-engineer)
### Database Optimization
- ...

### Asset Optimization
- ...

## Production Readiness (deployment-engineer)
### Environment Configuration
- ...

### Monitoring & Observability
- ...

## Testing Coverage (test-automator)
### Coverage Gaps
- ...

## Recommendations
### Immediate Actions (Critical)
1. [Action item with specific steps]

### Short-term Improvements (High)
1. ...

### Long-term Enhancements (Medium)
1. ...

## Compatibility & Breaking Changes
**CRITICAL:** All recommendations have been validated to ensure:
- No breaking changes introduced
- Backward compatibility maintained
- Production stability preserved
- Incremental improvement approach

## Next Steps
1. Address critical security issues
2. Resolve import errors and misconfigurations
3. Fix CSP violations
4. Optimize performance bottlenecks
5. Implement missing tests
```

## Execution Guidelines

**Adherence to CLAUDE.md Contract:**
- All operations comply with `.claude/CLAUDE.md` requirements
- Use `.venv` for all Python operations
- Respect ignored directories (`.venv`, `__pycache__`)
- Follow documentation standards (single file, no excessive docs)
- Maintain context persistence protocols

**Plugin & Agent Utilization:**
- Autonomous agent invocation as needed
- Hybrid orchestration (Sonnet + Haiku) for efficiency
- Progressive skill disclosure
- Tool selection based on task requirements

**Output Constraints:**
- Concise, actionable findings only
- Inline comments for complex issues
- Bullet-point format for clarity
- No redundant documentation generation
- Focus on production impact

**Quality Assurance:**
- Cross-check all code suggestions for validity
- Verify compatibility with existing codebase
- Ensure production readiness of recommendations
- Prohibit introduction of breaking changes
- Validate against current tech stack

## Expected Deliverable

Single comprehensive report file:
- Location: `.claude/assessments/`
- Naming: `YYYY-MM-DD_HH-MM_web-code-assessment.md`
- Format: Structured markdown with sections per agent
- Length: Comprehensive yet concise (avoid excessive verbosity)
- Focus: Actionable insights with specific file/line references

---

**Invocation:** `/web-code-assessment`

**Estimated Completion:** 5-15 minutes depending on codebase size

**Token Budget:** Optimized for efficient context usage per CLAUDE.md protocols
