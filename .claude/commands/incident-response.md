---
description: Rapid production incident triage, diagnosis, resolution, and post-mortem with automated recovery
tags: [incident, production, emergency, triage, debugging, post-mortem, autonomous]
---

# Incident Response - Rapid Production Emergency Management

Execute rapid incident response from triage through resolution and post-mortem with autonomous multi-agent coordination.

## Phase 1: Incident Triage & Initial Assessment

**Immediate Actions:**
1. Load project context from `.claude/context/`
2. Gather incident details (symptoms, time started, affected systems)
3. Assess incident severity and impact
4. Establish incident timeline
5. Identify affected users/systems

### Incident Classification
**Agent:** `incident-responder` (Opus)
**Tasks:**
- Classify incident severity (P0/P1/P2/P3/P4)
  - **P0:** Complete system outage, data loss
  - **P1:** Major functionality down, significant user impact
  - **P2:** Partial functionality degraded
  - **P3:** Minor issue, limited impact
  - **P4:** Cosmetic issue, no user impact

- Assess incident scope
  - Affected services and components
  - Number of affected users
  - Geographic impact
  - Duration and trend (worsening/stable/improving)

- Identify incident type
  - Service outage/degradation
  - Data integrity issue
  - Security breach
  - Performance degradation
  - Third-party service failure

- Establish communication channels
- Notify stakeholders based on severity
- Document incident start time and symptoms

## Phase 2: Monitoring & Observability Analysis

**Parallel Agent Execution:**

### Metrics Analysis
**Agent:** `observability-engineer` (Opus)
**Skills:** `prometheus-configuration`, `grafana-dashboards`, `distributed-tracing`
**Tasks:**
- Review real-time monitoring dashboards
- Analyze error rate spikes
- Check response time degradation
- Review resource utilization (CPU, memory, disk, network)
- Analyze traffic patterns
- Check database connection pool
- Review queue depths (if applicable)
- Analyze cache hit rates
- Check third-party service health
- Identify metric anomalies

### Log Analysis
**Agent:** `error-detective` (Sonnet)
**Tasks:**
- Aggregate recent error logs
- Identify error patterns and frequency
- Analyze stack traces
- Check for new error types
- Review application logs for clues
- Analyze access logs for anomalies
- Check for security-related log entries
- Identify log correlation across services
- Search for deployment-related messages

### Distributed Tracing Analysis
**Agent:** `observability-engineer` (Opus)
**Skills:** `distributed-tracing`
**Tasks:**
- Analyze recent traces for failing requests
- Identify latency bottlenecks
- Trace request flow across services
- Identify failing service calls
- Check database query traces
- Analyze external API call traces
- Identify timeout patterns
- Visualize error propagation

## Phase 3: Root Cause Analysis

**Sequential Agent Execution:**

### System Health Check
**Agent:** `devops-troubleshooter` (Sonnet)
**Tasks:**
- Check service health endpoints
- Verify database connectivity
- Check cache service health (Redis, Memcached)
- Verify message queue health (if applicable)
- Check external API availability
- Review load balancer health
- Verify DNS resolution
- Check SSL certificate validity
- Review container/pod health (if K8s)
- Check auto-scaling behavior

### Code Analysis
**Agent:** `debugger` (Sonnet)
**Skills:** `debugging-strategies`, `error-handling-patterns`
**Tasks:**
- Identify recent code deployments
- Review recent pull requests merged
- Analyze code changes in suspected areas
- Check for logic errors in new code
- Review error handling in affected paths
- Identify race conditions or concurrency issues
- Check for resource leaks
- Review configuration changes
- Analyze dependency updates

### Database Analysis
**Agent:** `database-optimizer` (Sonnet)
**Skills:** `sql-optimization-patterns`
**Tasks:**
- Check database connectivity
- Review slow query log
- Analyze active queries
- Check for long-running transactions
- Review table locks
- Check replication lag
- Analyze connection pool usage
- Review database resource usage
- Check for deadlocks
- Verify backup integrity (if restoration needed)

### Infrastructure Analysis
**Agent:** `network-engineer` (Sonnet)
**Tasks:**
- Check network connectivity
- Review firewall rules
- Analyze network latency
- Check DNS resolution
- Review load balancer configuration
- Analyze traffic routing
- Check for DDoS patterns
- Review cloud service status
- Check resource quotas and limits

## Phase 4: Immediate Mitigation

**Agent-Based Autonomous Actions:**

### Emergency Fixes
**Agent:** `incident-responder` (Opus)
**Coordination with:** `devops-troubleshooter` (Sonnet), `debugger` (Sonnet)
**Tasks:**
1. **Quick Mitigations (Minutes):**
   - Restart affected services
   - Clear caches if corrupted
   - Scale up resources (horizontal/vertical)
   - Enable feature flags to disable problematic features
   - Redirect traffic away from affected instances
   - Apply rate limiting to prevent cascade
   - Enable circuit breakers
   - Throttle affected endpoints

2. **Emergency Rollback (10-30 minutes):**
   - Rollback recent deployment
   - Revert configuration changes
   - Restore database from backup (if data corruption)
   - Rollback database migration
   - Revert DNS changes
   - Restore from known good state

3. **Hotfix Deployment (30-60 minutes):**
   - Identify and fix critical bug
   - Deploy hotfix to production
   - Verify fix effectiveness
   - Monitor for regressions

### Incident Communication
**Agent:** `incident-responder` (Opus)
**Tasks:**
- Provide status updates to stakeholders
- Update status page
- Communicate ETA for resolution
- Document mitigation actions taken
- Prepare customer communication (if external)

## Phase 5: Validation & Recovery

**Parallel Agent Execution:**

### System Validation
**Agent:** `test-automator` (Sonnet)
**Tasks:**
- Run smoke tests on critical paths
- Verify key functionality operational
- Test authentication and authorization
- Check data integrity
- Validate external integrations
- Run regression tests
- Monitor error rates post-mitigation
- Verify performance metrics normalized

### Performance Validation
**Agent:** `performance-engineer` (Opus)
**Tasks:**
- Verify response times normalized
- Check resource utilization stable
- Validate throughput recovered
- Check for secondary effects
- Monitor for new anomalies
- Verify auto-scaling functioning

### User Impact Assessment
**Agent:** `incident-responder` (Opus)
**Tasks:**
- Assess number of users affected
- Calculate downtime duration
- Estimate data loss (if any)
- Identify customer impact
- Calculate SLA/SLO violations
- Document business impact

## Phase 6: Post-Incident Analysis

**Sequential Agent Execution:**

### Post-Mortem Report
**Agent:** `docs-architect` (Opus)
**Tasks:**
- **Incident Summary:**
  - Incident timeline (detection, mitigation, resolution)
  - Severity and impact
  - Root cause analysis
  - Services affected
  - User impact metrics
  - SLA violations

- **Technical Details:**
  - Root cause explanation
  - Contributing factors
  - Why incident occurred
  - Why detection was delayed (if applicable)
  - Why mitigation took specific duration

- **Response Analysis:**
  - What went well
  - What went poorly
  - Response timeline
  - Communication effectiveness
  - Tool effectiveness

- **Action Items:**
  - Immediate fixes needed
  - Long-term improvements
  - Monitoring enhancements
  - Alerting improvements
  - Runbook updates
  - Training needs

### Runbook Creation/Update
**Agent:** `docs-architect` (Opus)
**Tasks:**
- Create runbook for similar incidents
- Document troubleshooting steps
- Add mitigation procedures
- Document rollback procedures
- Add monitoring queries
- Create decision trees
- Document escalation procedures
- Add contact information

### Prevention Measures
**Agent:** `incident-responder` (Opus)
**Coordination with:** Multiple agents
**Tasks:**
- Identify preventive measures
- Improve monitoring and alerting
- Add automated health checks
- Implement chaos engineering tests
- Add integration tests for failure scenarios
- Improve deployment safeguards
- Enhance error handling
- Add circuit breakers
- Improve logging and observability

## Phase 7: Follow-Up Actions

**Parallel Agent Execution:**

### Code Improvements
**Agents:** Language-specific based on root cause
**Tasks:**
- Implement permanent fix
- Add error handling
- Improve resilience
- Add retry logic
- Implement graceful degradation
- Add input validation
- Improve logging

### Testing Improvements
**Agent:** `test-automator` (Sonnet)
**Skills:** `python-testing-patterns`, `javascript-testing-patterns`
**Tasks:**
- Add regression tests for incident scenario
- Create chaos engineering tests
- Add failure scenario tests
- Implement canary testing
- Add load tests for stress scenarios
- Create integration tests for dependencies

### Monitoring Improvements
**Agent:** `observability-engineer` (Opus)
**Skills:** `prometheus-configuration`, `grafana-dashboards`, `slo-implementation`
**Tasks:**
- Add new metrics for early detection
- Create specific alerts for incident pattern
- Improve alert thresholds
- Add synthetic monitoring
- Enhance dashboard visibility
- Implement anomaly detection
- Add SLO monitoring for affected path
- Create incident-specific dashboard

### Documentation Updates
**Agent:** `docs-architect` (Opus)
**Tasks:**
- Update architecture diagrams
- Document system dependencies
- Update disaster recovery procedures
- Create troubleshooting guide
- Update on-call playbooks
- Document lessons learned
- Update team knowledge base

## Execution Protocol

**Token Budget Management:**
- Use `.venv` for all Python diagnostic tools
- Respect ignored directories
- Focus on incident-relevant systems
- Use targeted log and metric analysis
- Maintain context efficiency per CLAUDE.md

**Autonomy Requirements:**
- Agents autonomously diagnose issues
- Automated mitigation attempts (with safeguards)
- Self-directed root cause analysis
- Autonomous validation and testing
- Human intervention for critical actions (rollback, data restoration) and communication

**Quality Gates:**
- Root cause identified
- Mitigation validated
- System stability confirmed
- Post-mortem documented
- Action items assigned

**Safety Protocols:**
- Human approval for rollbacks affecting data
- Validation before declaring incident resolved
- Communication before customer-facing actions
- Backup before data restoration

## Deliverables

**Mandatory Outputs:**

1. **Incident Report** (Single consolidated file)
   - Location: `.claude/assessments/`
   - Naming: `YYYY-MM-DD_HH-MM_incident-response-report.md`
   - Contents:
     - Executive summary
     - Incident timeline
     - Root cause analysis
     - Impact assessment
     - Mitigation actions taken
     - Validation results
     - Post-mortem analysis
     - Action items with owners
     - Prevention measures
     - Lessons learned

2. **Runbook** (if new incident type)
   - Location: Project-appropriate location
   - Troubleshooting procedures
   - Mitigation steps
   - Escalation procedures

3. **Code Fixes:**
   - Hotfix implementation
   - Permanent fix implementation
   - Improved error handling
   - Enhanced resilience

4. **Monitoring Improvements:**
   - New alerts configured
   - Enhanced dashboards
   - Improved metrics

5. **Context Updates** (Mandatory per CLAUDE.md)
   - Update project-context.md and project-context.json
   - Save session-context to `.claude/context/sessions/completed/`

## Success Criteria

**Incident response is successful when:**
- ✓ Incident mitigated and system stable
- ✓ Root cause identified and documented
- ✓ Permanent fix implemented or scheduled
- ✓ Validation tests passing
- ✓ Post-mortem completed
- ✓ Action items documented with owners
- ✓ Runbook created/updated
- ✓ Prevention measures implemented
- ✓ Monitoring improved
- ✓ Context saved per CLAUDE.md

## Usage Examples

```bash
# Basic invocation
/incident-response

# With specific incident description
/incident-response "API returning 500 errors for 20% of requests"

# With severity
/incident-response --severity P1 "Database connection pool exhausted"

# Natural language alternative
"Production incident: Users unable to login, investigate and resolve"
```

## Model Orchestration Pattern

```
Phase 1 (Triage): Opus (incident-responder)
Phase 2 (Analysis): Opus (observability-engineer) + Sonnet (error-detective)
Phase 3 (Root Cause): Sonnet (devops-troubleshooter, debugger, database-optimizer, network-engineer)
Phase 4 (Mitigation): Opus (incident-responder) + Sonnet (devops-troubleshooter, debugger)
Phase 5 (Validation): Sonnet (test-automator) + Opus (performance-engineer, incident-responder)
Phase 6 (Post-Mortem): Opus (docs-architect, incident-responder)
Phase 7 (Follow-Up): Mixed (language-specific agents, test-automator, observability-engineer, docs-architect)
```

**Rationale:** Incident triage and root cause analysis require deep reasoning (Opus), while execution and diagnostics leverage Sonnet for speed.

---

**Invocation:** `/incident-response [description] [--severity LEVEL]`

**Estimated Completion:** 15-60 minutes depending on incident complexity

**Token Budget:** Optimized with focused diagnostics and targeted analysis
