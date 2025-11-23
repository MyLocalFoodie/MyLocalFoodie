---
description: Production deployment readiness validation with comprehensive pre-deployment checks
tags: [deployment, production, validation, readiness, ci-cd, autonomous]
---

# Production Deployment - Comprehensive Deployment Readiness Validation

Execute complete pre-deployment validation ensuring production readiness with automated checks and autonomous verification.

## Phase 1: Pre-Deployment Context Loading

**Initial Setup:**
1. Load project context from `.claude/context/`
2. Identify deployment target (staging/production)
3. Review recent changes and features
4. Check deployment history and previous issues
5. Establish rollback procedures

## Phase 2: Code Quality & Testing Validation

**Sequential Agent Execution:**

### Code Review & Quality Check
**Agent:** `code-reviewer` (Opus)
**Skills:** `code-review-excellence`
**Tasks:**
- Review code changes since last deployment
- Validate code structure and organization
- Check adherence to coding standards
- Identify potential bugs or logic errors
- Review error handling completeness
- Validate logging implementation
- Check for TODOs or FIXMEs in production code
- Verify no debug code or console.logs
- Validate code documentation

### Test Coverage Validation
**Agent:** `test-automator` (Sonnet)
**Skills:** `python-testing-patterns`, `javascript-testing-patterns`, `e2e-testing-patterns`
**Tasks:**
- Verify all tests passing (unit, integration, E2E)
- Check test coverage ≥ 80% for critical paths
- Run regression test suite
- Validate E2E tests for critical user flows
- Check for flaky tests
- Run performance tests
- Verify test data consistency
- Validate mock/stub implementations

### Security Pre-Deployment Scan
**Agent:** `security-auditor` (Opus)
**Tasks:**
- Run SAST (Static Application Security Testing)
- Check for new vulnerabilities since last deployment
- Verify no secrets or credentials in code
- Validate authentication/authorization changes
- Run dependency vulnerability scan
- Check security headers configuration
- Verify HTTPS enforcement
- Validate CORS configuration
- Check CSP implementation
- Review new third-party dependencies

## Phase 3: Configuration & Environment Validation

**Parallel Agent Execution:**

### Environment Configuration Check
**Agent:** `deployment-engineer` (Sonnet)
**Skills:** `deployment-pipeline-design`, `secrets-management`
**Tasks:**
- Verify environment variables defined for production
- Validate secret management setup
- Check database connection strings
- Verify API keys and tokens (present, not expired)
- Validate third-party service configurations
- Check email/SMS service configuration
- Verify payment gateway configuration
- Validate CDN configuration
- Check logging and monitoring endpoints
- Verify feature flags configuration

### Infrastructure Validation
**Agent:** `cloud-architect` (Opus)
**Skills:** `terraform-module-library`, `multi-cloud-architecture`
**Tasks:**
- Verify infrastructure state matches expectations
- Check resource provisioning (compute, storage, network)
- Validate auto-scaling configuration
- Check load balancer health and configuration
- Verify database instance specifications
- Validate backup and disaster recovery setup
- Check network security groups and firewall rules
- Verify DNS configuration
- Validate SSL/TLS certificates (not expired, correct domains)
- Check CDN and edge locations

### Database Readiness Check
**Agent:** `database-admin` (Sonnet)
**Skills:** `sql-optimization-patterns`
**Tasks:**
- Verify database migrations ready to run
- Check migration scripts for syntax errors
- Validate rollback procedures for migrations
- Check database backups current and verified
- Validate database connection pool settings
- Check database resource utilization
- Verify replication lag (if applicable)
- Check database indexes exist for new queries
- Validate database user permissions
- Review query performance impact

## Phase 4: Deployment Pipeline Validation

**Agent:** `deployment-engineer` (Sonnet)
**Skills:** `deployment-pipeline-design`, `github-actions-templates`, `gitlab-ci-patterns`
**Tasks:**
- Verify CI/CD pipeline configuration
- Check build process successful
- Validate artifact generation
- Verify deployment scripts tested
- Check deployment order (database → backend → frontend)
- Validate health check endpoints operational
- Check graceful shutdown implementation
- Verify zero-downtime deployment strategy
- Validate rollback automation
- Check deployment approval gates
- Verify canary/blue-green deployment config (if applicable)

## Phase 5: Monitoring & Observability Validation

**Agent:** `observability-engineer` (Opus)
**Skills:** `prometheus-configuration`, `grafana-dashboards`, `distributed-tracing`, `slo-implementation`
**Tasks:**
- Verify monitoring stack operational
- Check all critical metrics being collected
- Validate dashboards showing correct data
- Verify alert rules configured correctly
- Check alert routing (email, Slack, PagerDuty)
- Validate log aggregation working
- Check error tracking configured (Sentry, Rollbar)
- Verify distributed tracing operational (if applicable)
- Validate SLO monitoring active
- Check incident response runbooks current
- Verify on-call rotation configured

## Phase 6: Performance & Load Testing

**Agent:** `performance-engineer` (Opus)
**Skills:** N/A
**Tasks:**
- Run load tests matching expected production traffic
- Test with 2x expected peak traffic
- Verify response times within SLOs
- Check resource utilization under load
- Validate auto-scaling triggers correctly
- Test failover and redundancy
- Check database performance under load
- Verify caching effective under load
- Test rate limiting and throttling
- Validate connection pool sizing

## Phase 7: Integration & Dependency Validation

**Agent:** `backend-architect` (Opus)
**Skills:** `api-design-principles`, `microservices-patterns`
**Tasks:**
- Verify all external API integrations functional
- Check third-party service health
- Validate API versioning compatibility
- Check backward compatibility maintained
- Verify message queue connectivity (if applicable)
- Check webhook configurations
- Validate external service timeouts configured
- Check circuit breaker patterns implemented
- Verify retry logic for external calls
- Check fallback mechanisms operational

## Phase 8: Data Validation & Migration Dry Run

**Agent:** `database-architect` (Opus)
**Skills:** `sql-optimization-patterns`
**Tasks:**
- Run migration dry run on staging
- Verify data integrity after migration
- Check migration duration acceptable
- Validate rollback procedure works
- Check for data loss scenarios
- Verify backup taken before migration
- Test database restore procedure
- Validate data migration scripts
- Check for locking issues during migration
- Verify migration monitoring in place

## Phase 9: Compliance & Legal Validation

**Agent:** `legal-advisor` (Opus)
**Tasks:**
- Verify privacy policy updated (if needed)
- Check terms of service current
- Validate GDPR compliance (if applicable)
- Check data retention policies enforced
- Verify user consent mechanisms
- Check accessibility compliance (WCAG)
- Validate cookie policy
- Check data processing agreements current
- Verify regulatory compliance (industry-specific)

## Phase 10: Documentation & Communication

**Parallel Agent Execution:**

### Technical Documentation
**Agent:** `docs-architect` (Opus)
**Tasks:**
- Update API documentation
- Document configuration changes
- Update deployment runbook
- Document rollback procedures
- Update troubleshooting guide
- Document new features for ops team
- Update monitoring playbooks
- Document incident response procedures

### Stakeholder Communication
**Agent:** `docs-architect` (Opus)
**Tasks:**
- Prepare deployment announcement
- Document user-facing changes
- Prepare support team briefing
- Create change log entry
- Document known issues or limitations
- Prepare rollback communication plan

## Phase 11: Pre-Deployment Checklist

**Automated Validation:**

### Critical Checks (Must Pass)
- [ ] All tests passing (unit, integration, E2E)
- [ ] Test coverage ≥ 80% for critical paths
- [ ] Zero critical security vulnerabilities
- [ ] All environment variables configured
- [ ] Database migrations validated
- [ ] Monitoring and alerting operational
- [ ] Load tests passing at 2x traffic
- [ ] Rollback procedure documented and tested
- [ ] On-call rotation configured
- [ ] Deployment window scheduled
- [ ] Stakeholders notified
- [ ] Backup completed and verified

### High-Priority Checks (Should Pass)
- [ ] Code review approved
- [ ] API documentation updated
- [ ] SSL/TLS certificates valid
- [ ] CDN configured correctly
- [ ] Performance budgets met
- [ ] Accessibility compliance validated
- [ ] Third-party services healthy
- [ ] Feature flags configured
- [ ] Canary deployment plan ready

### Pre-Deployment Smoke Tests
- [ ] Health check endpoint responds
- [ ] Database connectivity verified
- [ ] External API integrations working
- [ ] Authentication/authorization functional
- [ ] Critical user flows working
- [ ] Static assets loading
- [ ] CDN serving content

## Phase 12: Deployment Execution Plan

**Agent:** `deployment-engineer` (Sonnet)
**Tasks:**
- Document deployment steps in order
- Define deployment windows and timing
- Assign roles and responsibilities
- Document communication plan
- Define success criteria
- Document abort criteria
- Plan deployment monitoring
- Schedule post-deployment validation
- Define rollback triggers

## Execution Protocol

**Token Budget Management:**
- Use `.venv` for all Python operations
- Respect ignored directories
- Target specific areas for validation
- Use efficient file operations
- Maintain context efficiency per CLAUDE.md

**Autonomy Requirements:**
- Agents autonomously validate their domains
- Automated pass/fail determination
- Self-directed validation execution
- Autonomous remediation of fixable issues
- Human intervention for deployment decision and unfixable blockers

**Quality Gates:**
- All critical checks must pass
- High-priority checks should pass or have documented mitigation
- Any failures clearly reported with remediation steps
- Deployment readiness score calculated

**Safety Protocols:**
- Zero-tolerance for critical security vulnerabilities
- Mandatory rollback plan before deployment
- Monitoring verification before deployment
- Backup verification before database changes

## Deliverables

**Mandatory Outputs:**

1. **Deployment Readiness Report** (Single consolidated file)
   - Location: `.claude/assessments/`
   - Naming: `YYYY-MM-DD_HH-MM_deployment-readiness-report.md`
   - Contents:
     - Executive summary (GO/NO-GO decision)
     - Deployment readiness score
     - Critical checks status
     - High-priority checks status
     - Validation results by category
     - Identified risks and mitigations
     - Deployment execution plan
     - Rollback procedures
     - Post-deployment monitoring plan
     - Issues found and remediation status

2. **Pre-Deployment Checklist**
   - All validation checks with status
   - Remaining issues and mitigation plans
   - Deployment decision recommendation

3. **Deployment Plan**
   - Step-by-step deployment procedures
   - Rollback procedures
   - Communication plan
   - Monitoring checklist

4. **Context Updates** (Mandatory per CLAUDE.md)
   - Update project-context.md and project-context.json
   - Save session-context to `.claude/context/sessions/completed/`

## Success Criteria

**Deployment is ready when:**
- ✓ All critical checks passing
- ✓ All tests passing with ≥ 80% coverage
- ✓ Zero critical security vulnerabilities
- ✓ Monitoring and alerting operational
- ✓ Load tests passing
- ✓ Rollback procedures tested
- ✓ Documentation complete
- ✓ Stakeholders notified
- ✓ On-call rotation active
- ✓ Context saved per CLAUDE.md

**Deployment should be delayed if:**
- ✗ Critical checks failing
- ✗ Critical security vulnerabilities present
- ✗ Rollback procedure not validated
- ✗ Monitoring not operational
- ✗ Load tests failing

## Usage Examples

```bash
# Basic invocation
/production-deployment

# With specific environment
/production-deployment --env production

# With specific focus
/production-deployment --focus security

# Natural language alternative
"Validate production deployment readiness and generate checklist"
```

## Model Orchestration Pattern

```
Phase 1-2 (Code & Testing): Opus (code-reviewer) + Sonnet (test-automator) + Opus (security-auditor)
Phase 3 (Configuration): Sonnet (deployment-engineer) + Opus (cloud-architect) + Sonnet (database-admin)
Phase 4-5 (Pipeline & Monitoring): Sonnet (deployment-engineer) + Opus (observability-engineer)
Phase 6 (Performance): Opus (performance-engineer)
Phase 7-8 (Integration & Data): Opus (backend-architect, database-architect)
Phase 9 (Compliance): Opus (legal-advisor)
Phase 10 (Documentation): Opus (docs-architect)
Phase 11-12 (Checklist & Plan): Sonnet (deployment-engineer)
```

**Rationale:** Critical validation and architecture decisions use Opus for depth, while execution and automation use Sonnet for efficiency.

---

**Invocation:** `/production-deployment [--env ENV] [--focus AREA]`

**Estimated Completion:** 20-40 minutes depending on validation scope

**Token Budget:** Optimized with targeted validation and parallel agent execution
