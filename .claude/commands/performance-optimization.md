---
description: Comprehensive performance optimization across database, backend, frontend, and infrastructure
tags: [performance, optimization, profiling, caching, database, autonomous]
---

# Performance Optimization - System-Wide Performance Enhancement

Execute comprehensive performance analysis and optimization using multi-agent specialists with autonomous remediation.

## Phase 1: Performance Baseline & Profiling

**Initial Assessment:**
1. Load project context from `.claude/context/`
2. Identify performance bottlenecks through monitoring data
3. Establish current performance metrics (response times, throughput, resource usage)
4. Define performance targets and SLOs
5. Map critical user journeys for optimization priority

## Phase 2: Performance Profiling & Analysis

**Parallel Agent Execution:**

### Database Performance Analysis
**Agent:** `database-optimizer` (Sonnet)
**Skills:** `sql-optimization-patterns`
**Tasks:**
- **Query Performance Analysis**
  - Identify slow queries using EXPLAIN/EXPLAIN ANALYZE
  - Detect N+1 query problems
  - Find missing indexes
  - Analyze query execution plans
  - Identify full table scans
  - Check for implicit type conversions
  - Review JOIN performance

- **Index Optimization**
  - Analyze index usage statistics
  - Identify redundant indexes
  - Recommend composite indexes
  - Review index fragmentation
  - Suggest covering indexes
  - Analyze index selectivity

- **Database Configuration**
  - Review connection pool settings
  - Check buffer cache sizing
  - Validate query cache configuration
  - Review transaction isolation levels
  - Analyze lock contention
  - Check vacuum/maintenance schedules

- **Schema Optimization**
  - Identify denormalization opportunities
  - Review data types for efficiency
  - Suggest partitioning strategies
  - Analyze table statistics freshness
  - Review materialized view opportunities

### Backend Performance Analysis
**Agent:** `performance-engineer` (Opus)
**Skills:** Based on language detection
- Python: `async-python-patterns`, `python-performance-optimization`
- JavaScript: `nodejs-backend-patterns`
- Other: Language-specific performance patterns

**Tasks:**
- **Application Profiling**
  - CPU profiling with cProfile/py-spy/clinic.js
  - Memory profiling with memory_profiler/heapdump
  - Identify hot paths and bottlenecks
  - Analyze call graphs
  - Detect memory leaks
  - Review garbage collection performance

- **Code-Level Optimizations**
  - Identify inefficient algorithms
  - Detect unnecessary computations
  - Find synchronous blocking operations
  - Review loop optimizations
  - Analyze string concatenation patterns
  - Detect premature optimization anti-patterns

- **Concurrency & Async Analysis**
  - Review async/await usage
  - Identify blocking I/O operations
  - Analyze thread pool utilization
  - Check for race conditions
  - Review concurrent data structure usage
  - Validate connection pooling

- **Caching Analysis**
  - Identify caching opportunities
  - Review cache hit rates
  - Analyze cache invalidation strategies
  - Check for cache stampede issues
  - Review caching layers (L1/L2)
  - Validate cache TTL configurations

- **API Performance**
  - Analyze endpoint response times
  - Check payload sizes
  - Review serialization performance
  - Identify over-fetching/under-fetching
  - Analyze rate limiting impact
  - Check compression usage

### Frontend Performance Analysis
**Agent:** `frontend-developer` (Sonnet)
**Skills:** `modern-javascript-patterns`
**Tasks:**
- **Load Time Optimization**
  - Analyze Core Web Vitals (LCP, FID, CLS)
  - Review Time to First Byte (TTFB)
  - Check First Contentful Paint (FCP)
  - Analyze Time to Interactive (TTI)
  - Review Total Blocking Time (TBT)
  - Measure Cumulative Layout Shift

- **Asset Optimization**
  - Analyze bundle sizes
  - Identify code splitting opportunities
  - Review lazy loading implementation
  - Check image optimization (format, compression, sizing)
  - Analyze font loading strategies
  - Review tree shaking effectiveness

- **Rendering Performance**
  - Identify unnecessary re-renders
  - Review component memoization
  - Analyze virtual DOM performance
  - Check for layout thrashing
  - Review animation performance (FPS)
  - Validate requestAnimationFrame usage

- **JavaScript Optimization**
  - Identify long-running scripts
  - Review Web Worker opportunities
  - Analyze event listener efficiency
  - Check for memory leaks in SPA
  - Review state management performance
  - Validate code splitting strategy

- **Network Optimization**
  - Analyze HTTP request waterfall
  - Review connection reuse
  - Check HTTP/2 or HTTP/3 usage
  - Validate resource prioritization
  - Review prefetching/preloading strategies
  - Check CDN usage and configuration

- **Third-Party Scripts**
  - Analyze third-party script impact
  - Review async/defer usage
  - Check for render-blocking scripts
  - Validate vendor bundle optimization

### Infrastructure Performance Analysis
**Agent:** `network-engineer` (Sonnet)
**Tasks:**
- Review load balancer configuration
- Analyze network latency and throughput
- Check CDN hit rates and edge caching
- Review DNS resolution times
- Analyze SSL/TLS handshake performance
- Check connection pooling and keep-alive
- Review reverse proxy configuration
- Analyze geographic distribution of users vs servers

## Phase 3: Optimization Implementation

**Sequential Execution by Impact (High to Low):**

### Critical Performance Fixes (Immediate Impact)
**Agents:** Multi-agent coordination
- `database-optimizer` (Sonnet)
- `performance-engineer` (Opus)
- `frontend-developer` (Sonnet)

**Tasks:**

1. **Database Optimizations**
   - Add missing indexes (immediate wins)
   - Fix N+1 queries with eager loading
   - Optimize slow queries (rewrite, index, denormalize)
   - Add query result caching
   - Implement connection pooling
   - Add database query timeout limits
   - Optimize transaction boundaries

2. **Backend Optimizations**
   - Implement response caching (Redis/Memcached)
   - Add async/await for I/O operations
   - Implement request coalescing
   - Add database query batching
   - Optimize serialization (use faster libraries)
   - Implement HTTP response compression
   - Add ETags and conditional requests
   - Implement pagination for large datasets

3. **Frontend Optimizations**
   - Implement code splitting (route-based, component-based)
   - Add lazy loading for images and components
   - Optimize bundle sizes (remove unused code)
   - Implement service workers for caching
   - Add resource hints (preload, prefetch, preconnect)
   - Optimize images (WebP, AVIF, responsive images)
   - Implement font subsetting and preloading
   - Add inline critical CSS

### High-Impact Infrastructure Optimizations
**Agent:** `cloud-architect` (Opus)
**Skills:** `cost-optimization`, `multi-cloud-architecture`
**Tasks:**
- Configure CDN caching policies
- Implement edge caching
- Optimize load balancer algorithms
- Configure HTTP/2 or HTTP/3
- Implement connection keep-alive
- Optimize SSL/TLS configuration
- Configure application-level caching headers
- Set up reverse proxy caching

### Medium-Impact Code Optimizations
**Agents:** Language-specific pros
- `python-pro` (Sonnet)
- `javascript-pro` (Sonnet)
- Others as detected

**Skills:**
- `python-performance-optimization`
- `async-python-patterns`
- `modern-javascript-patterns`

**Tasks:**
- Refactor inefficient algorithms
- Implement memoization for expensive operations
- Optimize data structures
- Reduce unnecessary object allocations
- Implement object pooling (if applicable)
- Optimize string operations
- Use generators/iterators for large datasets
- Implement parallel processing (where beneficial)

## Phase 4: Performance Testing & Validation

**Parallel Agent Execution:**

### Load Testing
**Agent:** `test-automator` (Sonnet)
**Tasks:**
- Design load test scenarios for critical paths
- Implement load tests (Locust/k6/Artillery/JMeter)
- Test with realistic user patterns
- Measure response times under load
- Identify breaking points and bottlenecks
- Test auto-scaling behavior
- Validate performance under stress
- Document performance test results

### Performance Regression Testing
**Agent:** `test-automator` (Sonnet)
**Tasks:**
- Create performance benchmark suite
- Integrate into CI/CD pipeline
- Set performance budgets
- Implement automated performance alerts
- Compare before/after metrics
- Validate optimization effectiveness

### Profiling Validation
**Agent:** `performance-engineer` (Opus)
**Tasks:**
- Re-run profiling after optimizations
- Compare before/after CPU/memory profiles
- Validate bottleneck elimination
- Measure actual performance improvements
- Document performance gains

## Phase 5: Monitoring & Observability Setup

**Agent:** `observability-engineer` (Opus)
**Skills:** `prometheus-configuration`, `grafana-dashboards`, `distributed-tracing`, `slo-implementation`
**Tasks:**
- **Metrics Collection**
  - Application response time metrics
  - Database query performance metrics
  - Cache hit/miss rates
  - Resource utilization (CPU, memory, disk, network)
  - Request throughput and concurrency
  - Error rates and types

- **Dashboard Creation**
  - Real-time performance dashboards
  - Database performance dashboard
  - Frontend performance dashboard
  - Infrastructure metrics dashboard
  - SLO tracking dashboard

- **Alerting Configuration**
  - Response time degradation alerts
  - Database slow query alerts
  - Cache eviction alerts
  - Resource exhaustion alerts
  - SLO violation alerts
  - Performance budget alerts

- **Distributed Tracing**
  - Implement tracing for critical paths
  - Trace database queries
  - Trace external API calls
  - Identify latency contributors
  - Visualize request flow

- **SLO/SLI Definition**
  - Define performance SLIs (response time percentiles)
  - Set SLO targets (99th percentile < 500ms)
  - Implement error budgets
  - Configure SLO alerting

## Phase 6: Documentation & Best Practices

**Agent:** `docs-architect` (Opus)
**Tasks:**
- Document performance optimizations implemented
- Create performance tuning guide
- Document monitoring and alerting setup
- Write troubleshooting runbook
- Create performance testing procedures
- Document performance best practices for team
- Create performance budget guidelines
- Document caching strategies and invalidation

## Execution Protocol

**Token Budget Management:**
- Use `.venv` for all Python profiling tools
- Respect ignored directories
- Focus profiling on hot paths and bottlenecks
- Use targeted code analysis for optimization candidates
- Maintain context efficiency per CLAUDE.md

**Autonomy Requirements:**
- Agents identify and implement optimizations autonomously
- Automated prioritization by performance impact
- Self-directed testing and validation
- Autonomous monitoring setup
- Human intervention only for trade-off decisions (e.g., consistency vs performance)

**Quality Gates:**
- Performance targets met (response time, throughput)
- No regressions in functionality
- Load tests passing under expected traffic
- Monitoring and alerting operational
- Documentation complete

**Safety Protocols:**
- Validate optimizations in staging environment
- Performance test before production deployment
- Monitor closely after deployment
- Have rollback plan for each optimization
- Preserve correctness over performance

## Deliverables

**Mandatory Outputs:**

1. **Performance Report** (Single consolidated file)
   - Location: `.claude/assessments/`
   - Naming: `YYYY-MM-DD_HH-MM_performance-optimization-report.md`
   - Contents:
     - Executive summary with before/after metrics
     - Bottleneck analysis and root causes
     - Optimizations implemented
     - Performance test results
     - Load testing analysis
     - Monitoring setup details
     - Recommendations for ongoing optimization
     - Performance budget guidelines

2. **Code Changes**
   - Database query optimizations
   - Index additions and modifications
   - Backend code optimizations
   - Frontend bundle optimizations
   - Caching implementations
   - Configuration updates

3. **Performance Tests**
   - Load test suite
   - Performance regression tests
   - Benchmark suite for CI/CD

4. **Monitoring & Dashboards**
   - Performance monitoring dashboards
   - Alert configurations
   - SLO definitions
   - Distributed tracing setup

5. **Context Updates** (Mandatory per CLAUDE.md)
   - Update project-context.md and project-context.json
   - Save session-context to `.claude/context/sessions/completed/`

## Success Criteria

**Performance optimization is complete when:**
- ✓ Response time targets met (e.g., p99 < 500ms)
- ✓ Database query performance improved (slow queries eliminated)
- ✓ Frontend load time reduced (LCP < 2.5s, FID < 100ms, CLS < 0.1)
- ✓ Cache hit rates ≥ 80% (where applicable)
- ✓ Bundle sizes reduced by ≥ 30%
- ✓ Load tests passing at 2x expected traffic
- ✓ Performance monitoring operational
- ✓ SLOs defined and tracked
- ✓ Documentation complete
- ✓ Context saved per CLAUDE.md

## Usage Examples

```bash
# Basic invocation
/performance-optimization

# With specific focus area
/performance-optimization --focus database

# With specific target
/performance-optimization --target "reduce p99 to 200ms"

# Natural language alternative
"Optimize application performance and reduce response times"
```

## Model Orchestration Pattern

```
Phase 1-2 (Profiling & Analysis): Mixed (database-optimizer: Sonnet, performance-engineer: Opus, frontend-developer: Sonnet)
Phase 3 (Implementation): Mixed (optimizations: language-specific agents, infrastructure: Opus)
Phase 4 (Testing): Sonnet (test-automator) + Opus (performance-engineer validation)
Phase 5 (Monitoring): Opus (observability-engineer)
Phase 6 (Documentation): Opus (docs-architect)
```

**Rationale:** Complex performance analysis requires Opus reasoning, but implementation and testing can leverage faster Sonnet agents.

---

**Invocation:** `/performance-optimization [--focus AREA] [--target METRIC]`

**Estimated Completion:** 45-90 minutes depending on codebase size and optimization scope

**Token Budget:** Optimized with targeted profiling and focused optimization
