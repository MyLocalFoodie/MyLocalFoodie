# .CLAUDE.md - Project Configuration & Orchestration

**Version:** 3.0
**Last Updated:** 2026-02-23
**Scope:** Root orchestrator and sole source of truth

---

## 1. Purpose & Identity

This file governs all Claude operations within the MyLocalFoodie project: session management, context persistence, autonomous agent usage, and operational workflows. It supersedes any conflicting instructions and enforces consistent orchestration.

**Project:** MyLocalFoodie (Le Repertoire) — a hospitality business and venue management platform built with Flask and MongoDB. Features include company/venue/employee onboarding, AI-powered chat (Maestro) with persona system, calendar management, recipe costing/search, staff directory, and menu development tools.

---

## 2. Technical Stack

### Backend
- **Framework:** Flask 2.3.2 (factory pattern via `create_app()` in `app/__init__.py`)
- **Entry Point:** `run.py` (loads .env, optional import verification, starts dev server)
- **Database:** MongoDB Atlas (replica set) via MongoEngine 0.29.1 ODM + PyMongo 4.5.0
- **Caching:** Redis 5.0.0 with LangCache integration
- **Authentication:** JWT (PyJWT 2.8.0) + Google OAuth 2.0 (GIS with server-side validation)
- **Security:** BCrypt password hashing, CSRF (Flask-WTF), CSP nonces, security headers middleware, input sanitisation, NoSQL injection prevention
- **WSGI Servers:** Gunicorn 21.2.0, Waitress 3.0.2
- **AI Providers (Primary):** Direct Anthropic API (anthropic SDK) — replaces AWS Bedrock (deprecated)
- **AI Providers (Secondary):** OpenAI API (openai 1.35.12) — retained as fallback provider
- **RAG:** MongoDB Atlas Vector Search + Agentic RAG (required architecture; replaces Bedrock Knowledge Base)
- **Embeddings:** OpenAI / VoyageAI (configurable via `MAESTRO_EMBED_PROVIDER`)
- **Async:** aiohttp 3.9.5, motor 3.3.0 (async MongoDB)

### Frontend
- **Templates:** Jinja2 (root-level `/templates/` directory)
- **Styling:** Tailwind CSS 3.4.x (built via npm, utility-first)
- **JavaScript:** Vanilla JS (root-level `/static/js/`)
- **Assets:** Root-level `/static/` (css, js, img, fonts, tw)

### Testing
- **Framework:** pytest 8.3.4 with pytest-flask, pytest-cov
- **Mocking:** mongomock 4.1.2 for MongoDB
- **Markers:** permissions, models, services, integration, slow
- **Config:** `pytest.ini` at project root

### Build & Tooling
- **CSS Build:** `npm run build:css` (Tailwind → minified output)
- **CSS Watch:** `npm run watch:css` (development mode)
- **CI Gate:** `ci/registry_gate.py` (registry validation)
- **RAG Ingest:** `rag_ingest/` (PDF conversion tooling)

---

## 3. Application Architecture

### App Factory Pattern
```
run.py → app/__init__.py:create_app() → Config → MongoDB → Redis → CSP → CSRF
  → Config Registry → Services Registry → Personas Registry
  → Blueprint Auto-Discovery (API v1 features) → Route Auto-Discovery (UI routes)
  → Fallback registrations → Error handlers → Context processors → Security headers
```

### Auto-Discovery Registries (`app/registries/`)
| Registry | Purpose | Location |
|----------|---------|----------|
| **Blueprint** | Auto-discovers and registers Flask blueprints from feature packages | `registries/blueprint/` |
| **Config** | Auto-loads configuration modules | `registries/config/` |
| **Models** | Auto-registers MongoEngine models | `registries/models/` |
| **Modules** | Discovers application modules | `registries/modules/` |
| **Personas** | Auto-loads chatbot persona definitions | `registries/personas/` |
| **Routes** | Auto-discovers UI route blueprints | `registries/routes/` |
| **Services** | Auto-loads service layer modules | `registries/services/` |
| **Utils** | Discovers utility modules | `registries/utils/` |

### API Features (`app/api/v1/features/`)
| Feature | Description | Status |
|---------|-------------|--------|
| `allergen_search` | Allergen lookup and search | Active |
| `auth` | Authentication (login, registration) | Active |
| `calendar` | Calendar management with RBAC access policy | Core ready, tests pending |
| `chatbot` | AI chat — Anthropic API (primary) + OpenAI (secondary); Bedrock deprecated | Migration required |
| `maestro` | AI persona-driven chat system with persona blueprints | Active |
| `onboarding` | Company → Venue → Employee onboarding with ID generation | Core backend ready |
| `product_search` | Product search (MongoDB-dependent) | Active |
| `recipe_coster` | Recipe costing calculations | Active |
| `recipe_search` | Recipe search (known issue: broken) | Needs fix |
| `repositories` | Repository pattern implementations | Active |
| `staff_directory` | Staff directory management | Active |
| `tags_search` | Tag-based search (MongoDB-dependent) | Active |

### UI Routes (`app/routes/`)
`allergens`, `main`, `menu_dev`, `navigation` (sidebar), `onboarding`, `recipe`, `resources`, `search`, `staff_directory`

### Models (`app/models/`)
`allergens`, `business_entities` (companies, employees, venues, locations, work areas), `calendar`, `chatbot`, `events`, `payroll`, `recipe`, `roles`, `tags`, `users`

### Services (`app/services/`)
`calendar`, `onboarding` (company, venue, employee services + ID generators), `staff_directory`

### Configuration (`app/config/`)
`auth`, `base_config.py` (Config/Dev/Testing/Production classes), `chatbot` (maestro_config), `gunicorn`, `mongo` (MongoDBManager), `payroll`, `redis_langcache`

### AI Provider Strategy (MANDATORY)

**AWS Bedrock has been abandoned.** The following provider architecture is now in effect:

| Provider | Role | Status | Notes |
|----------|------|--------|-------|
| **Anthropic API (Direct)** | Primary LLM provider | **Required — adoption in progress** | Replaces Bedrock Converse API; use `anthropic` Python SDK directly |
| **OpenAI API** | Secondary / fallback LLM provider | Retained | Existing integration via `openai 1.35.12`; used for embeddings and fallback chat |
| **AWS Bedrock** | Former primary | **Deprecated — do not extend** | Legacy code exists in `anthropic_api/services/bedrock_service.py`; to be removed |
| **MongoDB Atlas Vector Search** | RAG retrieval layer | **Required** | Replaces Bedrock Knowledge Base; vectors stored in MongoDB collections |
| **Agentic RAG** | Context retrieval + tool use | **Required architecture** | `maestro_agent.py` orchestrates retrieval, embedding, and prompt augmentation |

**Key migration directives:**
1. **All new LLM calls** MUST use the direct Anthropic API (`anthropic` SDK), not Bedrock
2. **RAG retrieval** MUST use MongoDB Atlas Vector Search (collections: `maestro_embeddings`, `maestro_embeddings_voyage`)
3. **Bedrock code** (`BedrockService`, `BedrockProvider`, boto3 Bedrock clients) is legacy — do not add new features to it
4. **OpenAI** remains available as secondary provider for chat and as an embedding provider
5. **Embedding providers** are configurable via `MAESTRO_EMBED_PROVIDER` env var (openai / voyage / hybrid)
6. **Provider selection** at runtime via `MAESTRO_DEFAULT_PROVIDER` env var or `app.config["MAESTRO_DEFAULT_PROVIDER"]`

**Provider architecture (target state):**
```
Provider Factory (app/api/v1/features/chatbot/providers/factory.py)
├── AnthropicProvider (PRIMARY) — Direct Anthropic API + MongoDB Agentic RAG
├── OpenAIProvider (SECONDARY) — OpenAI API + MongoDB Agentic RAG (existing)
└── BedrockProvider (DEPRECATED) — AWS Bedrock (legacy, do not extend)
```

**Agentic RAG pipeline (MongoDB-based):**
```
User query → Embed (OpenAI/VoyageAI) → MongoDB Atlas Vector Search
  → Retrieve top-k chunks → Build RAG system prompt
  → LLM inference (Anthropic primary / OpenAI fallback)
  → Response with source attribution
```

---

## 4. Ignored Directories

**Always exclude from operations:**
- `.venv`
- `__pycache__`
- `node_modules`

---

## 5. Virtual Environment Requirements

**All dependency and execution operations MUST use `.venv`:**

- Install all dependencies within `.venv`
- Run all tests within `.venv`
- Execute application within `.venv`
- Use `.venv/bin/python` or `.venv/bin/pip` for operations

**Example commands:**
```bash
# Install dependencies
.venv/bin/pip install <package>

# Run tests
.venv/bin/python -m pytest

# Run application
.venv/bin/python run.py

# Install all requirements
.venv/bin/pip install -r requirements.txt
```

---

## 6. Documentation Standards

**Excessive documentation production is explicitly forbidden.**

- **Single file summaries only** - Never create separate 'summary', 'changes', 'deliverables', 'reports'
- Prefix: `date_time_sessionNumber` format
- Location: `.claude/summaries/`
- Example: `2025-11-17_14-30_session-001.md`

---

## 7. Context Management & Persistence

### 7.1 Context Save/Restore Contract (MANDATORY)

```yaml
policy:
  - "At workflow start or resume: MUST run context-restore to hydrate latest state"
  - "At end-of-stage/end-of-workflow: MUST run context-save and write artifacts"
  - "No task complete until context saved; no resumed task proceeds until context restored"
```

### 7.2 Context Save Requirements

**Capture in structured form (JSON + Markdown):**

- **Project Overview** - Goals, architecture decisions, tech stack, conventions
- **Current State** - Recent features, WIP, known issues, technical debt
- **Design Decisions** - Architectural choices, patterns, security implementations
- **Code Patterns** - Conventions, abstractions, testing strategies, error handling
- **Session History** - Work completed, successful patterns, dependencies
- **Future Roadmap** - Planned features, improvements, debt to address

**Storage:**
- Directory: `.claude/context/`
- Formats: `YYYYMMDD_HHMM-project-context.md` + `YYYYMMDD_HHMM-project-context.json`
- Behaviours: Timestamped versioning, diff against previous snapshot

### 7.3 Context Restore Requirements

**At session start/resume:**
1. Auto-load latest snapshot from `.claude/context/`
2. Validate compatibility with current repository state
3. Surface conflicts if any
4. Emit brief "Restored State & Next Steps" summary

---

## 8. Session Management

### 8.1 In-Progress Sessions

Regular, concise updates to:
- `*-session-context.md`
- `*-session-context.json`

**Requirements:**
- Prefix: `date-time-sessionNumber`
- Location: `.claude/context/sessions/in-progress/`
- Example: `2025-11-17_14-30_session-001-session-context.md`

**Session Context Categories:**
- `todos` - Items to complete
- `completed` - Finished items
- `validated` - Verified items
- `next_session_recommended` - Future session items

### 8.2 Project Context Updates (MANDATORY AT SESSION END)

**At end of each session, MUST create/update:**
- `project-context.md` and `project-context.json`
- Reflect latest version, production readiness, development position
- Prefix: `date-time`
- Location: `.claude/context/`
- Example: `2025-11-17_16-00-project-context.md`

**Required content:**
- Project overview and current status
- Completed work from session
- Known issues and technical debt
- Next session priorities
- Architecture and design decisions

**No session is complete without project-context files saved to `.claude/context/`**

### 8.3 Session Completion

Move completed session contexts:
- From: `.claude/context/sessions/in-progress/`
- To: `.claude/context/sessions/completed/`

---

## 9. Session Initialisation Workflow

```
1. Run context-restore (latest .claude/context/*.md)
2. Load latest assessment (.claude/assessments/*.md)
3. Create session-context in .claude/context/sessions/in-progress/
4. Combine with project-context
5. Begin session
```

---

## 10. Token Budget Management

**Primary focus:**
- Assess only session-relevant directories, sub-directories, files
- Restore project-context and sessional-context efficiently
- Avoid loading unnecessary file contents
- Use targeted file operations (str_replace, view with ranges)

---

## 11. Agent & Plugin Orchestration

### 11.1 Available Skills (Slash Commands)

The following skills are configured in `.claude/commands/`:

| Skill | Description |
|-------|-------------|
| `/api-development-workflow` | API design through implementation, testing, documentation, deployment |
| `/autonomous-dev-workflow` | Multi-agent development with planning and build phases |
| `/code-quality-sprint` | Refactoring, testing, documentation, technical debt reduction |
| `/comprehensive-code-assessment` | Code assessment with review and automated remediation |
| `/database-migration` | Safe schema migration with zero-downtime and rollback |
| `/devops-infrastructure` | CI/CD pipelines, monitoring, observability, deployment |
| `/full-stack-feature` | End-to-end full-stack feature with multi-agent orchestration |
| `/incident-response` | Production incident triage, diagnosis, resolution, post-mortem |
| `/ml-feature-pipeline` | ML feature development from data pipeline through deployment |
| `/performance-optimization` | Database, backend, frontend, infrastructure optimisation |
| `/production-deployment` | Pre-deployment validation and readiness checks |
| `/security-hardening` | Security assessment and vulnerability remediation |
| `/web-code-assessment` | Web application code assessment with multi-agent analysis |

### 11.2 Available Plugins (`.claude/plugins/`)

35 plugin categories including: agent-orchestration, api-scaffolding, backend-development, code-refactoring, code-review-ai, comprehensive-review, context-management, database-design, debugging-toolkit, dependency-management, deployment-validation, error-diagnostics, frontend-mobile-development, full-stack-orchestration, incident-response, javascript-typescript, llm-application-dev, performance-testing-review, python-development, unit-testing, web-scripting, and others.

### 11.3 Model Selection Criteria

| Model | Use Case | Examples |
|-------|----------|----------|
| **Haiku** | Fast execution, deterministic tasks | Test generation, documentation, deployment pipelines |
| **Sonnet** | Complex reasoning, architecture | System design, security audits, code review |

### 11.4 Hybrid Orchestration Patterns

**Pattern: Planning -> Execution -> Review**
```
Sonnet: backend-architect (design)
  ->
Haiku: Generate implementation
  ->
Haiku: test-automator (tests)
  ->
Sonnet: code-reviewer (review)
```

### 11.5 Multi-Agent Workflows for Sessions

**Complex Feature Development:**
```
1. backend-architect (design API)
2. database-architect (schema design)
3. Generate implementation code
4. test-automator (comprehensive tests)
5. security-auditor (security review)
6. Context save + session update
```

**Debugging/Incident Response:**
```
1. incident-responder (diagnose)
2. debugger (fix implementation)
3. test-automator (regression tests)
4. Context save + documentation
```

---

## 12. Project Directory Structure

### Application Structure
```
MyLocalFoodie/
├── run.py                              # Application entry point
├── requirements.txt                    # Python dependencies
├── package.json                        # Node/Tailwind build config
├── tailwind.config.js                  # Tailwind CSS configuration
├── postcss.config.js                   # PostCSS configuration
├── pytest.ini                          # Test configuration
├── .env / .env.example                 # Environment configuration
├── .gitignore
├── prompt.txt                          # AI prompt reference
├── app/
│   ├── __init__.py                     # App factory (create_app)
│   ├── api/
│   │   └── v1/
│   │       ├── chatbot/                # Core chatbot (orchestrator, logger, persona loader)
│   │       │   ├── chatkit/            # ChatKit integration
│   │       │   ├── core/               # Core chatbot engine
│   │       │   ├── references/         # Persona references
│   │       │   └── services/           # Chatbot services (bedrock, health, streaming)
│   │       └── features/               # Auto-discovered feature blueprints
│   │           ├── allergen_search/
│   │           ├── auth/
│   │           ├── calendar/           # Calendar with RBAC access policy
│   │           ├── chatbot/            # Chatbot feature (Anthropic + OpenAI + Bedrock providers)
│   │           ├── maestro/            # Maestro AI personas system
│   │           ├── onboarding/         # Company/Venue/Employee onboarding
│   │           ├── product_search/
│   │           ├── recipe_coster/
│   │           ├── recipe_search/
│   │           ├── repositories/
│   │           ├── staff_directory/
│   │           └── tags_search/
│   ├── config/                         # Configuration modules
│   │   ├── base_config.py              # Config classes (Dev/Testing/Production)
│   │   ├── auth/
│   │   ├── chatbot/
│   │   ├── gunicorn/
│   │   ├── mongo/                      # MongoDBManager
│   │   ├── payroll/
│   │   └── redis_langcache/
│   ├── models/                         # MongoEngine document models
│   │   ├── allergens/
│   │   ├── business_entities/          # Companies, employees, venues, locations, work areas
│   │   ├── calendar/
│   │   ├── chatbot/
│   │   ├── events/
│   │   ├── payroll/
│   │   ├── recipe/
│   │   ├── roles/
│   │   ├── tags/
│   │   └── users/                      # Business users + DAO
│   ├── registries/                     # Auto-discovery registries
│   │   ├── blueprint/                  # Blueprint auto-registration
│   │   ├── config/
│   │   ├── models/
│   │   ├── modules/
│   │   ├── personas/                   # Chatbot persona auto-loading
│   │   ├── routes/
│   │   ├── services/
│   │   └── utils/
│   ├── routes/                         # UI route blueprints
│   │   ├── navigation/                 # Sidebar routes (home, maestro-chat)
│   │   ├── onboarding/
│   │   ├── recipe/
│   │   ├── staff_directory/
│   │   └── ...
│   ├── services/                       # Business logic services
│   │   ├── calendar/
│   │   ├── onboarding/
│   │   └── staff_directory/
│   ├── utils/                          # Utility modules
│   │   ├── auth/                       # Auth utils + decorators
│   │   ├── onboarding/                 # ACN validation, ID mappings, role mappings
│   │   ├── security/                   # CSP, password manager
│   │   ├── validation/                 # Input validators, MongoDB sanitisation
│   │   └── ...
│   ├── modules/                        # Auth module, recipe populator
│   ├── cli/                            # CLI commands (calendar)
│   ├── extensions/                     # Maestro vector extension
│   └── scripts/                        # Utility scripts (calendar, recipe, roles)
├── templates/                          # Jinja2 templates (root-level)
│   ├── base/                           # Base layout templates
│   ├── chatbot/                        # Maestro + ChatKit templates
│   ├── onboarding/                     # Onboarding flow templates
│   ├── recipe/                         # Recipe management templates
│   ├── staff_dashboard/
│   ├── staff_management/
│   ├── errors/                         # Error pages (403, 404, 500)
│   ├── home.html                       # Home page
│   └── index.html                      # Landing page
├── static/                             # Static assets (root-level)
│   ├── css/                            # Stylesheets + Tailwind output
│   ├── js/                             # JavaScript files
│   ├── img/                            # Images
│   ├── fonts/                          # Web fonts
│   └── tw/                             # Tailwind source
├── tests/                              # Test suite
│   ├── conftest.py                     # Shared fixtures + test app factory
│   ├── calendar/                       # Calendar tests
│   ├── chatkit/                        # ChatKit integration tests
│   ├── test_auth_*.py                  # Authentication tests
│   ├── test_import_fixes.py            # Import regression tests
│   ├── test_nav_endpoints.py           # Navigation endpoint tests
│   └── test_recipe_*.py               # Recipe tests
├── ci/                                 # CI tooling
│   └── registry_gate.py               # Registry validation gate
└── rag_ingest/                         # RAG document ingestion
    └── pdf_convert.py
```

### .claude/ Directory Structure
```
.claude/
├── CLAUDE.md                           # This file (project orchestrator)
├── personal-preferences.md             # User preferences & coding standards
├── settings.local.json                 # Local Claude settings
├── DIRECTORY_STRUCTURE.md              # Detailed project structure docs
├── commands/                           # Skill/command definitions (14 workflows)
│   ├── commands.json
│   ├── api-development-workflow.md
│   ├── autonomous-dev-workflow .md
│   ├── code-quality-sprint.md
│   ├── comprehensive-code-assessment.md
│   ├── database-migration.md
│   ├── devops-infrastructure.md
│   ├── full-stack-feature.md
│   ├── incident-response.md
│   ├── ml-feature-pipeline.md
│   ├── performance-optimization.md
│   ├── production-deployment.md
│   ├── security-hardening.md
│   └── web-code-assessment.md
├── plugins/                            # 35 plugin directories
│   ├── agent-orchestration/
│   ├── backend-development/
│   ├── python-development/
│   └── ... (35 total)
├── assessments/                        # Project assessments
│   ├── endpoint_fixes/                 # Navigation endpoint audit & remediation
│   ├── google_auth/                    # Google Auth migration & verification
│   ├── 2025-11-19_calendar-feature-comprehensive-assessment.md
│   └── 2025-11-23_12-27_web-code-assessment.md
├── context/
│   ├── YYYYMMDD_HHMM-project-context.{md,json}    # Project state snapshots
│   └── sessions/
│       ├── in-progress/                # Active session contexts
│       └── completed/                  # Archived session contexts (sessions 001-008)
├── summaries/                          # Session summaries
└── docs/                               # Reference documentation
```

---

## 13. Current Development State

### Session History
- **Sessions 001-008:** Completed (archived in `.claude/context/sessions/completed/`)
- **Sessions 009-012:** In-progress contexts exist; Session 012 is latest active
- **Latest project context:** `20251119_2100_project-context.md`

### Production Readiness Summary
| Component | Status | Readiness |
|-----------|--------|-----------|
| Maestro Chat (AI Personas) | Active — Anthropic migration pending | ~75% |
| ChatKit Integration | Complete | ~95% |
| AI Provider Migration (Bedrock → Anthropic) | In progress | ~20% |
| MongoDB Agentic RAG | Operational (OpenAI path) | ~80% |
| Authentication (JWT + Google OAuth) | Active | ~75% |
| Security (CSP, CSRF, headers, RBAC) | Hardened | ~92% |
| Onboarding System | Backend complete, frontend/tests pending | ~70% |
| Calendar System | Backend complete, tests pending | ~60% |
| Recipe Coster | Active | Functional |
| Recipe Search | Broken | Needs fix |
| Testing Infrastructure | Critical gap | Insufficient coverage |
| Payroll System | Models only | ~60% |

### P0 Priorities (Next Sessions)
1. **Anthropic API migration** — Replace Bedrock provider with direct Anthropic SDK; wire into provider factory
2. **MongoDB Agentic RAG** — Ensure all RAG retrieval uses MongoDB Atlas Vector Search (not Bedrock KB)
3. **Testing infrastructure** — onboarding, calendar, and integration tests
4. **Onboarding frontend templates** — company/venue/employee flow UI
5. **Recipe search fix** — broken since Session 007
6. **Calendar system tests** — RBAC permission + service tests

### Known Technical Debt
- **Bedrock provider legacy code** — `BedrockProvider`, `BedrockService`, and boto3 Bedrock clients remain in codebase; scheduled for removal after Anthropic migration completes
- Duplicate directory structure docs (`DIRECTORY_STRUCTURE.md` + `DIRECTORY_STRUCTUTRE.md` typo variant)
- Sessions 009-012 still in `in-progress/` (need archival)
- Rate limiting not implemented (config exists, Flask-Limiter not in requirements)
- No CI/CD pipeline (`.github/` absent)
- No Docker configuration
- Async MongoDB (motor) included but not actively used in routes
- `anthropic` SDK not yet in `requirements.txt` (must be added as part of migration)

---

## 14. Orchestration Principles

| Principle        | Description                                              |
| ---------------- | -------------------------------------------------------- |
| **Autonomy**     | Self-directed task execution within defined constraints  |
| **Efficiency**   | Token-conscious operations, targeted file access         |
| **Traceability** | All actions logged in session and project contexts      |
| **Determinism**  | Consistent outcomes from identical inputs                |
| **Safety**       | Validate before execute, preserve existing functionality |
| **Composability**| Mix and match agents/plugins based on needs             |

---

## 15. Session Lifecycle

```
1. Context Restore (latest project + assessment)
   ↓
2. Create Session Context (in-progress)
   ↓
3. Execute Session Work (use agents/plugins as needed)
   ↓
4. Update Session Context (regular intervals)
   ↓
5. Save Project Context (MANDATORY - .md + .json to .claude/context/)
   ↓
6. Save Session Context (MANDATORY - .md + .json formats)
   ↓
7. Move Session Context (to completed)
   ↓
8. Generate Session Summary (single file)
```

**Critical:** Steps 5 and 6 MUST be completed before session ends.

---

## 16. File Naming Conventions

```yaml
session_summaries: "YYYY-MM-DD_HH-MM_session-NNN.md"
session_contexts:  "YYYY-MM-DD_HH-MM_session-NNN-session-context.{md,json}"
project_contexts:  "YYYYMMDD_HHMM-project-context.{md,json}"
assessments:       "YYYY-MM-DD_HH-MM-assessment.md"
```

---

## 17. Compliance

All operations within this project must:
- Adhere to this manifest
- Respect ignored directories (`.venv`, `__pycache__`, `node_modules`)
- Follow naming conventions
- Maintain context persistence
- Execute save/restore contract
- Produce concise documentation
- Use `.venv` for all Python operations
- Leverage agents/plugins efficiently

---

## Closing Declaration

This file is the **authoritative orchestrator** for all Claude operations within this project. It defines the technical stack, application architecture, session management, context persistence, documentation standards, and operational workflows to ensure efficient, traceable, and consistent execution.

> "`.CLAUDE.md` is the single source of truth — all operations comply with these requirements."

---

**Status:** Active Development
**Focus:** Token-Efficient Session Management with Mandatory Context Persistence
