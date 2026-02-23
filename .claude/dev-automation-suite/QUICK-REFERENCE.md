# Quick Reference: Development Automation Prompts
version: 1.0.0
date: 2025-12-04

---

## Overview

This directory contains a **production-grade prompt suite** for autonomous, multi-agent development workflows in the MyLocalFoodie / Le Repertoire project.

**Total Prompts**: 11 (10 core workflow + 1 planning doc)

---

## Visual Workflow Map

```mermaid
graph TD
    Start([New Session]) --> 00[00-foundation<br/>Hook & Context Bootstrap<br/>⏱️ 5-10 min]

    00 --> Decision1{New<br/>Feature?}
    Decision1 -->|Yes| 01[01-requirements<br/>Scope Orchestration<br/>⏱️ 10-15 min]
    Decision1 -->|No - Bug/Error| ST-error[ST-logs-error<br/>Error Resolution<br/>⏱️ 5-30 min]

    01 --> 02[02-architecture<br/>Design Blueprint<br/>⏱️ 20-30 min]
    02 --> 03[03-scaffolding<br/>Registry Integration<br/>⏱️ 15-25 min]

    03 --> Parallel{Split<br/>Work?}
    Parallel -->|Backend/AI| 04[04-backend-ai-impl<br/>Implementation Loop<br/>⏱️ 30-60 min/slice]
    Parallel -->|Frontend| 05[05-frontend-ux-impl<br/>Implementation Loop<br/>⏱️ 30-60 min/slice]

    04 --> Check1{AI Chat<br/>Feature?}
    Check1 -->|Yes| ST-chat[ST-ai-chat-builder<br/>Chat Feature Build<br/>⏱️ 45-90 min]
    Check1 -->|No| Merge1
    ST-chat --> Merge1
    05 --> Merge1

    Merge1[Merge Implementations] --> 06[06-testing<br/>Quality Gates<br/>⏱️ 30-45 min]
    06 --> 07[07-security<br/>Hardening & Compliance<br/>⏱️ 30-60 min]
    07 --> 08[08-observability<br/>Performance Ops<br/>⏱️ 20-40 min]
    08 --> 09[09-docs-release<br/>Runbooks & Release<br/>⏱️ 30-45 min]

    09 --> End([Feature Complete])

    ST-error -.->|After Fix| 04
    ST-error -.->|After Fix| 05

    06 -->|Failures| ST-error

    style 00 fill:#e1f5ff
    style 01 fill:#e1f5ff
    style 02 fill:#fff4e1
    style 03 fill:#fff4e1
    style 04 fill:#e8f5e9
    style 05 fill:#e8f5e9
    style 06 fill:#fce4ec
    style 07 fill:#fce4ec
    style 08 fill:#f3e5f5
    style 09 fill:#f3e5f5
    style ST-error fill:#ffebee
    style ST-chat fill:#e0f2f1
```

**Color Legend**:
- 🔵 Blue: Foundation & Planning
- 🟡 Yellow: Design & Structure
- 🟢 Green: Implementation
- 🔴 Pink: Quality & Testing
- 🟣 Purple: Ops & Release
- 🔶 Red: Error Handling
- 🔷 Teal: Specialized Features

---

## When to Use Which Prompt

### **Decision Tree**

```
START HERE
│
├─ New Session / Fresh Start?
│  └─ YES → 00-foundation-and-hooks-bootstrap.md
│
├─ New Feature / Major Initiative?
│  └─ YES → Run sequence: 01 → 02 → 03 → 04/05 → 06 → 07 → 08 → 09
│
├─ Startup Error / Import Issues?
│  └─ YES → ST-logs-error-resolution.md
│
├─ Only AI Chat Changes?
│  └─ YES → ST-ai-chat-builder-feature.md
│
├─ Database Migration?
│  └─ YES → ST-migration-and-refactor.md
│
├─ Production Incident?
│  └─ YES → ST-incident-response-and-regression-triage.md
│
├─ Hook Behavior Issues?
│  └─ YES → ST-hooks-diagnostics-and-tuning.md
│
└─ Optimizing Prompts Themselves?
   └─ YES → ST-prompt-ops-and-prompt-library-curation.md
```

---

## Core Workflow Prompts (00-09)

### **Phase 1: Foundation & Planning** 🔵

| Prompt | Purpose | When to Use | Time Est. | Token Budget |
|--------|---------|-------------|-----------|--------------|
| **00-foundation** | Bootstrap session, validate hooks, load docs | **Always** at start of new major work | 5-10 min | 15,000 |
| **01-requirements** | Define scope, requirements, acceptance criteria | New feature, refactor, or initiative | 10-15 min | 12,000 |

### **Phase 2: Design & Structure** 🟡

| Prompt | Purpose | When to Use | Time Est. | Token Budget |
|--------|---------|-------------|-----------|--------------|
| **02-architecture** | Design APIs, data models, flows, AI integration | After scope is clear, before coding | 20-30 min | 20,000 |
| **03-scaffolding** | Create modules, blueprints, registries, stubs | After design approved, before implementation | 15-25 min | 15,000 |

### **Phase 3: Implementation** 🟢

| Prompt | Purpose | When to Use | Time Est. | Token Budget |
|--------|---------|-------------|-----------|--------------|
| **04-backend-ai** | Implement backend services, APIs, AI/LLM flows | When backend/AI logic is needed | 30-60 min/slice | 25,000/slice |
| **05-frontend-ux** | Implement UI, components, routes, UX flows | When frontend changes are needed | 30-60 min/slice | 25,000/slice |

**Implementation Notes**:
- Run 04 and 05 **in parallel** if both are needed
- Work in **slices**: 1-3 endpoints or 1-2 components per session
- Can iterate multiple times (04a, 04b, 04c...) for complex features

### **Phase 4: Quality & Security** 🔴

| Prompt | Purpose | When to Use | Time Est. | Token Budget |
|--------|---------|-------------|-----------|--------------|
| **06-testing** | Generate tests, run quality gates, validate coverage | After implementation is stable | 30-45 min | 20,000 |
| **07-security** | Security hardening, threat modeling, compliance | After tests pass, before declaring "ready" | 30-60 min | 18,000 |

### **Phase 5: Operations & Release** 🟣

| Prompt | Purpose | When to Use | Time Est. | Token Budget |
|--------|---------|-------------|-----------|--------------|
| **08-observability** | Add logging, metrics, tracing, dashboards, alerts | After security hardening | 20-40 min | 15,000 |
| **09-docs-release** | Generate docs, release notes, runbooks | Final step before deployment | 30-45 min | 18,000 |

---

## Specialized Task Prompts (ST-*)

| Prompt | Purpose | When to Use | Time Est. | Token Budget |
|--------|---------|-------------|-----------|--------------|
| **ST-logs-error** | Diagnose and fix startup/runtime errors | Errors in logs, failed imports, registry issues | 5-30 min | 12,000 |
| **ST-ai-chat-builder** | Build/enhance AI chat features with personas | Adding or changing AI chat experiences | 45-90 min | 30,000 |
| **ST-hooks-diagnostics** | Debug and tune hook behaviors | Hooks timing out, blocking unexpectedly | 15-30 min | 10,000 |
| **ST-migration-refactor** | Safe DB/code migrations with rollback plans | Schema changes, framework upgrades, refactors | 60-120 min | 25,000 |
| **ST-incident-response** | Triage production incidents, root cause analysis | Production issues, severe regressions | 30-90 min | 20,000 |
| **ST-prompt-ops** | Curate and optimize prompts, token discipline | Periodic maintenance of prompt suite | 30-60 min | 15,000 |

---

## Common Scenarios

### **Scenario 1: New Feature from Scratch**

```bash
# Full workflow (4-6 hours total)
1. 00-foundation              # 10 min
2. 01-requirements            # 15 min
3. 02-architecture            # 30 min
4. 03-scaffolding             # 20 min
5. 04-backend-ai (2-3 slices) # 90 min
6. 05-frontend-ux (1-2 slices)# 60 min
7. 06-testing                 # 40 min
8. 07-security                # 45 min
9. 08-observability           # 30 min
10. 09-docs-release           # 40 min
```

### **Scenario 2: Bug Fix / Error Resolution**

```bash
# Fast path (15-45 minutes)
1. ST-logs-error              # 15-30 min
2. 04 or 05 (targeted fix)    # 10-15 min (small slice)
3. 06-testing (regression)    # Optional: 10 min
```

### **Scenario 3: Backend-Only Change (No UI)**

```bash
# Skip frontend (3-4 hours)
1. 00-foundation              # 10 min
2. 01-requirements            # 15 min
3. 02-architecture            # 25 min
4. 03-scaffolding             # 15 min
5. 04-backend-ai              # 60 min
6. 06-testing                 # 40 min
7. 07-security                # 40 min
8. 08-observability           # 25 min
9. 09-docs-release            # 30 min
```

### **Scenario 4: Frontend-Only Change (UI Polish)**

```bash
# Skip backend (2-3 hours)
1. 00-foundation              # 10 min
2. 01-requirements            # 10 min
3. 02-architecture (minimal)  # 15 min
4. 03-scaffolding (if needed) # 10 min
5. 05-frontend-ux             # 60 min
6. 06-testing (UI tests)      # 30 min
7. 09-docs-release (user docs)# 20 min
```

### **Scenario 5: AI Chat Feature**

```bash
# AI-focused path (4-5 hours)
1. 00-foundation              # 10 min
2. 01-requirements            # 15 min
3. 02-architecture (AI focus) # 30 min
4. 03-scaffolding (personas)  # 20 min
5. ST-ai-chat-builder         # 90 min
6. 06-testing (AI tests)      # 40 min
7. 07-security (prompt injection)# 45 min
8. 08-observability (AI metrics)# 30 min
9. 09-docs-release            # 30 min
```

---

## Hook Integration Reference

### **Which Hooks Are Used in Each Prompt**

| Prompt | Prompt-Ops | Multi-Agent Quality | Session | AI Chat Builder |
|--------|------------|---------------------|---------|-----------------|
| 00-foundation | ✓ | ✓ | ✓ (all) | ✓ |
| 01-requirements | ✓ | ✓ | ✓ | - |
| 02-architecture | ✓ | ✓ | ✓ | ✓ (if AI) |
| 03-scaffolding | ✓ | ✓ | ✓ | ✓ (if AI) |
| 04-backend-ai | ✓ | ✓ | ✓ | ✓ (if AI) |
| 05-frontend-ux | ✓ | ✓ | ✓ | - |
| 06-testing | ✓ | ✓ (heavy) | ✓ | ✓ (if AI) |
| 07-security | ✓ | ✓ (heavy) | ✓ | ✓ (if AI) |
| 08-observability | ✓ | ✓ | ✓ | ✓ (if AI) |
| 09-docs-release | ✓ | ✓ (final) | ✓ | ✓ (if AI) |
| ST-logs-error | ✓ | - | - | - |
| ST-ai-chat-builder | ✓ | ✓ | ✓ | ✓ (heavy) |

**Hook Descriptions**:
- **Prompt-Ops**: UserPromptSubmit (clarity), Stop (completion gates)
- **Multi-Agent Quality**: SubagentStop (per-agent checks), Stop (final optimization)
- **Session**: SessionStart, SessionEnd, PreCompact (context management)
- **AI Chat Builder**: SessionStart, PreToolUse, PostToolUse, Stop (AI-specific quality)

---

## Token Budget Overview

### **Total Budget by Phase**

| Phase | Prompts | Total Budget | Avg per Prompt |
|-------|---------|--------------|----------------|
| Foundation & Planning | 00, 01 | 27,000 | 13,500 |
| Design & Structure | 02, 03 | 35,000 | 17,500 |
| Implementation | 04, 05 | 50,000 | 25,000 |
| Quality & Security | 06, 07 | 38,000 | 19,000 |
| Ops & Release | 08, 09 | 33,000 | 16,500 |
| **Total Core Flow** | **00-09** | **183,000** | **18,300** |

### **Specialized Tasks**

| Task | Budget | Notes |
|------|--------|-------|
| ST-logs-error | 12,000 | Fast turnaround, focused scope |
| ST-ai-chat-builder | 30,000 | Complex AI workflows |
| ST-hooks-diagnostics | 10,000 | Narrow debugging scope |
| ST-migration-refactor | 25,000 | Careful planning required |
| ST-incident-response | 20,000 | Time-sensitive, focused |
| ST-prompt-ops | 15,000 | Meta-optimization |

**Budget Management Tips**:
- Use **summaries** from 00-foundation instead of re-reading full docs
- Leverage **PreCompact** hooks for automatic context compression
- Work in **small slices** to stay under per-session limits
- Reference **previous outputs** by path, not by copying content

---

## Skip Conditions

### **When You Can Skip Prompts**

| Prompt | Skip If... |
|--------|-----------|
| 00-foundation | Resuming same session within 24 hours |
| 01-requirements | Scope already crystal clear (e.g., "fix typo in X") |
| 02-architecture | Trivial change, design obvious |
| 03-scaffolding | No new modules/routes/registries needed |
| 04-backend-ai | Feature is frontend-only |
| 05-frontend-ux | Feature is backend-only or CLI-only |
| 06-testing | Extremely low-risk change (docs-only, config tweak) |
| 07-security | Non-security-relevant change (e.g., README update) |
| 08-observability | No new runtime behavior |
| 09-docs-release | Internal/experimental change, not releasing |

**Warning**: Skipping prompts increases risk. Use judgment carefully, and always run **06-testing** for production changes.

---

## Multi-Agent Orchestration

### **Primary Agents by Prompt**

| Prompt | Primary Agents | Model |
|--------|----------------|-------|
| 00-foundation | context-manager, prompt-engineer, docs-architect | Sonnet/Opus |
| 01-requirements | backend-architect, frontend-developer, prompt-engineer | Opus |
| 02-architecture | backend-architect, database-architect, frontend-developer | Opus |
| 03-scaffolding | python-pro, backend-architect | Sonnet |
| 04-backend-ai | python-pro, ai-engineer, backend-architect | Sonnet/Opus |
| 05-frontend-ux | frontend-developer, ui-ux-designer | Sonnet |
| 06-testing | test-automator, code-reviewer, security-auditor | Sonnet/Opus |
| 07-security | security-auditor, backend-security-coder, frontend-security-coder | Opus |
| 08-observability | observability-engineer, performance-engineer | Sonnet/Opus |
| 09-docs-release | docs-architect, api-documenter, tutorial-engineer | Sonnet |

**Model Selection**:
- **Opus**: Complex reasoning, architecture, security, critical decisions
- **Sonnet**: Implementation, testing, operations, documentation
- **Haiku**: Fast reference, simple operations (not used in core prompts)

---

## Best Practices

### **Do's** ✅

1. **Always start with 00-foundation** for new sessions
2. **Work in slices** during implementation (04, 05)
3. **Let hooks guide you** - if a hook blocks, there's usually a good reason
4. **Use parallel agents** where safe (e.g., testing + security review)
5. **Reference, don't copy** - point to previous outputs by path
6. **Validate incrementally** - don't wait until the end
7. **Document TODOs** clearly with tags like `[TODO-06]` for later prompts
8. **Trust the quality gates** - multi-agent Stop hooks are your safety net

### **Don'ts** ❌

1. **Don't skip 00-foundation** unless you're 100% certain context is fresh
2. **Don't batch multiple features** - one feature/epic per 00-09 cycle
3. **Don't ignore hook feedback** - it's there for a reason
4. **Don't work without tests** - 06-testing should never be optional for prod code
5. **Don't skip security** - 07-security catches issues before they ship
6. **Don't forget observability** - you can't fix what you can't see
7. **Don't release without docs** - 09-docs-release protects future you
8. **Don't exceed token budgets** - they're designed for optimal performance

---

## Troubleshooting

### **Common Issues**

| Issue | Solution | Relevant Prompt |
|-------|----------|-----------------|
| Hook timeout during Stop | Check .claude/status/ for stuck agents | ST-hooks-diagnostics |
| Import errors after scaffolding | Run ST-logs-error to diagnose | ST-logs-error |
| Tests failing unexpectedly | Review 06-testing output, check for missing fixtures | 06-testing |
| Security scan false positives | Document exceptions in 07-security output | 07-security |
| Token budget exceeded | Use PreCompact hook, reduce active context | 00-foundation |
| Unclear requirements | Re-run 01-requirements with more specificity | 01-requirements |
| Hook blocking prompt submission | Refine prompt clarity, add success criteria | All prompts |

### **Emergency Procedures**

**If Everything Breaks**:
1. Save current session state to `.claude/context/emergency-backup-YYYY-MM-DD.md`
2. Run **00-foundation** fresh
3. Load minimal context for the specific problem
4. Use **ST-logs-error** for diagnosis
5. Resume from last known good state

---

## File Locations

### **Prompt Files**
- `.claude/prompts/*.md` - All prompt files
- `.claude/prompts/QUICK-REFERENCE.md` - This file
- `.claude/prompts/TOKEN-BUDGET-GUIDE.md` - Detailed token budgets

### **Context & State**
- `.claude/context/` - Session summaries and knowledge sketches
- `.claude/status/` - Prompt completion markers and checkpoints
- `.claude/reports/` - Multi-agent quality reports

### **Documentation**
- `CLAUDE.md` - Master project reference
- `docs/` - Architecture, usage, agents, skills, plugins, commands

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2025-12-04 | Initial release |

---

## Quick Tips

💡 **Pro Tips**:
- Use `Ctrl+F` to search this file for scenarios
- Bookmark the workflow diagram for visual guidance
- Keep token budgets visible while working
- Review hook expectations before each prompt
- Use ST-* prompts liberally for targeted work

📚 **Learn More**:
- Read `CLAUDE.md` for full project context
- Check `docs/agents.md` for agent capabilities
- Review `docs/hooks-reference.md` for hook details
- See `docs/commands.md` for slash command reference

---

**Last Updated**: 2025-12-04
**Maintained By**: Development Automation Team
**Feedback**: Submit issues or suggestions via project channels
