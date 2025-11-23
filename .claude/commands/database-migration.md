---
description: Safe database schema migration with zero-downtime deployment and rollback procedures
tags: [database, migration, schema, zero-downtime, rollback, autonomous]
---

# Database Migration - Safe Schema Evolution with Zero-Downtime

Execute database schema migrations safely with comprehensive validation, zero-downtime deployment, and automated rollback.

## Phase 1: Migration Planning & Analysis

**Initial Setup:**
1. Load project context from `.claude/context/`
2. Review schema change requirements
3. Analyze current database state
4. Identify affected tables and relationships
5. Assess migration complexity and risk

### Current State Analysis
**Agent:** `database-architect` (Opus)
**Skills:** `sql-optimization-patterns`
**Tasks:**
- Analyze current schema structure
- Review table relationships and constraints
- Check current data volumes
- Identify locked tables or high-traffic tables
- Review existing indexes
- Analyze query patterns affecting migration
- Check database version and capabilities
- Review replication lag (if applicable)
- Document current state

### Migration Strategy Design
**Agent:** `database-architect` (Opus)
**Skills:** `sql-optimization-patterns`, `database-migration` (from framework-migration)
**Tasks:**
- Design migration approach (additive, backwards-compatible)
- Plan multi-phase migration (if needed)
- Define rollback strategy
- Plan data backfill strategy (if needed)
- Design zero-downtime approach
- Plan index creation strategy (online vs offline)
- Define validation checkpoints
- Estimate migration duration
- Plan for large table migrations
- Document migration phases

## Phase 2: Migration Script Development

**Sequential Agent Execution:**

### Migration Script Creation
**Agent:** `sql-pro` (Sonnet)
**Skills:** `sql-optimization-patterns`
**Tasks:**
- **Schema Changes:**
  - Create migration up scripts
  - Create migration down (rollback) scripts
  - Implement additive changes first (new columns, tables)
  - Plan removal of old columns for later phase
  - Add foreign key constraints
  - Create indexes with CONCURRENTLY (PostgreSQL) or online DDL
  - Add triggers if needed
  - Create views or materialized views

- **Data Migrations:**
  - Implement data transformation scripts
  - Add data backfill scripts (batched)
  - Create data validation queries
  - Implement data cleanup scripts
  - Add progress tracking for long migrations

- **Migration Safety:**
  - Add transaction boundaries appropriately
  - Implement idempotency checks
  - Add timeout limits
  - Implement batching for large datasets
  - Add lock timeout configuration
  - Implement retry logic for transient failures

### Migration Testing Scripts
**Agent:** `sql-pro` (Sonnet)
**Tasks:**
- Create pre-migration validation queries
- Add post-migration validation queries
- Implement data integrity checks
- Create performance comparison queries
- Add row count verification
- Create foreign key validation checks
- Implement constraint validation

## Phase 3: Migration Validation

**Parallel Agent Execution:**

### Syntax & Logic Validation
**Agent:** `database-admin` (Sonnet)
**Tasks:**
- Validate SQL syntax
- Check migration script logic
- Verify transaction boundaries
- Validate rollback scripts
- Check for destructive operations
- Verify idempotency
- Validate foreign key constraints
- Check index creation methods

### Impact Analysis
**Agent:** `database-architect` (Opus)
**Skills:** `sql-optimization-patterns`
**Tasks:**
- Analyze table locking implications
- Estimate migration duration
- Assess performance impact during migration
- Check disk space requirements
- Analyze replication lag impact
- Review concurrent query impact
- Identify potential blocking operations
- Document risk assessment

### Test Environment Migration
**Agent:** `database-admin` (Sonnet)
**Tasks:**
- Restore production backup to test environment
- Execute migration on test data
- Measure migration duration
- Verify data integrity post-migration
- Test rollback procedure
- Validate application compatibility
- Check query performance post-migration
- Document test results

## Phase 4: Migration Preparation

**Sequential Agent Execution:**

### Backup & Recovery Setup
**Agent:** `database-admin` (Sonnet)
**Tasks:**
- Create full database backup
- Verify backup integrity
- Test backup restoration
- Document backup location and retention
- Calculate recovery time objective (RTO)
- Create backup verification report
- Ensure backup accessibility for rollback

### Monitoring Setup
**Agent:** `observability-engineer` (Opus)
**Skills:** `prometheus-configuration`, `grafana-dashboards`
**Tasks:**
- Set up migration-specific monitoring
- Create real-time migration dashboard
- Configure query performance monitoring
- Add table lock monitoring
- Set up replication lag monitoring
- Configure disk space monitoring
- Add connection pool monitoring
- Create alert rules for migration issues

### Application Compatibility Check
**Agent:** `backend-architect` (Opus)
**Tasks:**
- Review application code for compatibility
- Identify queries needing updates
- Plan application deployment coordination
- Review ORM model updates needed
- Check for hardcoded schema assumptions
- Validate backwards compatibility window
- Document application changes needed

## Phase 5: Zero-Downtime Migration Execution

**Sequential Execution with Monitoring:**

### Phase 5a: Additive Changes (No Downtime)
**Agent:** `database-admin` (Sonnet)
**Skills:** `sql-optimization-patterns`
**Tasks:**
1. **Add New Columns/Tables:**
   - Add new columns with default values or NULL
   - Create new tables
   - Add indexes with CONCURRENTLY/online DDL
   - Create new views
   - Monitor query performance impact

2. **Data Backfill (if needed):**
   - Implement batched backfill
   - Add progress logging
   - Monitor replication lag
   - Throttle based on database load
   - Verify data integrity during backfill

3. **Dual Write Period:**
   - Deploy application to write to both old and new schema
   - Monitor for errors
   - Validate data consistency
   - Allow time for verification (hours to days)

### Phase 5b: Cutover (Brief Maintenance Window or No Downtime)
**Agent:** `database-admin` (Sonnet)
**Tasks:**
1. **Switch Read Path:**
   - Deploy application to read from new schema
   - Monitor for errors
   - Validate query performance
   - Keep old schema as fallback

2. **Stop Dual Writes:**
   - Deploy application to write only to new schema
   - Monitor for errors
   - Verify data consistency

3. **Validation:**
   - Run post-migration validation queries
   - Check row counts
   - Verify foreign key constraints
   - Validate data integrity
   - Compare query performance

### Phase 5c: Cleanup (Later Phase, Optional)
**Agent:** `database-admin` (Sonnet)
**Tasks:**
- Schedule old column/table removal
- Drop unused indexes
- Clean up obsolete triggers
- Remove old views
- Update documentation

## Phase 6: Post-Migration Validation

**Parallel Agent Execution:**

### Data Integrity Validation
**Agent:** `database-architect` (Opus)
**Skills:** `sql-optimization-patterns`
**Tasks:**
- Run comprehensive data integrity checks
- Verify row counts match expectations
- Validate foreign key relationships
- Check constraint violations
- Verify data types and formats
- Compare checksums (if applicable)
- Validate business logic constraints
- Check for data loss or corruption

### Performance Validation
**Agent:** `database-optimizer` (Sonnet)
**Skills:** `sql-optimization-patterns`
**Tasks:**
- Run query performance benchmarks
- Compare pre/post migration performance
- Validate index usage
- Check query execution plans
- Monitor slow query log
- Validate caching effectiveness
- Check connection pool usage
- Monitor replication lag

### Application Integration Testing
**Agent:** `test-automator` (Sonnet)
**Skills:** `python-testing-patterns`, `javascript-testing-patterns`
**Tasks:**
- Run integration test suite
- Verify all CRUD operations
- Test edge cases
- Validate error handling
- Check transaction handling
- Test concurrent operations
- Verify data consistency

## Phase 7: Monitoring & Rollback Readiness

**Agent:** `observability-engineer` (Opus)
**Skills:** `prometheus-configuration`, `grafana-dashboards`, `slo-implementation`
**Tasks:**
- Monitor database performance metrics
- Track query response times
- Monitor error rates
- Check replication health
- Validate alert rules firing correctly
- Monitor resource utilization
- Track application error rates
- Document monitoring results

### Rollback Decision Framework
**Agent:** `database-admin` (Sonnet)
**Tasks:**
- Define rollback criteria
- Monitor rollback triggers
- Keep rollback window documented
- Maintain rollback readiness
- Document rollback procedure
- Test rollback dry-run (if possible)

## Phase 8: Documentation & Knowledge Transfer

**Agent:** `docs-architect` (Opus)
**Tasks:**
- Document migration executed
- Create runbook for similar migrations
- Document lessons learned
- Update schema documentation
- Document rollback procedures
- Create troubleshooting guide
- Document performance impacts
- Update team knowledge base

## Phase 9: Rollback Procedure (If Needed)

**Agent:** `database-admin` (Sonnet)
**Activation:** Only if migration fails or issues detected

**Tasks:**
1. **Initiate Rollback:**
   - Stop application writes (if needed)
   - Execute rollback migration script
   - Restore from backup (if necessary)
   - Verify rollback success

2. **Validation:**
   - Run post-rollback validation
   - Verify data integrity
   - Check application functionality
   - Monitor error rates

3. **Root Cause Analysis:**
   - Analyze rollback reason
   - Document issues encountered
   - Plan corrective actions
   - Schedule retry migration

## Execution Protocol

**Token Budget Management:**
- Use `.venv` for all Python migration tools
- Respect ignored directories
- Focus on migration-relevant tables
- Use targeted query analysis
- Maintain context efficiency per CLAUDE.md

**Autonomy Requirements:**
- Agents autonomously design migration strategy
- Automated validation and testing
- Self-directed monitoring setup
- Autonomous rollback decision support
- Human intervention for final migration approval and rollback decisions

**Quality Gates:**
- Migration tested in staging/test environment
- Backup verified and accessible
- Rollback procedure tested
- Monitoring operational
- Application compatibility verified

**Safety Protocols:**
- Zero tolerance for data loss
- Mandatory backup before migration
- Tested rollback procedure
- Validated in staging first
- Monitoring during migration
- Immediate rollback on critical issues

## Deliverables

**Mandatory Outputs:**

1. **Migration Report** (Single consolidated file)
   - Location: `.claude/summaries/`
   - Naming: `YYYY-MM-DD_HH-MM_session-NNN.md`
   - Contents:
     - Migration overview and goals
     - Current and target schema
     - Migration strategy and phases
     - Risk assessment
     - Test environment results
     - Production migration results
     - Performance impact analysis
     - Rollback procedure
     - Lessons learned

2. **Migration Scripts:**
   - Up migration scripts
   - Down (rollback) migration scripts
   - Data backfill scripts
   - Validation scripts
   - Cleanup scripts (for later phase)

3. **Documentation:**
   - Updated schema documentation
   - Migration runbook
   - Rollback procedures
   - Troubleshooting guide

4. **Monitoring:**
   - Migration monitoring dashboard
   - Alert configurations
   - Performance metrics

5. **Context Updates** (Mandatory per CLAUDE.md)
   - Update project-context.md and project-context.json
   - Save session-context to `.claude/context/sessions/completed/`

## Success Criteria

**Migration is successful when:**
- ✓ Migration completed without data loss
- ✓ All validation checks passing
- ✓ Application functioning correctly
- ✓ Query performance acceptable
- ✓ Zero or minimal downtime achieved
- ✓ Rollback procedure documented and tested
- ✓ Monitoring operational
- ✓ Documentation complete
- ✓ Context saved per CLAUDE.md

**Rollback if:**
- ✗ Data integrity issues detected
- ✗ Performance degradation exceeds acceptable threshold
- ✗ Application errors increase significantly
- ✗ Migration duration exceeds planned window
- ✗ Unexpected blocking or locking issues

## Usage Examples

```bash
# Basic invocation
/database-migration

# With specific migration description
/database-migration "Add user preferences table and migrate user settings"

# With specific database
/database-migration --database production-db --type schema-change

# Natural language alternative
"Execute database migration to add user preferences table with zero downtime"
```

## Model Orchestration Pattern

```
Phase 1-2 (Planning & Development): Opus (database-architect) + Sonnet (sql-pro)
Phase 3 (Validation): Opus (database-architect) + Sonnet (database-admin)
Phase 4 (Preparation): Sonnet (database-admin) + Opus (observability-engineer, backend-architect)
Phase 5 (Execution): Sonnet (database-admin)
Phase 6 (Validation): Opus (database-architect) + Sonnet (database-optimizer, test-automator)
Phase 7 (Monitoring): Opus (observability-engineer) + Sonnet (database-admin)
Phase 8 (Documentation): Opus (docs-architect)
Phase 9 (Rollback): Sonnet (database-admin)
```

**Rationale:** Migration planning and validation require deep reasoning (Opus), while execution and automation leverage Sonnet for efficiency.

---

**Invocation:** `/database-migration [description] [--database NAME] [--type TYPE]`

**Estimated Completion:** 30-90 minutes depending on migration complexity

**Token Budget:** Optimized with targeted schema analysis and focused migration
