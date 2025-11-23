---
description: Complete DevOps infrastructure setup including CI/CD pipelines, monitoring, observability, and deployment automation
tags: [devops, ci-cd, infrastructure, monitoring, observability, automation, autonomous]
---

# DevOps Infrastructure - Complete CI/CD and Observability Setup

Execute comprehensive DevOps infrastructure setup from CI/CD pipelines through production monitoring with autonomous multi-agent orchestration.

## Phase 1: Infrastructure Requirements & Planning

**Initial Setup:**
1. Load project context from `.claude/context/`
2. Identify infrastructure requirements
3. Assess current infrastructure state
4. Define deployment environments (dev/staging/production)
5. Establish infrastructure goals and success criteria

### Infrastructure Architecture Design
**Agent:** `cloud-architect` (Opus)
**Skills:** `multi-cloud-architecture`, `terraform-module-library`, `cost-optimization`
**Tasks:**
- Design cloud infrastructure architecture
- Select cloud provider(s) and services
- Plan compute resources (VMs, containers, serverless)
- Design network architecture
- Plan storage strategy
- Design high availability and fault tolerance
- Plan disaster recovery approach
- Estimate costs and optimize
- Document architectural decisions
- Design security architecture

## Phase 2: CI/CD Pipeline Development

**Sequential Agent Execution:**

### CI/CD Strategy Design
**Agent:** `deployment-engineer` (Sonnet)
**Skills:** `deployment-pipeline-design`, `github-actions-templates`, `gitlab-ci-patterns`
**Tasks:**
- Design CI/CD workflow strategy
- Define pipeline stages (build, test, deploy)
- Plan deployment environments
- Design promotion strategy
- Plan rollback mechanisms
- Define approval gates
- Design artifact management
- Plan deployment scheduling
- Document pipeline architecture

### Build Pipeline Implementation
**Agent:** `deployment-engineer` (Sonnet)
**Skills:** `deployment-pipeline-design`, `github-actions-templates`, `gitlab-ci-patterns`
**Tasks:**
- **Source Control Integration:**
  - Configure Git hooks
  - Set up branch protection rules
  - Configure merge requirements
  - Implement commit message validation

- **Build Stage:**
  - Configure build environment
  - Implement dependency caching
  - Add build optimization
  - Generate build artifacts
  - Create artifact versioning
  - Implement build notifications

- **Code Quality Stage:**
  - Integrate linters (ESLint, pylint, etc.)
  - Add code formatters (Prettier, Black)
  - Run static code analysis
  - Check code coverage thresholds
  - Integrate security scanning (SAST)
  - Add dependency vulnerability scanning

### Test Pipeline Implementation
**Agent:** `deployment-engineer` (Sonnet)
**Skills:** `deployment-pipeline-design`
**Tasks:**
- Configure test environments
- Implement unit test execution
- Add integration test stage
- Configure E2E test execution
- Implement test parallelization
- Add test result reporting
- Configure test coverage reporting
- Implement performance test stage
- Add security test stage
- Configure test failure handling

### Deployment Pipeline Implementation
**Agent:** `deployment-engineer` (Sonnet)
**Skills:** `deployment-pipeline-design`, `secrets-management`
**Tasks:**
- **Environment Configuration:**
  - Configure dev environment deployment
  - Set up staging environment deployment
  - Configure production deployment
  - Implement environment-specific configurations
  - Manage secrets and credentials
  - Configure environment variables

- **Deployment Strategies:**
  - Implement rolling deployment
  - Add blue-green deployment (if applicable)
  - Configure canary deployment
  - Implement feature flags
  - Add deployment approval gates
  - Configure automated rollback
  - Implement deployment notifications

- **Deployment Validation:**
  - Add health check validation
  - Implement smoke tests
  - Configure deployment verification
  - Add monitoring integration
  - Implement deployment metrics

## Phase 3: Infrastructure as Code (IaC)

**Parallel Agent Execution:**

### Terraform Infrastructure
**Agent:** `terraform-specialist` (Sonnet)
**Skills:** `terraform-module-library`
**Tasks:**
- Create Terraform project structure
- Implement reusable modules
- Define infrastructure resources
- Configure state management (remote backend)
- Implement infrastructure variables
- Add environment-specific configs
- Create VPC and networking
- Configure security groups
- Provision compute resources
- Set up load balancers
- Configure databases
- Set up storage buckets
- Implement auto-scaling
- Add DNS configuration
- Configure SSL/TLS certificates

### Container Orchestration (Kubernetes)
**Agent:** `kubernetes-architect` (Opus)
**Skills:** `k8s-manifest-generator`, `helm-chart-scaffolding`, `gitops-workflow`, `k8s-security-policies`
**Tasks:**
- Design Kubernetes architecture
- Create namespace strategy
- Implement Kubernetes manifests
  - Deployments
  - Services (ClusterIP, NodePort, LoadBalancer)
  - ConfigMaps and Secrets
  - Ingress resources
  - PersistentVolumeClaims
  - ServiceAccounts and RBAC

- Create Helm charts
  - Chart structure and templates
  - Values files for environments
  - Dependencies management
  - Release versioning

- Implement GitOps workflow
  - Configure ArgoCD or Flux
  - Set up Git repository structure
  - Implement automated sync
  - Configure sync policies

- Implement security policies
  - NetworkPolicies
  - PodSecurityPolicies
  - RBAC configurations
  - Secret management (Sealed Secrets, External Secrets)

### Container Registry & Image Management
**Agent:** `deployment-engineer` (Sonnet)
**Tasks:**
- Set up container registry
- Implement image tagging strategy
- Configure image scanning
- Implement image signing
- Add image retention policies
- Configure registry access control

## Phase 4: Observability & Monitoring Infrastructure

**Parallel Agent Execution:**

### Metrics Collection Setup
**Agent:** `observability-engineer` (Opus)
**Skills:** `prometheus-configuration`, `grafana-dashboards`
**Tasks:**
- **Prometheus Setup:**
  - Deploy Prometheus server
  - Configure service discovery
  - Set up metric exporters
  - Configure scrape configs
  - Implement metric relabeling
  - Set up long-term storage
  - Configure high availability

- **Application Instrumentation:**
  - Add Prometheus client libraries
  - Instrument application metrics
    - Request rate, duration, errors (RED)
    - Resource utilization (CPU, memory)
    - Business metrics
    - Custom application metrics
  - Add metric labels
  - Configure metric endpoints

### Logging Infrastructure
**Agent:** `observability-engineer` (Opus)
**Tasks:**
- **Centralized Logging:**
  - Deploy log aggregation (ELK, Loki, CloudWatch)
  - Configure log collection agents
  - Implement log parsing and structuring
  - Set up log indexing
  - Configure log retention policies
  - Implement log search interface

- **Application Logging:**
  - Implement structured logging
  - Add correlation IDs
  - Configure log levels
  - Add contextual logging
  - Implement PII masking
  - Add audit logging

### Distributed Tracing Setup
**Agent:** `observability-engineer` (Opus)
**Skills:** `distributed-tracing`
**Tasks:**
- Deploy tracing backend (Jaeger, Tempo, X-Ray)
- Instrument application for tracing
- Configure trace sampling
- Implement context propagation
- Add trace annotations
- Configure trace retention
- Set up trace search and visualization

### Dashboard Creation
**Agent:** `observability-engineer` (Opus)
**Skills:** `grafana-dashboards`
**Tasks:**
- Deploy Grafana
- Create dashboard structure
- **System Dashboards:**
  - Infrastructure overview
  - Kubernetes cluster health
  - Node metrics
  - Pod metrics
  - Network metrics

- **Application Dashboards:**
  - Service health overview
  - Request rate and latency
  - Error rates and types
  - Database performance
  - Cache performance
  - API endpoint metrics

- **Business Dashboards:**
  - User activity metrics
  - Feature usage
  - Conversion metrics
  - Custom business KPIs

### Alerting Configuration
**Agent:** `observability-engineer` (Opus)
**Skills:** `slo-implementation`
**Tasks:**
- Configure alerting system (Alertmanager, PagerDuty)
- Define alert rules
  - Service availability alerts
  - Error rate thresholds
  - Latency degradation
  - Resource exhaustion
  - Security events
  - Database issues
  - External dependency failures

- Configure alert routing
- Set up alert grouping
- Implement alert suppression
- Configure alert escalation
- Add alert runbooks
- Set up on-call rotation
- Configure alert notifications (email, Slack, PagerDuty)

### SLO/SLI Implementation
**Agent:** `observability-engineer` (Opus)
**Skills:** `slo-implementation`
**Tasks:**
- Define Service Level Indicators (SLIs)
  - Availability
  - Latency (p50, p95, p99)
  - Error rate
  - Throughput

- Define Service Level Objectives (SLOs)
  - Target percentages
  - Measurement windows
  - Error budgets

- Implement SLO monitoring
- Create SLO dashboards
- Configure SLO alerts
- Implement error budget tracking
- Document SLO policies

## Phase 5: Security Infrastructure

**Parallel Agent Execution:**

### Secrets Management
**Agent:** `deployment-engineer` (Sonnet)
**Skills:** `secrets-management`
**Tasks:**
- Deploy secrets management solution (Vault, AWS Secrets Manager)
- Implement secret rotation
- Configure access policies
- Integrate with applications
- Add audit logging
- Document secret management procedures

### Security Scanning
**Agent:** `security-auditor` (Opus)
**Skills:** `sast-configuration`
**Tasks:**
- Integrate SAST tools in CI/CD
- Add dependency vulnerability scanning
- Implement container image scanning
- Configure IaC security scanning
- Add secret detection in code
- Implement compliance scanning
- Configure security reporting

### Network Security
**Agent:** `network-engineer` (Sonnet)
**Tasks:**
- Configure firewalls and security groups
- Implement VPC peering (if multi-VPC)
- Set up VPN access
- Configure WAF (Web Application Firewall)
- Implement DDoS protection
- Set up network monitoring
- Configure SSL/TLS termination

## Phase 6: Backup & Disaster Recovery

**Agent:** `database-admin` (Sonnet)
**Tasks:**
- Configure automated backups
  - Database backups
  - Application state backups
  - Configuration backups
  - Infrastructure state backups

- Implement backup retention policies
- Set up backup monitoring
- Configure backup encryption
- Test backup restoration
- Document recovery procedures
- Define Recovery Time Objective (RTO)
- Define Recovery Point Objective (RPO)
- Create disaster recovery runbooks

## Phase 7: Auto-Scaling & Resource Management

**Agent:** `cloud-architect` (Opus)
**Skills:** `cost-optimization`
**Tasks:**
- Configure horizontal pod autoscaling (HPA)
- Implement cluster autoscaling
- Set up vertical pod autoscaling (VPA)
- Configure database auto-scaling
- Implement resource quotas and limits
- Add resource requests optimization
- Configure cost monitoring
- Implement resource tagging
- Add cost allocation tracking
- Optimize resource utilization

## Phase 8: Documentation & Knowledge Transfer

**Agent:** `docs-architect` (Opus)
**Tasks:**
- **Infrastructure Documentation:**
  - Architecture diagrams
  - Network topology
  - Component inventory
  - Resource naming conventions
  - Environment configurations

- **Operations Documentation:**
  - Deployment procedures
  - Rollback procedures
  - Incident response runbooks
  - Troubleshooting guides
  - On-call procedures
  - Escalation procedures

- **Developer Documentation:**
  - Local development setup
  - CI/CD usage guide
  - Deployment guide
  - Monitoring guide
  - Debugging guide
  - Contributing guidelines

## Phase 9: Testing & Validation

**Parallel Agent Execution:**

### Infrastructure Testing
**Agent:** `test-automator` (Sonnet)
**Tasks:**
- Implement infrastructure tests (Terratest)
- Test deployment pipelines
- Validate rollback procedures
- Test auto-scaling
- Validate monitoring and alerting
- Test disaster recovery
- Validate security configurations
- Test network connectivity

### Chaos Engineering
**Agent:** `performance-engineer` (Opus)
**Tasks:**
- Implement chaos experiments
- Test pod/container failures
- Test node failures
- Test network partitions
- Test resource exhaustion
- Test dependency failures
- Document chaos test results
- Improve resilience based on findings

## Execution Protocol

**Token Budget Management:**
- Use `.venv` for all Python tools
- Respect ignored directories
- Focus on critical infrastructure components
- Use efficient configuration generation
- Maintain context efficiency per CLAUDE.md

**Autonomy Requirements:**
- Agents autonomously design infrastructure
- Automated pipeline generation
- Self-directed monitoring setup
- Autonomous validation and testing
- Human intervention for infrastructure approval and production deployment

**Quality Gates:**
- CI/CD pipelines functional
- Infrastructure provisioned successfully
- Monitoring and alerting operational
- Security measures implemented
- Documentation complete

**Safety Protocols:**
- Test in non-production first
- Validate infrastructure changes
- Implement gradual rollout
- Maintain rollback capability
- Monitor during deployment

## Deliverables

**Mandatory Outputs:**

1. **Infrastructure Report** (Single consolidated file)
   - Location: `.claude/summaries/`
   - Naming: `YYYY-MM-DD_HH-MM_session-NNN.md`
   - Contents:
     - Infrastructure architecture overview
     - CI/CD pipeline design and implementation
     - Monitoring and observability setup
     - Security measures implemented
     - Cost analysis and optimization
     - Testing and validation results
     - Disaster recovery procedures
     - Operational runbooks
     - Future improvements

2. **Infrastructure Code:**
   - Terraform configurations
   - Kubernetes manifests
   - Helm charts
   - CI/CD pipeline definitions
   - Monitoring configurations

3. **Configuration Files:**
   - Environment configurations
   - Secret management setup
   - Deployment configurations
   - Monitoring and alerting rules

4. **Documentation:**
   - Architecture diagrams
   - Operations documentation
   - Developer guides
   - Runbooks and procedures

5. **Context Updates** (Mandatory per CLAUDE.md)
   - Update project-context.md and project-context.json
   - Save session-context to `.claude/context/sessions/completed/`

## Success Criteria

**DevOps infrastructure is complete when:**
- ✓ CI/CD pipelines functional for all environments
- ✓ Infrastructure provisioned and validated
- ✓ Monitoring and alerting operational
- ✓ Logging and tracing functional
- ✓ Security measures implemented
- ✓ Backup and disaster recovery configured
- ✓ Auto-scaling operational
- ✓ Documentation complete
- ✓ Team trained on infrastructure
- ✓ Context saved per CLAUDE.md

## Usage Examples

```bash
# Basic invocation
/devops-infrastructure

# With specific focus
/devops-infrastructure --focus ci-cd

# With specific cloud provider
/devops-infrastructure --provider aws

# Natural language alternative
"Set up complete DevOps infrastructure with CI/CD pipelines and monitoring"
```

## Model Orchestration Pattern

```
Phase 1 (Planning): Opus (cloud-architect)
Phase 2 (CI/CD): Sonnet (deployment-engineer)
Phase 3 (IaC): Sonnet (terraform-specialist) + Opus (kubernetes-architect)
Phase 4 (Observability): Opus (observability-engineer)
Phase 5 (Security): Opus (security-auditor) + Sonnet (deployment-engineer, network-engineer)
Phase 6 (Backup): Sonnet (database-admin)
Phase 7 (Auto-scaling): Opus (cloud-architect)
Phase 8 (Documentation): Opus (docs-architect)
Phase 9 (Testing): Sonnet (test-automator) + Opus (performance-engineer)
```

**Rationale:** Infrastructure architecture and observability design require Opus for deep reasoning, while implementation and automation leverage Sonnet for efficiency.

---

**Invocation:** `/devops-infrastructure [--focus AREA] [--provider CLOUD]`

**Estimated Completion:** 90-180 minutes depending on infrastructure complexity

**Token Budget:** Optimized with modular infrastructure and parallel agent execution
