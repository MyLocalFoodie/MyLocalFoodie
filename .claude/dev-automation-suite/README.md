# Development Automation Prompt Suite

**Version**: 1.0.0
**Last Updated**: 2025-12-04
**Status**: Production Ready ✅

---

## Overview

This directory contains a **world-class, production-grade prompt suite** for autonomous, multi-agent development workflows in the MyLocalFoodie / Le Repertoire project.

The suite enables:

- 🤖 **Multi-agent orchestration** across 81 specialized agents
- 🔗 **Hook-aware workflows** integrating prompt-ops, multi-agent quality, and AI Chat Builder
- 💰 **Token-efficient operations** with comprehensive budget tracking
- 🎯 **Phase-based development** from requirements through release
- 🔧 **Specialized task handling** for errors, migrations, incidents, and AI features

---

## Quick Start

### **New to This Suite?**

1. **Read this README** (you are here) - 5 minutes
2. **Review** [QUICK-REFERENCE.md](./QUICK-REFERENCE.md) - 10 minutes
3. **Scan** [TOKEN-BUDGET-GUIDE.md](./TOKEN-BUDGET-GUIDE.md) - 5 minutes
4. **Run** `00-foundation-and-hooks-bootstrap.md` to start your first session

### **Starting a New Feature?**

```mermaid
graph LR
    A[Start] --> B[00-foundation]
    B --> C[01-requirements]
    C --> D[02-architecture]
    D --> E[03-scaffolding]
    E --> F[04-backend-ai]
    E --> G[05-frontend-ux]
    F --> H[06-testing]
    G --> H
    H --> I[07-security]
    I --> J[08-observability]
    J --> K[09-docs-release]
    K --> L[Done!]
```

### **Encountered an Error?**

```bash
# Fast path for error resolution
Run: ST-logs-error-resolution.md
Time: 5-30 minutes
```

### **Need Quick Guidance?**

See the **Decision Tree** in [QUICK-REFERENCE.md](./QUICK-REFERENCE.md#decision-tree)

---

## Directory Structure

```
.claude/prompts/
├── README.md                                    # ← You are here
├── QUICK-REFERENCE.md                           # Visual guide, decision trees
├── TOKEN-BUDGET-GUIDE.md                        # Detailed budget templates
│
├── Core Workflow Prompts (00-09) - Sequential
├── 00-foundation-and-hooks-bootstrap.md         # Session initialization
├── 01-requirements-and-scope-orchestration.md   # Scope definition
├── 02-architecture-and-design-blueprint.md      # Design & architecture
├── 03-feature-scaffolding-and-registry-integration.md  # Code scaffolding
├── 04-implementation-loop-backend-and-ai.md     # Backend/AI implementation
├── 05-implementation-loop-frontend-and-ux.md    # Frontend/UX implementation
├── 06-testing-and-quality-gates.md              # Testing & quality
├── 07-security-hardening-and-compliance.md      # Security hardening
├── 08-observability-and-performance-ops.md      # Ops & performance
├── 09-docs-release-and-runbooks.md              # Docs & release
│
├── Specialized Task Prompts (ST-*) - As Needed
├── ST-logs-error-resolution.md                  # Error diagnosis & fixes
├── ST-ai-chat-builder-feature.md                # AI chat features
├── ST-hooks-diagnostics-and-tuning.md           # Hook debugging
├── ST-migration-and-refactor.md                 # Safe migrations
├── ST-incident-response-and-regression-triage.md # Production incidents
├── ST-prompt-ops-and-prompt-library-curation.md # Prompt optimization
│
└── Planning & Meta
    └── automated-workflow-prompt-suite.md       # Original planning doc
```

---

## File Index

### **Essential Reference Files** 📚

| File | Purpose | When to Use |
|------|---------|-------------|
| **README.md** | Master index and getting started guide | First time, or when lost |
| **QUICK-REFERENCE.md** | Visual workflow, decision trees, scenarios | Every session start, when choosing prompts |
| **TOKEN-BUDGET-GUIDE.md** | Token budgets, tracking templates | When planning sessions, tracking usage |

### **Core Workflow Prompts (00-09)** 🔄

Run these **in sequence** for complete feature development:

| # | File | Purpose | Time | Tokens | Skip If... |
|---|------|---------|------|--------|-----------|
| **00** | foundation-and-hooks-bootstrap | Initialize session, validate hooks | 5-10 min | 15K | Resuming same session <24h |
| **01** | requirements-and-scope-orchestration | Define scope, requirements, criteria | 10-15 min | 12K | Trivial change (typo fix) |
| **02** | architecture-and-design-blueprint | Design APIs, data, flows, AI | 20-30 min | 20K | Design already obvious |
| **03** | scaffolding-and-registry-integration | Create modules, routes, registries | 15-25 min | 15K | No new structure needed |
| **04** | implementation-loop-backend-and-ai | Implement backend/AI logic | 30-60 min/slice | 25K/slice | Frontend-only change |
| **05** | implementation-loop-frontend-and-ux | Implement UI/UX | 30-60 min/slice | 25K/slice | Backend-only change |
| **06** | testing-and-quality-gates | Generate tests, quality checks | 30-45 min | 20K | Extremely low-risk (docs) |
| **07** | security-hardening-and-compliance | Security audit, threat model | 30-60 min | 18K | Non-security change |
| **08** | observability-and-performance-ops | Logging, metrics, performance | 20-40 min | 15K | No runtime behavior change |
| **09** | docs-release-and-runbooks | Documentation, release notes | 30-45 min | 18K | Internal/experimental only |

**Total for Full Flow**: 4-6 hours, ~183K tokens

### **Specialized Task Prompts (ST-\*)** 🎯

Run these **as needed** for targeted interventions:

| File | Purpose | When to Use | Time | Tokens |
|------|---------|-------------|------|--------|
| **ST-logs-error** | Diagnose startup/runtime errors | Import errors, registry issues, log errors | 5-30 min | 12K |
| **ST-ai-chat-builder** | Build AI chat features with personas | Adding/changing AI chat experiences | 45-90 min | 30K |
| **ST-hooks-diagnostics** | Debug hook behaviors | Hooks timeout, block unexpectedly | 15-30 min | 10K |
| **ST-migration-refactor** | Database/code migrations | Schema changes, framework upgrades | 60-120 min | 25K |
| **ST-incident-response** | Production incident triage | Production issues, severe regressions | 30-90 min | 20K |
| **ST-prompt-ops** | Optimize prompts, token discipline | Periodic prompt suite maintenance | 30-60 min | 15K |

---

## Common Usage Patterns

### **Pattern 1: Full Feature Development** (Most Common)

```bash
Duration: 4-6 hours
Tokens: ~150-180K

00-foundation              # Bootstrap
01-requirements            # Define scope
02-architecture            # Design
03-scaffolding             # Structure
04-backend-ai (2-3 slices) # Implement backend
05-frontend-ux (1-2 slices)# Implement UI
06-testing                 # Test & quality
07-security                # Harden
08-observability           # Ops
09-docs-release            # Document & ship
```

### **Pattern 2: Backend-Only API** (No Frontend)

```bash
Duration: 3-4 hours
Tokens: ~100-120K

00-foundation
01-requirements
02-architecture
03-scaffolding
04-backend-ai (slices)     # Main work
06-testing
07-security
08-observability
09-docs-release
# Skip 05-frontend-ux
```

### **Pattern 3: UI-Only Polish** (No Backend Changes)

```bash
Duration: 2-3 hours
Tokens: ~60-80K

00-foundation
01-requirements (minimal)
02-architecture (UI focus)
03-scaffolding (if needed)
05-frontend-ux (slices)    # Main work
06-testing (UI tests)
09-docs-release (user docs)
# Skip 04, 07, 08
```

### **Pattern 4: Bug Fix / Error Resolution** (Fast Track)

```bash
Duration: 15-45 minutes
Tokens: ~15-30K

ST-logs-error              # Diagnose & fix
04 or 05 (targeted)        # Small impl fix
06-testing (regression)    # Optional validation
```

### **Pattern 5: AI Chat Feature** (Specialized)

```bash
Duration: 4-5 hours
Tokens: ~140-160K

00-foundation
01-requirements
02-architecture (AI focus)
03-scaffolding (personas)
ST-ai-chat-builder         # Specialized AI work
06-testing (AI tests)
07-security (prompt injection)
08-observability (AI metrics)
09-docs-release
```

---

## Key Concepts

### **Multi-Agent Orchestration** 🤖

Each prompt orchestrates specialized agents:

- **Opus agents** (complex reasoning): architecture, security, design
- **Sonnet agents** (implementation): coding, testing, operations
- **Haiku agents** (fast tasks): references, simple operations

Example from `06-testing-and-quality-gates.md`:

```markdown
Core Agents:
- test-automator (Sonnet) - Generate tests
- code-reviewer (Opus) - Review quality
- security-auditor (Opus) - Find vulnerabilities
```

### **Hook Integration** 🔗

Every prompt respects and leverages the hook ecosystem:

- **Prompt-Ops Hooks**: Enforce prompt clarity and completion criteria
- **Multi-Agent Quality Hooks**: Validate subagent outputs and final results
- **Session Hooks**: Manage context and lifecycle
- **AI Chat Builder Hooks**: AI-specific quality gates

See [QUICK-REFERENCE.md - Hook Integration Matrix](./QUICK-REFERENCE.md#hook-integration-reference)

### **Token Budgeting** 💰

Prompts have allocated budgets to ensure efficiency:

- **Session total**: 183K tokens for full 00-09 flow
- **Per-prompt budgets**: 10K-30K depending on complexity
- **Safety buffer**: 17K tokens for unexpected needs

See [TOKEN-BUDGET-GUIDE.md](./TOKEN-BUDGET-GUIDE.md) for detailed breakdowns and tracking templates.

### **Slice-Based Implementation** 🍰

Implementation prompts (04, 05) work in small slices:

- **Small slice**: 1 endpoint, simple logic (~15K tokens)
- **Medium slice**: 2-3 endpoints, moderate complexity (~20K tokens)
- **Large slice**: Complex logic, AI integration (~25K tokens)

**Rule**: If a slice exceeds 25K tokens, split it further.

---

## How Prompts Work Together

### **Context Flow** (Information Handoff)

```
00-foundation
└─> Creates: Session Knowledge Sketch
    └─> Used by: All subsequent prompts

01-requirements
└─> Creates: Scope Capsule, Acceptance Criteria
    └─> Used by: 02-09

02-architecture
└─> Creates: Design Blueprint
    └─> Used by: 03-09

03-scaffolding
└─> Creates: File Structure, Registries
    └─> Used by: 04-05

04-backend-ai + 05-frontend-ux
└─> Creates: Implementation Summaries
    └─> Used by: 06-09

06-testing
└─> Creates: Test Results, Quality Report
    └─> Used by: 07-09

07-security
└─> Creates: Risk Register, Security Posture
    └─> Used by: 08-09

08-observability
└─> Creates: Ops Readiness Report
    └─> Used by: 09

09-docs-release
└─> Creates: Final Documentation Package
    └─> End of flow
```

### **Hook Checkpoints** (Quality Gates)

```
Every Prompt:
├─ UserPromptSubmit Hook
│  └─ Validates: Clarity, safety, feasibility
├─ SubagentStop Hook(s)
│  └─ Validates: Per-agent outputs
└─ Stop Hook
   └─ Validates: Completion criteria met

Special Checkpoints:
├─ 06-testing: Heavy multi-agent quality validation
├─ 07-security: Security-specific stop conditions
└─ 09-docs-release: Final release-readiness gate
```

---

## Best Practices

### **Do's** ✅

1. ✅ **Always start with 00-foundation** for new sessions
2. ✅ **Use QUICK-REFERENCE.md** to choose the right prompt
3. ✅ **Track tokens** using TOKEN-BUDGET-GUIDE templates
4. ✅ **Work in slices** during implementation (04, 05)
5. ✅ **Let hooks guide you** - they're your safety net
6. ✅ **Reference by path**, don't copy full content
7. ✅ **Document TODOs** clearly with tags ([TODO-06], [TODO-07])
8. ✅ **Use ST-* prompts** liberally for targeted work

### **Don'ts** ❌

1. ❌ **Don't skip 00-foundation** unless context is 100% fresh
2. ❌ **Don't ignore hook feedback** - it catches issues early
3. ❌ **Don't batch multiple features** - one feature per 00-09 cycle
4. ❌ **Don't skip testing** (06) for production code
5. ❌ **Don't skip security** (07) for user-facing features
6. ❌ **Don't exceed token budgets** - they're optimized
7. ❌ **Don't work without observability** (08) - you can't fix what you can't see
8. ❌ **Don't release without docs** (09) - protect future you

---

## Troubleshooting

### **"Which prompt should I use?"**

→ See [QUICK-REFERENCE.md - Decision Tree](./QUICK-REFERENCE.md#decision-tree)

### **"I'm running out of tokens"**

→ See [TOKEN-BUDGET-GUIDE.md - Emergency Budget Procedures](./TOKEN-BUDGET-GUIDE.md#emergency-budget-procedures)

### **"Hooks are blocking my prompts"**

→ Refine your prompt for clarity, add explicit success criteria, or see `ST-hooks-diagnostics-and-tuning.md`

### **"Tests are failing after implementation"**

→ Run `ST-logs-error-resolution.md` to diagnose, then return to `06-testing-and-quality-gates.md`

### **"I need to skip a prompt"**

→ Check the "Skip If..." column in the File Index above, but use caution

### **"Session was interrupted"**

→ Check `.claude/status/` for last completed prompt, load context from `.claude/context/`, resume at next prompt

---

## Maintenance & Updates

### **Version Control**

- **Current Version**: 1.0.0
- **Versioning**: Semantic versioning (MAJOR.MINOR.PATCH)
  - **MAJOR**: Breaking changes to prompt structure
  - **MINOR**: New sections, significant enhancements
  - **PATCH**: Clarifications, typo fixes, examples

### **When to Update Prompts**

- **Monthly**: Review examples, update with lessons learned
- **Quarterly**: Version bump, major enhancements
- **Per Release**: Update hook references if settings change
- **As Needed**: Add new ST-* prompts for emerging patterns

### **Feedback & Improvements**

Found an issue or have a suggestion?

1. Document it in `.claude/context/prompt-feedback.md`
2. Run `ST-prompt-ops-and-prompt-library-curation.md` for meta-optimization
3. Submit through project channels if applicable

---

## Related Documentation

### **Project Documentation**

- [CLAUDE.md](../../CLAUDE.md) - Master project reference
- [docs/architecture.md](../../docs/architecture.md) - System architecture
- [docs/usage.md](../../docs/usage.md) - Usage patterns
- [docs/agents.md](../../docs/agents.md) - Agent capabilities (81 agents)
- [docs/agent-skills.md](../../docs/agent-skills.md) - Skill modules (24 skills)
- [docs/plugins.md](../../docs/plugins.md) - Plugin ecosystem (39 plugins)
- [docs/commands.md](../../docs/commands.md) - Slash commands reference

### **Hook Documentation**

- [docs/Hooks-reference.md](../../docs/Hooks-reference.md) - Hook system overview
- [docs/claude-code-hooks.md](../../docs/claude-code-hooks.md) - Hook implementation
- [docs/claude-code-settings.md](../../docs/claude-code-settings.md) - Settings & permissions

### **Context & State Files**

- `.claude/context/` - Session summaries and knowledge sketches
- `.claude/status/` - Prompt completion markers
- `.claude/reports/` - Multi-agent quality reports

---

## Quick Tips

💡 **Getting Started**:

- New to the suite? Read this README, then QUICK-REFERENCE
- Starting a feature? Begin with 00-foundation
- Hit an error? Use ST-logs-error first

📊 **Efficiency**:

- Use summaries, not full content
- Reference by path: `.claude/context/feature-X.md`
- Work in slices to stay within budgets
- Let PreCompact hooks do the work

🔍 **Navigation**:

- Use `Ctrl+F` in QUICK-REFERENCE for scenarios
- Bookmark the workflow diagram
- Keep TOKEN-BUDGET-GUIDE open while working

🎯 **Quality**:

- Trust the hooks - they catch issues early
- Never skip testing (06) or security (07) for production
- Document TODOs clearly for future prompts
- Use multi-agent quality gates as your safety net

---

## FAQ

### **Q: Can I run prompts out of order?**

**A**: ST-* prompts can run anytime. Core prompts (00-09) are designed sequentially, but you can skip some (see "Skip If..." column). However, **always run 00-foundation** to start a session.

### **Q: How long does a full 00-09 cycle take?**

**A**: Typically 4-6 hours for a complete feature, depending on complexity. See [QUICK-REFERENCE.md - Common Scenarios](./QUICK-REFERENCE.md#common-scenarios) for detailed breakdowns.

### **Q: What if I exceed my token budget?**

**A**: See [TOKEN-BUDGET-GUIDE.md - Emergency Budget Procedures](./TOKEN-BUDGET-GUIDE.md#emergency-budget-procedures). Usually involves aggressive context compression, referencing instead of copying, and potentially splitting work across sessions.

### **Q: Can I use these prompts for other projects?**

**A**: Yes, but you'll need to:

1. Update references to MyLocalFoodie / Le Repertoire
2. Adjust hook configurations to match your setup
3. Modify agent/plugin references to what's available
4. Adapt architecture patterns to your system

### **Q: How do I know if a prompt succeeded?**

**A**: Each prompt has:

- **Evaluation Criteria** section (what success looks like)
- **Reasoning Checklist** (self-verification)
- **Hook-enforced Stop conditions** (quality gates)

Check all three to determine success.

### **Q: What's the difference between this and slash commands?**

**A**:

- **Prompts (this suite)**: Detailed, step-by-step workflows for complete phases
- **Slash commands** (`/autonomous-dev-workflow`, etc.): Quick invocations of multi-agent workflows
- **Relationship**: Prompts often invoke slash commands as part of their workflow

Use prompts when you want **detailed control and visibility**. Use slash commands for **fast, automated execution**.

---

## Statistics

### **Prompt Suite Metrics**

| Metric | Value |
|--------|-------|
| Core Workflow Prompts | 10 (00-09) |
| Specialized Task Prompts | 6 (ST-*) |
| Reference Documents | 3 |
| Total Files | 19 |
| Total Estimated Tokens (Full Flow) | ~183,000 |
| Estimated Time (Full Flow) | 4-6 hours |
| Agents Orchestrated | 83 |
| Plugins Leveraged | 39 |
| Skills Available | 25 |

### **Coverage**

- ✅ **Foundation & Planning**: 00, 01
- ✅ **Design & Architecture**: 02, 03
- ✅ **Implementation**: 04, 05
- ✅ **Quality Assurance**: 06
- ✅ **Security**: 07
- ✅ **Operations**: 08
- ✅ **Documentation**: 09
- ✅ **Specialized Tasks**: ST-* (6 prompts)

---

## Getting Help

### **In-Session Help**

- **Stuck on a prompt?** Check its "Reasoning Checklist" section
- **Hook blocking you?** Read the "Hook Expectations" section in that prompt
- **Budget concerns?** See TOKEN-BUDGET-GUIDE.md

### **General Help**

- **Can't decide which prompt?** See QUICK-REFERENCE.md Decision Tree
- **Want to see examples?** Check QUICK-REFERENCE.md Common Scenarios
- **Need deep context?** Read CLAUDE.md and docs/ references

### **Advanced Help**

- **Meta-optimization?** Run ST-prompt-ops-and-prompt-library-curation.md
- **Hook issues?** Run ST-hooks-diagnostics-and-tuning.md
- **Incident?** Run ST-incident-response-and-regression-triage.md

---

## Acknowledgments

This prompt suite was designed to work seamlessly with:

- **Claude Code**: Anthropic's official CLI for Claude
- **Hook Ecosystem**: Multi-layer quality and safety system
- **Multi-Agent Orchestration**: 83 specialized agents across 39 plugins
- **Le Repertoire Architecture**: Registry-driven, production-grade patterns

---

## License & Usage

These prompts are part of the MyLocalFoodie / Le Repertoire project.

**Internal Use**: ✅ Encouraged
**Modification**: ✅ Adapt to your needs
**Sharing**: Check project guidelines

---

**Last Updated**: 2025-12-04
**Version**: 1.0.0
**Maintained By**: Development Automation Team
**Status**: Production Ready ✅

---

## Appendix: File Summary Table

| File | Type | Lines | Sections | Status |
|------|------|-------|----------|--------|
| README.md | Index | - | 15+ | ✅ Current |
| QUICK-REFERENCE.md | Reference | ~500 | 13 | ✅ Current |
| TOKEN-BUDGET-GUIDE.md | Reference | ~900 | 6 | ✅ Current |
| 00-foundation-and-hooks-bootstrap.md | Prompt | ~265 | 11 | ✅ Reviewed |
| 01-requirements-and-scope-orchestration.md | Prompt | ~348 | 11 | ✅ Reviewed |
| 02-architecture-and-design-blueprint.md | Prompt | ~404 | 11 | ✅ Reviewed |
| 03-feature-scaffolding-and-registry-integration.md | Prompt | ~341 | 11 | ✅ Reviewed |
| 04-implementation-loop-backend-and-ai.md | Prompt | ~366 | 11 | ✅ Reviewed |
| 05-implementation-loop-frontend-and-ux.md | Prompt | ~376 | 11 | ✅ Reviewed |
| 06-testing-and-quality-gates.md | Prompt | ~384 | 11 | ✅ Reviewed |
| 07-security-hardening-and-compliance.md | Prompt | ~405 | 11 | ✅ Reviewed |
| 08-observability-and-performance-ops.md | Prompt | ~400 | 11 | ✅ Reviewed |
| 09-docs-release-and-runbooks.md | Prompt | ~418 | 11 | ✅ Reviewed |
| automated-workflow-prompt-suite.md | Planning | ~420 | 5 | ✅ Historical |

---

**End of README** | [Back to Top](#development-automation-prompt-suite)
