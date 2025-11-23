---
description: Complete API development from design through implementation, testing, documentation, and deployment
tags: [api, rest, graphql, design, testing, documentation, autonomous]
---

# API Development Workflow - Complete API Lifecycle Management

Execute comprehensive API development from design through production with autonomous multi-agent orchestration.

## Phase 1: API Requirements & Design

**Initial Setup:**
1. Load project context from `.claude/context/`
2. Gather API requirements and use cases
3. Identify API consumers and integration needs
4. Define API scope and boundaries
5. Establish API versioning strategy

### API Architecture Design
**Agent:** `backend-architect` (Opus)
**Skills:** `api-design-principles`, `architecture-patterns`, `microservices-patterns`
**Tasks:**
- Choose API style (REST, GraphQL, gRPC)
- Design API architecture and structure
- Define resource models and relationships
- Plan authentication and authorization
- Design error handling strategy
- Define rate limiting and throttling
- Plan API versioning approach
- Design pagination and filtering
- Plan caching strategy
- Document architectural decisions

### API Specification Design
**Agent:** `backend-architect` (Opus)
**Skills:** `api-design-principles`
**Tasks:**
- **REST API Design:**
  - Define resource endpoints and HTTP methods
  - Design URL structure and naming
  - Define request/response schemas
  - Specify HTTP status codes
  - Design request headers and query parameters
  - Define content negotiation
  - Plan HATEOAS links (if applicable)

- **GraphQL API Design (if applicable):**
  - Design GraphQL schema
  - Define types, queries, mutations
  - Plan subscription endpoints
  - Design resolver strategy
  - Define data loader patterns
  - Plan N+1 query prevention

- **Common Design Elements:**
  - Define error response format
  - Design authentication scheme (JWT, OAuth2, API keys)
  - Define rate limiting rules
  - Plan webhook support (if needed)
  - Design batch operations
  - Define data validation rules

## Phase 2: API Implementation

**Sequential Agent Execution:**

### Backend API Implementation
**Agents:** Framework-specific based on stack detection
- **Python FastAPI:** `fastapi-pro` (Sonnet)
- **Python Django:** `django-pro` (Sonnet)
- **JavaScript/TypeScript:** `typescript-pro` (Sonnet)
- **Other:** Auto-detect and deploy appropriate agent

**Skills:**
- `api-design-principles`
- `auth-implementation-patterns`
- `error-handling-patterns`
- Framework-specific: `fastapi-templates`, `async-python-patterns`, `nodejs-backend-patterns`

**Tasks:**
- Implement API endpoints/resolvers
- Add request validation (Pydantic, Joi, etc.)
- Implement authentication middleware
- Add authorization checks
- Implement rate limiting
- Add request logging
- Implement error handling and exceptions
- Add input sanitization
- Implement pagination
- Add filtering and sorting
- Implement caching layer
- Add CORS configuration
- Implement API versioning
- Add request/response compression

### Database Integration
**Agent:** `database-architect` (Opus)
**Skills:** `sql-optimization-patterns`
**Tasks:**
- Design/update database schema
- Create migration scripts
- Implement data access layer
- Add database query optimization
- Implement connection pooling
- Add transaction management
- Implement database error handling
- Add query logging (in development)

### Business Logic Implementation
**Agents:** Language-specific pros
**Tasks:**
- Implement business logic layer
- Add domain models and validation
- Implement service layer patterns
- Add background task processing (if needed)
- Implement event publishing (if applicable)
- Add external service integrations
- Implement data transformation logic

## Phase 3: API Security Implementation

**Agent:** `backend-security-coder` (Opus)
**Skills:** `auth-implementation-patterns`
**Tasks:**
- Implement authentication (JWT, OAuth2, API keys)
- Add authorization middleware (RBAC, ABAC)
- Implement CSRF protection
- Add SQL injection prevention (parameterized queries)
- Implement input validation and sanitization
- Add XSS prevention
- Implement request size limits
- Add security headers
- Implement HTTPS enforcement
- Add audit logging for sensitive operations
- Implement secrets management
- Add API key rotation mechanism

## Phase 4: API Testing

**Parallel Agent Execution:**

### Unit Testing
**Agent:** `test-automator` (Sonnet)
**Skills:** `python-testing-patterns`, `javascript-testing-patterns`
**Tasks:**
- Generate unit tests for business logic
- Create tests for data validation
- Add tests for error handling
- Implement tests for edge cases
- Add mock external dependencies
- Test authentication logic
- Test authorization rules
- Achieve ≥ 80% code coverage

### Integration Testing
**Agent:** `test-automator` (Sonnet)
**Skills:** `python-testing-patterns`, `javascript-testing-patterns`
**Tasks:**
- Create integration tests for API endpoints
- Test database interactions
- Test external service integrations
- Implement test fixtures and factories
- Add test data management
- Test transaction handling
- Test concurrent requests
- Test error scenarios

### API Contract Testing
**Agent:** `test-automator` (Sonnet)
**Tasks:**
- Implement schema validation tests
- Test request/response contracts
- Add backward compatibility tests
- Test API versioning
- Validate OpenAPI/GraphQL schema compliance
- Test content negotiation

### Performance Testing
**Agent:** `performance-engineer` (Opus)
**Tasks:**
- Create load tests for critical endpoints
- Test with expected traffic volumes
- Test rate limiting effectiveness
- Measure response time percentiles
- Test database query performance
- Test caching effectiveness
- Identify bottlenecks
- Test concurrent request handling

### Security Testing
**Agent:** `security-auditor` (Opus)
**Tasks:**
- Test authentication and authorization
- Perform injection attack testing
- Test rate limiting bypass attempts
- Validate input validation
- Test CORS configuration
- Check for information disclosure
- Test API key security
- Validate token expiration

## Phase 5: API Documentation

**Parallel Agent Execution:**

### Technical API Documentation
**Agent:** `api-documenter` (Sonnet)
**Tasks:**
- Generate OpenAPI/Swagger specification (REST)
- Generate GraphQL schema documentation
- Document authentication methods
- Document all endpoints/queries/mutations
- Add request/response examples
- Document error codes and messages
- Add pagination and filtering docs
- Document rate limiting rules
- Create API changelog
- Document versioning strategy

### Developer Guide
**Agent:** `docs-architect` (Opus)
**Tasks:**
- Create API getting started guide
- Write authentication guide
- Add integration examples (multiple languages)
- Create code samples and SDKs (if applicable)
- Document common use cases
- Write troubleshooting guide
- Add migration guides (version changes)
- Document best practices
- Create webhook integration guide (if applicable)

### API Reference
**Agent:** `reference-builder` (Haiku)
**Tasks:**
- Generate interactive API reference
- Add try-it-out functionality
- Document request parameters
- Document response schemas
- Add error response examples
- Document rate limit headers

## Phase 6: API Monitoring & Observability

**Agent:** `observability-engineer` (Opus)
**Skills:** `prometheus-configuration`, `grafana-dashboards`, `distributed-tracing`, `slo-implementation`
**Tasks:**
- **Metrics Collection:**
  - Request rate and throughput
  - Response time percentiles (p50, p95, p99)
  - Error rates by endpoint
  - Rate limit hits
  - Authentication failures
  - API version usage
  - Endpoint popularity

- **Logging:**
  - Request/response logging (with PII masking)
  - Error logging with stack traces
  - Audit logging for sensitive operations
  - Performance logging for slow queries
  - Security event logging

- **Distributed Tracing:**
  - Implement request tracing
  - Trace database queries
  - Trace external API calls
  - Visualize request flow
  - Identify latency bottlenecks

- **Alerting:**
  - High error rate alerts
  - Response time degradation alerts
  - Rate limit threshold alerts
  - Authentication failure alerts
  - Dependency failure alerts

- **Dashboards:**
  - Real-time API performance dashboard
  - Error tracking dashboard
  - Usage analytics dashboard
  - Security monitoring dashboard

- **SLO Definition:**
  - Define API availability SLO (e.g., 99.9%)
  - Define latency SLO (e.g., p99 < 500ms)
  - Define error rate SLO (e.g., < 0.1%)
  - Implement error budgets

## Phase 7: API Deployment

**Agent:** `deployment-engineer` (Sonnet)
**Skills:** `deployment-pipeline-design`, `github-actions-templates`, `secrets-management`
**Tasks:**
- Configure CI/CD pipeline
- Add automated testing in pipeline
- Implement API versioning deployment
- Configure blue-green deployment
- Add canary deployment (if applicable)
- Configure API gateway (if applicable)
- Set up load balancing
- Configure auto-scaling
- Add health check endpoints
- Configure graceful shutdown
- Add deployment rollback mechanism
- Document deployment procedures

## Phase 8: Developer Experience (DX) Optimization

**Agent:** `dx-optimizer` (Sonnet)
**Tasks:**
- Create API client SDKs (if applicable)
- Add API sandbox/playground
- Create Postman/Insomnia collections
- Add code generation tools
- Create API mock server
- Add interactive documentation
- Create onboarding tutorials
- Add API status page
- Create developer support resources

## Phase 9: API Governance & Compliance

**Agent:** `backend-architect` (Opus)
**Tasks:**
- Document API standards and conventions
- Define API review process
- Create API deprecation policy
- Document breaking change procedures
- Define API lifecycle management
- Create API compliance checklist
- Document data retention policies
- Define API access policies

## Execution Protocol

**Token Budget Management:**
- Use `.venv` for all Python operations
- Respect ignored directories
- Target specific API endpoints for focused work
- Use efficient file operations
- Maintain context efficiency per CLAUDE.md

**Autonomy Requirements:**
- Agents autonomously design and implement APIs
- Automated test generation
- Self-directed documentation creation
- Autonomous monitoring setup
- Human intervention for business logic clarification and deployment decisions

**Quality Gates:**
- All tests passing with ≥ 80% coverage
- API documentation complete
- Security testing passed
- Performance requirements met
- Monitoring operational

**Safety Protocols:**
- Schema validation before deployment
- Backward compatibility verified
- Rate limiting tested
- Security vulnerabilities addressed

## Deliverables

**Mandatory Outputs:**

1. **API Development Report** (Single consolidated file)
   - Location: `.claude/summaries/`
   - Naming: `YYYY-MM-DD_HH-MM_session-NNN.md`
   - Contents:
     - API design overview and decisions
     - Implementation summary
     - Testing results and coverage
     - Security measures implemented
     - Performance benchmarks
     - Deployment configuration
     - Monitoring setup details
     - Known limitations and future enhancements

2. **Code Artifacts:**
   - API implementation files
   - Database migrations
   - Test suite (unit, integration, performance)
   - Configuration files
   - Deployment scripts

3. **Documentation:**
   - OpenAPI/Swagger specification
   - API reference documentation
   - Developer guide and examples
   - Integration guides
   - Changelog

4. **Infrastructure:**
   - CI/CD pipeline configuration
   - Monitoring dashboards
   - Alert configurations
   - Deployment configurations

5. **Context Updates** (Mandatory per CLAUDE.md)
   - Update project-context.md and project-context.json
   - Save session-context to `.claude/context/sessions/completed/`

## Success Criteria

**API development is complete when:**
- ✓ API design documented and approved
- ✓ All endpoints implemented and functional
- ✓ Tests passing with ≥ 80% coverage
- ✓ Security measures implemented
- ✓ Performance requirements met
- ✓ API documentation complete and published
- ✓ Monitoring and alerting operational
- ✓ CI/CD pipeline configured
- ✓ Developer onboarding guide complete
- ✓ Context saved per CLAUDE.md

## Usage Examples

```bash
# Basic invocation
/api-development-workflow

# With specific API type
/api-development-workflow --type rest "User management API"

# With GraphQL
/api-development-workflow --type graphql "Product catalog API"

# Natural language alternative
"Design and implement REST API for user management with authentication"
```

## Model Orchestration Pattern

```
Phase 1 (Design): Opus (backend-architect)
Phase 2 (Implementation): Sonnet (framework-specific pros) + Opus (database-architect)
Phase 3 (Security): Opus (backend-security-coder)
Phase 4 (Testing): Sonnet (test-automator) + Opus (performance-engineer, security-auditor)
Phase 5 (Documentation): Sonnet (api-documenter) + Opus (docs-architect) + Haiku (reference-builder)
Phase 6 (Monitoring): Opus (observability-engineer)
Phase 7 (Deployment): Sonnet (deployment-engineer)
Phase 8 (DX): Sonnet (dx-optimizer)
Phase 9 (Governance): Opus (backend-architect)
```

**Rationale:** API design and architecture require Opus for deep reasoning, while implementation and automation leverage Sonnet for efficiency.

---

**Invocation:** `/api-development-workflow [--type TYPE] [description]`

**Estimated Completion:** 30-60 minutes depending on API complexity

**Token Budget:** Optimized with targeted implementation and parallel agent execution
