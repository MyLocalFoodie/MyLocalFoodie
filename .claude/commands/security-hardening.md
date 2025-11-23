---
description: Comprehensive security assessment and hardening workflow with automated vulnerability remediation
tags: [security, owasp, vulnerability-scanning, penetration-testing, compliance, autonomous]
---

# Security Hardening - Comprehensive Security Assessment & Remediation

Execute end-to-end security audit and automated hardening using multi-agent security specialists with complete autonomy.

## Phase 1: Context & Scope Definition

**Initial Assessment:**
1. Load project context from `.claude/context/`
2. Identify tech stack and dependencies
3. Determine security compliance requirements (SOC2, HIPAA, GDPR, PCI-DSS)
4. Map attack surface (APIs, databases, file uploads, user inputs)
5. Identify critical data flows and sensitive operations

## Phase 2: Security Scanning & Vulnerability Discovery

**Parallel Agent Execution:**

### OWASP Top 10 Vulnerability Scan
**Agent:** `security-auditor` (Opus)
**Skills:** `sast-configuration`
**Tasks:**
- **A01:2021 - Broken Access Control**
  - Scan for missing authorization checks
  - Verify RBAC implementation
  - Check for IDOR vulnerabilities
  - Validate session management

- **A02:2021 - Cryptographic Failures**
  - Identify hardcoded secrets and credentials
  - Check encryption algorithms and key management
  - Verify TLS/SSL configuration
  - Scan for plain-text sensitive data storage

- **A03:2021 - Injection Flaws**
  - SQL injection vulnerability scanning
  - NoSQL injection detection
  - Command injection analysis
  - LDAP injection checks

- **A04:2021 - Insecure Design**
  - Review threat modeling
  - Analyze security patterns
  - Check for security anti-patterns
  - Validate security requirements

- **A05:2021 - Security Misconfiguration**
  - Scan default credentials
  - Check debug mode in production
  - Verify CORS configuration
  - Review security headers

- **A06:2021 - Vulnerable Components**
  - Dependency vulnerability scanning
  - Outdated library detection
  - Known CVE identification
  - License compliance check

- **A07:2021 - Authentication Failures**
  - Password policy validation
  - Session timeout configuration
  - Multi-factor authentication review
  - Credential stuffing protections

- **A08:2021 - Data Integrity Failures**
  - Verify data validation
  - Check serialization security
  - Review CI/CD pipeline security
  - Validate software supply chain

- **A09:2021 - Logging & Monitoring Failures**
  - Audit logging completeness
  - Check for sensitive data in logs
  - Review monitoring coverage
  - Validate alerting mechanisms

- **A10:2021 - SSRF**
  - URL validation checks
  - Network segmentation review
  - DNS rebinding protections
  - Validate allow-lists

### Backend Security Analysis
**Agent:** `backend-security-coder` (Opus)
**Skills:** `auth-implementation-patterns`, `error-handling-patterns`
**Tasks:**
- API security implementation review
- Input validation and sanitization analysis
- Authentication mechanism security audit
- Authorization logic verification
- Rate limiting and throttling assessment
- API versioning and deprecation security
- GraphQL-specific security (if applicable)
- WebSocket security review
- File upload validation and storage security
- CSRF token implementation

### Frontend Security Analysis
**Agent:** `frontend-security-coder` (Opus)
**Tasks:**
- XSS vulnerability scanning (reflected, stored, DOM-based)
- Content Security Policy (CSP) implementation
- Subresource Integrity (SRI) verification
- HTTPS enforcement and mixed content detection
- Client-side data validation
- Local storage security assessment
- Third-party script security review
- Clickjacking protections (X-Frame-Options)
- Client-side routing security
- Cookie security flags (HttpOnly, Secure, SameSite)

### Mobile Security Analysis (if applicable)
**Agent:** `mobile-security-coder` (Opus)
**Tasks:**
- WebView security configuration
- Certificate pinning implementation
- Biometric authentication security
- Secure data storage (Keychain/Keystore)
- Deep link security
- Code obfuscation and tampering protection
- Root/jailbreak detection
- API key protection
- Mobile-specific OWASP checks

### Database Security Analysis
**Agent:** `database-architect` (Opus)
**Skills:** `sql-optimization-patterns`
**Tasks:**
- SQL injection vulnerability scanning
- Stored procedure security review
- Database user privilege audit
- Connection string security
- Database encryption at rest
- Backup security and retention
- Query parameterization validation
- Row-level security implementation

### Dependency Security Scan
**Agent:** `dependency-management` + automated tools
**Skills:** N/A
**Tasks:**
- Run `npm audit` / `pip-audit` / `cargo audit`
- Identify known vulnerabilities (CVEs)
- Check for outdated dependencies
- Verify dependency signature validation
- Scan for malicious packages
- Review transitive dependencies
- Generate dependency security report

## Phase 3: Threat Modeling & Risk Assessment

**Agent:** `security-auditor` (Opus)
**Tasks:**
- Create data flow diagrams (DFDs)
- Identify trust boundaries
- Enumerate potential threats using STRIDE
  - **S**poofing identity
  - **T**ampering with data
  - **R**epudiation
  - **I**nformation disclosure
  - **D**enial of service
  - **E**levation of privilege
- Calculate risk scores (likelihood × impact)
- Prioritize vulnerabilities for remediation
- Document attack vectors and exploitation scenarios

## Phase 4: Automated Remediation

**Sequential Agent Execution by Priority:**

### Critical Vulnerability Fixes (Immediate)
**Agents:** Language-specific security coders
- `backend-security-coder` (Opus)
- `frontend-security-coder` (Opus)
- `mobile-security-coder` (Opus)

**Skills:**
- `auth-implementation-patterns`
- `error-handling-patterns`
- `solidity-security` (if blockchain)

**Tasks:**
1. Fix SQL injection vulnerabilities
   - Parameterize queries
   - Use ORMs securely
   - Add input validation

2. Remediate XSS vulnerabilities
   - Implement output encoding
   - Add CSP headers
   - Sanitize user inputs

3. Fix authentication/authorization flaws
   - Implement proper RBAC
   - Add authorization checks
   - Secure session management

4. Remove hardcoded secrets
   - Move to environment variables
   - Implement secrets management
   - Add .gitignore entries

5. Fix CSRF vulnerabilities
   - Add CSRF tokens
   - Validate Origin/Referer headers
   - Implement SameSite cookies

### High Priority Security Improvements
**Tasks:**
1. Implement security headers
   - Content-Security-Policy
   - X-Content-Type-Options
   - X-Frame-Options
   - Strict-Transport-Security
   - Referrer-Policy

2. Add rate limiting and throttling
   - API rate limits
   - Login attempt throttling
   - Request size limits

3. Enhance logging and monitoring
   - Security event logging
   - Anomaly detection
   - Alert configuration

4. Implement input validation
   - Whitelist validation
   - Schema validation
   - Type checking

### Medium Priority Hardening
**Tasks:**
1. Update vulnerable dependencies
2. Implement security testing in CI/CD
3. Add security documentation
4. Configure security linters
5. Implement automated security scanning

## Phase 5: Compliance Validation

**Agent:** `security-auditor` (Opus)
**Tasks:**
- Validate against SOC2 requirements (if applicable)
- Check HIPAA compliance (if handling health data)
- Verify GDPR compliance (if handling EU data)
- Validate PCI-DSS compliance (if handling payments)
- Generate compliance checklist
- Document control implementations
- Identify compliance gaps

## Phase 6: Security Testing

**Parallel Agent Execution:**

### Automated Security Testing
**Agent:** `test-automator` (Sonnet)
**Skills:** `python-testing-patterns`, `javascript-testing-patterns`
**Tasks:**
- Generate security test cases
- Implement authentication tests
- Create authorization test suite
- Add input validation tests
- Test rate limiting and throttling
- Verify CSRF protection
- Test XSS protections
- Validate security headers

### Penetration Testing Scenarios
**Agent:** `security-auditor` (Opus)
**Tasks:**
- Document penetration test scenarios
- Create exploitation proof-of-concepts
- Validate fix effectiveness
- Re-test previously vulnerable areas
- Document test results

## Phase 7: Security Documentation

**Agent:** `docs-architect` (Opus)
**Tasks:**
- Create security architecture documentation
- Document threat model and mitigations
- Write security testing procedures
- Create incident response runbook
- Document security configuration
- Generate security best practices guide
- Create developer security guidelines

## Phase 8: Continuous Security Monitoring Setup

**Agent:** `observability-engineer` (Opus)
**Skills:** `prometheus-configuration`, `slo-implementation`
**Tasks:**
- Configure security monitoring dashboards
- Set up intrusion detection alerts
- Implement anomaly detection
- Configure SIEM integration (if applicable)
- Set up vulnerability scanning automation
- Configure dependency update automation
- Implement security metrics collection
- Define security SLOs

## Execution Protocol

**Token Budget Management:**
- Use `.venv` for all Python security tools
- Respect ignored directories
- Target specific vulnerability areas for focused analysis
- Use grep/glob for efficient code scanning
- Maintain context efficiency per CLAUDE.md

**Autonomy Requirements:**
- Agents identify and fix vulnerabilities without explicit instruction
- Automated prioritization by severity and exploitability
- Self-directed remediation using security best practices
- Autonomous validation of fixes
- Human intervention only for business logic security decisions

**Quality Gates:**
- All critical vulnerabilities must be fixed
- High priority issues addressed or documented with mitigation plan
- Security tests passing
- Compliance requirements validated
- Documentation complete

**Safety Protocols:**
- All fixes validated in non-production environment
- Rollback plan for each security change
- No breaking changes to existing functionality
- Incremental deployment with monitoring
- Backup before applying database security changes

## Deliverables

**Mandatory Outputs:**

1. **Security Report** (Single consolidated file)
   - Location: `.claude/assessments/`
   - Naming: `YYYY-MM-DD_HH-MM_security-hardening-report.md`
   - Contents:
     - Executive summary with risk scores
     - Vulnerability inventory by severity
     - Threat model and risk assessment
     - Remediation actions taken
     - Remaining issues and mitigation plans
     - Compliance status
     - Security testing results
     - Recommendations for ongoing security

2. **Code Changes**
   - Security fixes implemented in codebase
   - Security headers configuration
   - Input validation implementations
   - Authentication/authorization improvements
   - Dependency updates

3. **Security Tests**
   - Comprehensive security test suite
   - Integration with CI/CD pipeline
   - Automated vulnerability scanning configuration

4. **Context Updates** (Mandatory per CLAUDE.md)
   - Update project-context.md and project-context.json
   - Save session-context to `.claude/context/sessions/completed/`

## Success Criteria

**Security hardening is complete when:**
- ✓ Zero critical vulnerabilities remaining
- ✓ All high-priority issues fixed or mitigated
- ✓ Security headers implemented
- ✓ Authentication and authorization hardened
- ✓ Input validation comprehensive
- ✓ Dependencies updated to secure versions
- ✓ Security tests passing with ≥ 90% coverage
- ✓ Compliance requirements validated
- ✓ Security monitoring operational
- ✓ Documentation complete
- ✓ Context saved per CLAUDE.md

## Usage Examples

```bash
# Basic invocation
/security-hardening

# With specific compliance target
/security-hardening --compliance SOC2

# With specific threat model focus
/security-hardening --focus authentication

# Natural language alternative
"Perform comprehensive security audit and fix all OWASP vulnerabilities"
```

## Model Orchestration Pattern

```
Phase 1-3 (Discovery & Assessment): Opus (security-auditor, backend-security-coder, frontend-security-coder)
Phase 4 (Remediation): Opus security specialists for critical fixes
Phase 5 (Compliance): Opus (security-auditor)
Phase 6 (Testing): Sonnet (test-automator) + Opus (security-auditor)
Phase 7-8 (Docs & Monitoring): Opus (docs-architect, observability-engineer)
```

**Rationale:** Security decisions require deep reasoning and expertise, justifying Opus usage. Testing automation can use Sonnet for efficiency.

---

**Invocation:** `/security-hardening [--compliance TYPE] [--focus AREA]`

**Estimated Completion:** 30-60 minutes depending on codebase size and vulnerability count

**Token Budget:** Optimized with targeted scanning and progressive remediation
