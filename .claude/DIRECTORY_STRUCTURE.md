# Le Repertoire - Complete Directory Structure

**Last Updated:** 2025-11-20
**Status:** ✅ Current & Production-Ready
**Version:** 4.0

---

## Root Level

```
/home/user/MyLocalFoodie/
├── .env                          # Environment variables (Git ignored)
├── .env.example                  # Environment template
├── .gitignore                    # Git ignore rules
├── package.json                  # Node.js dependencies
├── package-lock.json             # Node.js dependency lock
├── postcss.config.js             # PostCSS configuration
├── prompt.txt                    # Prompt configuration
├── pytest.ini                    # Pytest configuration
├── requirements.txt              # Python dependencies
├── run.py                        # Flask application entry point
├── tailwind.config.js            # Tailwind CSS configuration
└── README.md                     # Project documentation
```

---

## .claude/ - Claude AI Context Management & Documentation

```
.claude/
├── assessments/
│   └── 20251117_144500_initial_startup.md
│   └── 2025-11-19_calendar-feature-comprehensive-assessment.md
│
├── context/
│   ├── 20251117_1500_project-context.json
│   ├── 20251117_1500_project-context.md
│   ├── 20251117_2340_project-context.md
│   ├── 20251117_2359_project-context.md
│   ├── 20251118_1630_project-context.md
│   ├── 20251118_1800_project-context.md
│   ├── 20251118_2100_project-context.md
│   ├── 20251119_0730_project-context.md
│   ├── 20251119_1930_project-context.md
│   ├── 20251119_2100_project-context.md
│   └── sessions/
│       ├── completed/
│       │   ├── 20251117_1402_session-001-session-context_.md
│       │   ├── 20251117_1430_session-002-session-context.md
│       │   ├── 20251117_1500_session-003-session-context.md
│       │   ├── 20251117_1730_session-004-session-context.md
│       │   ├── 20251117_2345_session-005-session-context.md
│       │   ├── 20251118_0010_session-006-session-context.md
│       │   ├── 20251118__0915_session-007-session-context.md
│       │   ├── 20251119_0800_session-008-session-context.md
│       │   └── 20251119-1000_session-010-summary.md
│       ├── in-progress/
│       │   ├── 2025-11-19_08-00_session-009-session-context.md
│       │   ├── 20251119-1000_session-010-session-context.md
│       │   ├── 20251119-2000_session-011-session-context.md
│       │   └── 20251119_session-012-context.md
│       └── session-intrusctions/
│           ├── session-007-instructions.md
│           ├── session-008-instructions.md
│           ├── session-008-partA-instructions.md
│           └── session-008-partB-instructions.md
│
├── summaries/
│   ├── 2025-11-19_session-010-summary.md
│   └── 2025-11-19_21-00_session-012.md
│
├── docs/                         # Claude Code documentation
│   ├── agents.md
│   ├── agent-skills.md
│   ├── architecture.md
│   ├── plugins.md
│   └── usage.md
│
├── logs/
│   ├── cmd_terminal_logs/
│   │   └── 20251117_144500_startup.logs
│   └── terminal.logs
│
├── plugins/                      # Claude Code plugins (24 plugin directories)
│   ├── agent-orchestration/
│   │   ├── agents/
│   │   │   └── context-manager.md
│   │   └── commands/
│   │       ├── improve-agent.md
│   │       └── multi-agent-optimize.md
│   │
│   ├── backend-api-security/
│   │   └── agents/
│   │       ├── backend-architect.md
│   │       └── backend-security-coder.md
│   │
│   ├── backend-development/
│   │   ├── agents/
│   │   │   ├── backend-architect.md
│   │   │   ├── graphql-architect.md
│   │   │   └── tdd-orchestrator.md
│   │   ├── commands/
│   │   │   └── feature-development.md
│   │   └── skills/
│   │       ├── api-design-principles/
│   │       │   ├── SKILL.md
│   │       │   ├── assets/
│   │       │   │   └── api-design-checklist.md
│   │       │   └── references/
│   │       │       ├── graphql-schema-design.md
│   │       │       └── rest-best-practices.md
│   │       ├── architecture-patterns/
│   │       │   └── SKILL.md
│   │       └── microservices-patterns/
│   │           └── SKILL.md
│   │
│   ├── code-documentation/
│   │   ├── agents/
│   │   │   ├── code-reviewer.md
│   │   │   ├── docs-architect.md
│   │   │   └── tutorial-engineer.md
│   │   └── commands/
│   │       ├── code-explain.md
│   │       └── doc-generate.md
│   │
│   ├── code-refactoring/
│   │   ├── agents/
│   │   │   ├── code-reviewer.md
│   │   │   └── legacy-modernizer.md
│   │   └── commands/
│   │       ├── context-restore.md
│   │       ├── refactor-clean.md
│   │       └── tech-debt.md
│   │
│   ├── code-review-ai/
│   │   ├── agents/
│   │   │   └── architect-review.md
│   │   └── commands/
│   │       └── ai-review.md
│   │
│   ├── codebase-cleanup/
│   │   ├── agents/
│   │   │   ├── code-reviewer.md
│   │   │   └── test-automator.md
│   │   └── commands/
│   │       ├── deps-audit.md
│   │       ├── refactor-clean.md
│   │       └── tech-debt.md
│   │
│   ├── comprehensive-review/
│   │   ├── agents/
│   │   │   ├── architect-review.md
│   │   │   ├── code-reviewer.md
│   │   │   └── security-auditor.md
│   │   └── commands/
│   │       ├── full-review.md
│   │       └── pr-enhance.md
│   │
│   ├── context-management/
│   │   ├── agents/
│   │   │   └── context-manager.md
│   │   └── commands/
│   │       ├── context-restore.md
│   │       └── context-save.md
│   │
│   ├── data-engineering/
│   │   ├── agents/
│   │   │   ├── backend-architect.md
│   │   │   └── data-engineer.md
│   │   └── commands/
│   │       ├── data-driven-feature.md
│   │       └── data-pipeline.md
│   │
│   ├── data-validation-suite/
│   │   └── agents/
│   │       └── backend-security-coder.md
│   │
│   ├── database-design/
│   │   ├── agents/
│   │   │   ├── database-architect.md
│   │   │   └── sql-pro.md
│   │   └── skills/
│   │       └── postgresql/
│   │           └── SKILL.md
│   │
│   ├── debugging-toolkit/
│   │   ├── agents/
│   │   │   ├── debugger.md
│   │   │   └── dx-optimizer.md
│   │   └── commands/
│   │       └── smart-debug.md
│   │
│   ├── developer-essentials/
│   │   └── skills/
│   │       ├── auth-implementation-patterns/
│   │       │   └── SKILL.md
│   │       ├── code-review-excellence/
│   │       │   └── SKILL.md
│   │       ├── debugging-strategies/
│   │       │   └── SKILL.md
│   │       ├── e2e-testing-patterns/
│   │       │   └── SKILL.md
│   │       ├── error-handling-patterns/
│   │       │   └── SKILL.md
│   │       ├── git-advanced-workflows/
│   │       │   └── SKILL.md
│   │       ├── monorepo-management/
│   │       │   └── SKILL.md
│   │       └── sql-optimization-patterns/
│   │           └── SKILL.md
│   │
│   ├── error-debugging/
│   │   ├── agents/
│   │   │   ├── debugger.md
│   │   │   └── error-detective.md
│   │   └── commands/
│   │       ├── error-analysis.md
│   │       ├── error-trace.md
│   │       └── multi-agent-review.md
│   │
│   ├── error-diagnostics/
│   │   ├── agents/
│   │   │   ├── debugger.md
│   │   │   └── error-detective.md
│   │   └── commands/
│   │       ├── error-analysis.md
│   │       ├── error-trace.md
│   │       └── smart-debug.md
│   │
│   ├── frontend-mobile-development/
│   │   ├── agents/
│   │   │   ├── frontend-developer.md
│   │   │   └── mobile-developer.md
│   │   └── commands/
│   │       └── component-scaffold.md
│   │
│   ├── full-stack-orchestration/
│   │   ├── agents/
│   │   │   ├── deployment-engineer.md
│   │   │   ├── performance-engineer.md
│   │   │   ├── security-auditor.md
│   │   │   └── test-automator.md
│   │   └── commands/
│   │       └── full-stack-feature.md
│   │
│   ├── javascript-typescript/
│   │   ├── agents/
│   │   │   ├── javascript-pro.md
│   │   │   └── typescript-pro.md
│   │   ├── commands/
│   │   │   └── typescript-scaffold.md
│   │   └── skills/
│   │       ├── javascript-testing-patterns/
│   │       │   └── SKILL.md
│   │       ├── modern-javascript-patterns/
│   │       │   └── SKILL.md
│   │       ├── nodejs-backend-patterns/
│   │       │   └── SKILL.md
│   │       └── typescript-advanced-types/
│   │           └── SKILL.md
│   │
│   ├── llm-application-dev/
│   │   ├── agents/
│   │   │   ├── ai-engineer.md
│   │   │   └── prompt-engineer.md
│   │   ├── commands/
│   │   │   ├── ai-assistant.md
│   │   │   ├── langchain-agent.md
│   │   │   └── prompt-optimize.md
│   │   └── skills/
│   │       ├── langchain-architecture/
│   │       │   └── SKILL.md
│   │       ├── llm-evaluation/
│   │       │   └── SKILL.md
│   │       ├── prompt-engineering-patterns/
│   │       │   ├── assets/
│   │       │   │   ├── few-shot-examples.json
│   │       │   │   └── prompt-template-library.md
│   │       │   ├── references/
│   │       │   │   ├── chain-of-thought.md
│   │       │   │   ├── few-shot-learning.md
│   │       │   │   ├── prompt-optimization.md
│   │       │   │   ├── prompt-templates.md
│   │       │   │   └── system-prompts.md
│   │       │   ├── scripts/
│   │       │   │   └── optimize-prompt.py
│   │       │   └── SKILL.md
│   │       └── rag-implementation/
│   │           └── SKILL.md
│   │
│   ├── python-development/
│   │   ├── agents/
│   │   │   ├── django-pro.md
│   │   │   ├── fastapi-pro.md
│   │   │   └── python-pro.md
│   │   ├── commands/
│   │   │   └── python-scaffold.md
│   │   └── skills/
│   │       ├── async-python-patterns/
│   │       │   └── SKILL.md
│   │       ├── python-packaging/
│   │       │   └── SKILL.md
│   │       ├── python-performance-optimization/
│   │       │   └── SKILL.md
│   │       ├── python-testing-patterns/
│   │       │   └── SKILL.md
│   │       └── uv-package-manager/
│   │           └── SKILL.md
│   │
│   └── unit-testing/
│       ├── agents/
│       │   ├── debugger.md
│       │   └── test-automator.md
│       └── commands/
│           └── test-generate.md
│
├── CLAUDE.md                     # Claude orchestration configuration
├── DIRECTORY_STRUCTURE.md        # This file (corrected spelling)
└── settings.local.json           # Local settings
```

---

## app/ - Main Application

### app/ Root

```
app/
├── __init__.py                   # Application factory (create_app)
├── cli/                          # CLI commands
│   ├── __init__.py
│   └── calendar_cli.py
├── extensions/                   # Flask extensions
│   └── maestro_vector.py
└── __pycache__/
```

---

## app/api/ - API Layer

### app/api/v1/ Structure

```
app/api/v1/
├── __init__.py
├── chatbot/                      # Chatbot system (separate from features)
└── features/                     # Feature API endpoints
```

---

## app/api/v1/chatbot/ - Chatbot System

```
app/api/v1/chatbot/
├── __init__.py
├── conversation_logger.py        # Chat history logging
├── multi_agent_orchestrator.py  # Multi-agent orchestration
├── persona_loader.py             # Persona loading logic
├── responses.py                  # Chat response handling
├── task_classifier.py            # Task classification
│
├── chatkit/                      # OpenAI ChatKit integration
│   ├── __init__.py
│   ├── bp.py                     # ChatKit session management blueprint
│   ├── config.py                 # Persona-to-workflow mapping
│   ├── examples.py               # Client usage examples
│   ├── README.md                 # ChatKit integration documentation
│   └── INTEGRATION.md            # Integration guide
│
├── core/
│   ├── __init__.py
│   ├── bp.py                     # Core chatbot blueprint
│   └── chatbot.py                # Core chatbot logic
│
├── references/                   # Reference materials for AI
│   ├── external_pdfs/
│   │   ├── Book 1 - History & Fundamentals.md
│   │   ├── Book 2 - Techniques & Equipment.md
│   │   ├── Book 5 - Plated Dish Recipes.md
│   │   ├── Book 6 - Kitchen Manual.md
│   │   └── HandbookofMeatandMeatProcessing2ndEst.md
│   │
│   ├── facts/                    # Domain-specific knowledge
│   │   ├── index.yaml
│   │   ├── README.txt
│   │   ├── cookery-pro/
│   │   │   ├── book1_sections/
│   │   │   │   └── section_0_MODERNIST.md
│   │   │   ├── book1_sections.zip
│   │   │   ├── food-cost-formulas.md
│   │   │   ├── modernist-cusine-pro.md
│   │   │   └── recipe-cost-formulas.md
│   │   └── hr-pro/
│   │       └── hr-pro.md
│   │
│   ├── personas/                 # Persona definitions
│   │   ├── __init__.py
│   │   ├── accountant/
│   │   │   └── accountant.md
│   │   ├── business-manager/
│   │   │   └── business-manager.md
│   │   ├── cookery-pro/
│   │   │   └── modernist-cuisine-persona.md
│   │   ├── hr-pro/
│   │   │   └── hr-persona.md
│   │   ├── compliance-pro/
│   │   │   └── compliance-persona.md
│   │   ├── payroll-pro/
│   │   │   └── payroll-persona.md
│   │   ├── README/
│   │   │   └── persona_schema.md
│   │   ├── index.yaml
│   │   ├── maestro.yaml
│   │   ├── training.md
│   │   └── README.txt
│   │
│   └── system/                   # System-level personas
│       ├── business/
│       │   └── business-analyst.md
│       ├── commands/
│       │   └── doc-generate.md
│       ├── content-marketing/
│       │   ├── content-marketer.md
│       │   └── search-specialist.md
│       ├── index.yaml
│       ├── README.txt
│       ├── docs-architect.md
│       ├── hr-docs-architect.md
│       ├── legal-advisor.md
│       └── quality-review-agent.md
│
└── services/                     # Chatbot services
    ├── __init__.py
    ├── employment_role_search.py
    ├── hr_context_resolver.py
    ├── maestro_agent.py
    ├── maestro_tools.py
    ├── voyage_ingest.py
    ├── voyage_search.py
    │
    ├── hr/
    │   ├── __init__.py
    │   ├── employment_role_search.py
    │   └── hr_context_resolver.py
    │
    ├── ingestion/
    │   ├── __init__.py
    │   ├── maestro_ingest.py
    │   └── voyage_ingest.py
    │
    ├── maestro/
    │   ├── __init__.py
    │   ├── maestro_agent.py
    │   └── maestro_tools.py
    │
    ├── maestro_agent/
    │   ├── config_from_registry.py
    │   ├── memory.py
    │   ├── planning.py
    │   └── tools.py
    │
    └── retrieval/
        ├── __init__.py
        └── voyage_search.py
```

---

## app/api/v1/features/ - Feature API Endpoints

```
app/api/v1/features/
├── __init__.py
├── README.md
│
├── allergen_search/
│   ├── __init__.py
│   ├── bp.py
│   └── README.md
│
├── auth/
│   ├── __init__.py
│   ├── bp.py
│   └── README.md                 # Auth API documentation
│
├── calendar/
│   ├── __init__.py
│   ├── bp.py                     # Calendar API endpoints
│   ├── README.md                 # Calendar API documentation
│   ├── CALENDAR_ARCHITECTURE.md  # Calendar architecture details
│   └── services/
│       └── README.md             # Calendar services documentation
│
├── maestro/
│   ├── __init__.py
│   ├── bp.py
│   ├── README.md
│   └── personas/
│       ├── __init__.py
│       ├── bp.py
│       ├── README.md
│       └── hr-pro/
│           ├── __init__.py
│           ├── bp.py
│           └── README.md
│
├── onboarding/                   # Employee/Company/Venue onboarding
│   ├── __init__.py
│   ├── bp.py
│   ├── README.md                 # Onboarding API documentation
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── company_routes.py
│   │   ├── employee_routes.py
│   │   └── venue_routes.py
│   └── services/
│       ├── __init__.py
│       ├── company_onboarding_service.py
│       ├── employee_onboarding_service.py
│       └── venue_onboarding_service.py
│
├── product_search/
│   ├── __init__.py
│   ├── bp.py
│   └── README.md
│
├── recipe_search/
│   ├── __init__.py
│   └── bp.py
│
├── repositories/                 # Data repository layer
│   ├── __init__.py
│   ├── query_builder.py
│   └── user_repository.py
│
├── staff_directory/
│   ├── __init__.py
│   ├── bp.py
│   └── README.md                 # Staff directory API documentation
│
└── tags_search/
    ├── __init__.py
    ├── bp.py
    └── README.md
```

---

## app/config/ - Configuration Modules

```
app/config/
├── __init__.py
├── base_config.py                # Base configuration classes
├── README.md                     # Configuration system documentation
│
├── auth/
│   ├── __init__.py
│   ├── google_oauth_config.py
│   └── README.md
│
├── chatbot/
│   ├── __init__.py
│   ├── .key                      # Encryption key (Git ignored)
│   ├── config.json
│   ├── config.secure.example.json
│   ├── maestro_config.py
│   └── README.md
│
├── gunicorn/
│   ├── __init__.py
│   ├── gunicorn_config.py
│   └── README.md
│
├── mongo/
│   ├── __init__.py
│   ├── mongoDB_config.py
│   └── README.md
│
├── payroll/
│   ├── __init__.py
│   ├── act_tax_config.py         # ACT tax configuration
│   ├── nsw_tax_config.py         # NSW tax configuration
│   ├── nt_tax_config.py          # NT tax configuration
│   ├── payroll_config.py         # Base payroll configuration
│   ├── qld_tax_config.py         # QLD tax configuration
│   ├── sa_tax_config.py          # SA tax configuration
│   ├── tas_tax_config.py         # TAS tax configuration
│   ├── vic_tax_config.py         # VIC tax configuration
│   ├── wa_tax_config.py          # WA tax configuration
│   └── README.md
│
└── redis_langcache/
    ├── __init__.py
    ├── redis_langcache_config.py
    └── README.md
```

---

## app/models/ - Data Models

```
app/models/
├── __init__.py                   # Model auto-registration
├── chatbot_models.py             # Legacy chatbot models (root level)
├── README.md
│
├── allergens/
│   ├── __init__.py
│   ├── allergens_models.py
│   └── README.md
│
├── business_entities/
│   ├── __init__.py
│   ├── base_models.py
│   ├── companies_models.py
│   ├── employees_models.py
│   ├── employment_models.py
│   ├── locations_models.py
│   ├── venues_models.py
│   ├── workAreas_models.py
│   └── README.md
│
├── calendar/                     # Calendar models (separate from events)
│   ├── __init__.py
│   ├── calendar_models.py
│   └── README.md
│
├── chatbot/
│   ├── __init__.py
│   ├── chatbot_models.py
│   └── README.md
│
├── events/                       # Calendar events model
│   ├── __init__.py
│   ├── events_models.py
│   └── README.md
│
├── payroll/
│   ├── __init__.py
│   ├── payslip_models.py
│   └── README.md
│
├── recipe/
│   ├── __init__.py
│   ├── recipe_models.py
│   └── README.md
│
├── roles/
│   ├── __init__.py
│   ├── README.md
│   └── employment/
│       ├── __init__.py
│       ├── employment_role_models.py
│       ├── employment.txt
│       └── README.md
│
├── tags/
│   ├── __init__.py
│   ├── tags_models.py
│   └── README.md
│
└── users/
    ├── __init__.py
    ├── business_users_dao.py
    ├── business_users_models.py
    └── README.md
```

---

## app/modules/ - Business Logic Modules

```
app/modules/
├── auth/
│   ├── __init__.py
│   ├── context_validator.py
│   ├── permissions_system_module.py
│   └── README.md
│
└── recipe_populator/
    ├── __init__.py
    ├── create_pdf_template.py
    ├── recipe_script_A4.py
    └── README.md
```

---

## app/registries/ - Registry System (Auto-Discovery & Registration)

The registry system provides automatic discovery and registration of blueprints, routes, services, models, configurations, and utilities throughout the application.

```
app/registries/
├── __init__.py
│
├── blueprint/
│   ├── __init__.py
│   ├── blueprint_registry.py     # Blueprint auto-discovery
│   └── README.md                 # Blueprint registry documentation
│
├── config/
│   ├── __init__.py
│   ├── config_registry.py        # Config auto-loading
│   └── README.md
│
├── models/
│   ├── __init__.py
│   ├── models_registry.py        # Model registration
│   └── README.md
│
├── modules/
│   ├── __init__.py
│   ├── modules_registry.py
│   └── README.md
│
├── personas/
│   ├── __init__.py
│   ├── personas_registry.py      # Persona discovery
│   └── README.md
│
├── routes/
│   ├── __init__.py
│   ├── routes_registry.py        # Route auto-registration
│   └── README.md                 # Routes registry documentation
│
├── services/
│   ├── __init__.py
│   ├── services_registry.py      # Services auto-discovery
│   └── README.md                 # Services registry documentation
│
└── utils/
    ├── __init__.py
    ├── utils_registry.py
    └── README.md
```

### Registry System Overview

| Registry    | Discovers           | Purpose                                 | Pattern          |
|-------------|---------------------|-----------------------------------------|------------------|
| Blueprint   | Blueprint objects   | API routes and endpoints                | `bp.py`          |
| Routes      | `*_routes.py`       | UI/page routes                          | `*_routes.py`    |
| Services    | `*_services.py`     | Business logic services                 | `*_services.py`  |
| Config      | `*_config.py`       | Configuration dictionaries/classes      | `*_config.py`    |
| Models      | `*_models.py`       | Data models (MongoEngine)               | `*_models.py`    |
| Utils       | `*_utils.py`        | Utility functions and helpers           | `*_utils.py`    |
| Personas    | Persona files       | AI persona definitions                  | YAML/MD files    |
| Modules     | Module files        | Business logic modules                  | Python modules   |

---

## app/routes/ - Route Handlers (UI Routes)

All route files ending with `_routes.py` are automatically discovered by the Routes Registry.

```
app/routes/
├── __init__.py
│
├── allergens/
│   ├── __init__.py
│   ├── allergen_routes.py
│   └── README.md
│
├── main/
│   ├── __init__.py
│   ├── main_routes.py
│   └── README.md
│
├── menu_dev/
│   ├── __init__.py
│   ├── menu_dev_routes.py
│   └── README.md
│
├── navigation/
│   ├── __init__.py
│   ├── sidebar_routes.py
│   └── README.md
│
├── onboarding/
│   ├── __init__.py
│   ├── company_routes.py
│   ├── employee_routes.py
│   ├── utility_routes.py
│   ├── venue_routes.py
│   └── README.md
│
├── recipe/
│   ├── __init__.py
│   ├── recipe_routes.py
│   └── README.md
│
├── resources/
│   ├── __init__.py
│   ├── resources_routes.py
│   ├── README.md
│   └── compliance/
│       ├── __init__.py
│       ├── compliance_routes.py
│       └── README.md
│
└── staff_directory/
    ├── __init__.py
    ├── directory_routes.py
    └── README.md
```

---

## app/scripts/ - Utility Scripts

```
app/scripts/
├── calendar/
│   └── (calendar scripts)
│
├── recipe/
│   ├── create_pdf_template.py
│   └── recipe_script_A4.py
│
├── roles/
│   └── import_employment_roles.py
│
└── utils/                        # Script utilities
```

---

## app/services/ - Business Logic Services

All service files ending with `_services.py` are automatically discovered by the Services Registry.

```
app/services/
├── __init__.py
├── README.md                     # Services documentation
│
├── calendar/
│   ├── __init__.py
│   ├── calendar_services.py      # Calendar business logic
│   ├── calendar_access_services.py  # Calendar access control
│   └── README.md
│
├── onboarding/
│   ├── __init__.py
│   ├── company_onboarding_service.py
│   ├── employee_onboarding_service.py
│   └── venue_onboarding_service.py
│
└── staff_directory/
    ├── __init__.py
    └── directory_service.py
```

---

## app/utils/ - Utility Functions

```
app/utils/
├── __init__.py
│
├── allergens/
│   ├── __init__.py
│   └── allergen_utils.py
│
├── auth/
│   ├── __init__.py
│   ├── auth_utils.py
│   └── decorators.py
│
├── business_entities/
│   ├── __init__.py
│   └── id_generators.py
│
├── chatbot/
│   ├── __init__.py
│   └── maestro/
│       ├── __init__.py
│       ├── maestro_enhanced_cache_utils.py
│       ├── maestro_guardrails_utils.py
│       ├── maestro_hr_context_utils.py
│       ├── maestro_openai_helper_utils.py
│       ├── maestro_openai_wrapper_utils.py
│       ├── maestro_performance_monitor_utils.py
│       ├── maestro_security_utils.py
│       └── README.md
│
├── onboarding/
│   ├── __init__.py
│   ├── acn_validator_helper_utils.py
│   ├── id_mappingsr_utils.py
│   ├── onboarding_helperr_utils.py
│   ├── phoneNumber_validatorr_utils.py
│   ├── role_aliasesr_utils.py
│   └── role_mappingsr_utils.py
│
├── payroll/
│   ├── __init__.py
│   ├── accrualRates_utils.py
│   └── taxRates_utils.py
│
├── recipe/
│   ├── __init__.py
│   ├── idGenerator_utils.py
│   ├── recipe_utils.py
│   └── README.md
│
├── security/
│   ├── __init__.py
│   ├── csp_utils.py
│   ├── passwordManager_utils.py
│   └── README.md
│
└── validation/
    ├── __init__.py
    ├── input_validators.py
    ├── mongodb_sanitization.py
    └── README.md
```

---

## ci/ - Continuous Integration

```
ci/
└── registry_gate.py              # Registry validation gate
```

---

## rag_ingest/ - RAG Document Ingestion

```
rag_ingest/
├── __init__.py
├── cli.py                        # CLI for document ingestion
├── config.py                     # Ingestion configuration
└── pdf_convert.py                # PDF conversion utilities
```

---

## static/ - Static Assets

### static/css/ - Stylesheets

```
static/css/
├── components/
│   ├── _allergen_search.css
│   └── carousel.css
│
├── chatkit.css                  # ChatKit integration styles
├── fonts.css
├── input.css
├── output.css
├── preflight.css
├── style.css
├── tailwind.compiled.css
├── tailwind.css
├── theme.css
└── utilities.css
```

---

### static/fonts/ - Font Files

```
static/fonts/
├── AdventPro_*.ttf              # AdventPro font family (multiple variants)
├── Analogist.ttf
├── Caveat-Regular.ttf
├── Cinzel-*.ttf                 # Cinzel font family (multiple variants)
├── Oswald-*.ttf                 # Oswald font family (multiple variants)
├── RobotoCondensed-*.ttf        # RobotoCondensed font family
└── Ubuntu-*.ttf                 # Ubuntu font family (multiple variants)
```

---

### static/img/ - Images & Icons

```
static/img/
├── *.png                        # Various image assets
├── *.jpg                        # Background images
├── *.svg                        # Icon files (black and white variants)
└── complete coles products - Sheet7.csv
```

---

### static/js/ - JavaScript Files

```
static/js/
├── allergens/
│   └── allergen_search.js
│
├── auth/
│   ├── auth.js
│   └── google_auth.js
│
├── calendar/
│   └── calendar.js
│
├── chatbot/
│   └── maestro/
│       ├── maestro.js            # Original maestro client
│       ├── chatkit_client.js     # ChatKit session management
│       ├── chatkit_usage_example.html  # Integration example
│       ├── BACKEND_IMPLEMENTATION.md   # Backend guide
│       ├── CHATKIT_INTEGRATION.md      # Integration guide
│       └── README.md             # Documentation
│
├── components/
│   ├── allergen_search/
│   │   ├── _allergen_search.js
│   │   └── allergen_search_component.js
│   ├── carousel/
│   │   └── carousel.js
│   ├── sidebar/
│   │   └── _sidebar.js
│   └── tags/
│       └── _tags_search.js
│
├── recipe_coster/
│   ├── calculateSubtotal.js
│   ├── compat_shim.js
│   ├── domElements.js
│   ├── ingredients_modal.js
│   ├── instructions_modal.js
│   ├── product_search.js
│   └── recipe_coster.js
│
├── recipe_generator/
│   └── generator.js
│
├── recipe_search/
│   ├── domElements.js
│   └── index.js
│
├── resources/
│   ├── beef/
│   │   └── beef_catalouge.js
│   └── resource_dashboard.js
│
├── ui/
│   ├── drawer.js
│   └── theme_pref.js
│
├── utils/
│   └── dom.js
│
├── home.js
└── jquery-3.4.1.min.js
```

---

### static/tw/ - Tailwind Build Files

```
static/tw/
├── preflight.css
├── theme.css
└── utilities.css
```

---

## templates/ - Jinja2 HTML Templates

```
templates/
├── base/
│   ├── dashboard_base.html
│   ├── main.html
│   ├── modal_base.html
│   ├── MODALS_README.md
│   └── resources_base.html
│
├── chatbot/
│   ├── maestro.html              # extends base/main.html (original maestro UI)
│   └── chatkit_maestro.html      # extends base/main.html (ChatKit integration)
│
├── common/                       # Common/shared templates
│   ├── account_settings.html
│   └── change_password.html
│
├── components/
│   ├── allergens/
│   │   └── _allergen_search.html
│   ├── calendar/                 # Calendar components
│   ├── _allergen_search.html
│   ├── carousel/
│   │   └── _carousel.html
│   └── _sidebar.html
│
├── errors/
│   ├── 403.html
│   ├── 404.html
│   ├── 500.html
│   └── 505.html
│
├── macros/
│   └── csp.html
│
├── menu_development/
│   ├── menu_dev_dashboard.html
│   └── planner/
│       └── mp_dashboard.html
│
├── onboarding/                   # Onboarding templates
│   ├── company_onboarding.html
│   ├── dashboard.html
│   ├── employee_onboarding.html
│   └── venue_onboarding.html
│
├── recipe/
│   ├── recipe_coster/
│   │   ├── coster.html           # extends base/main.html
│   │   └── modals/
│   │       ├── ingredients_modal.html  # extends base/modal_base.html
│   │       └── instructions_modal.html # extends base/modal_base.html
│   ├── recipe_generator/
│   │   └── generator.html        # extends base/main.html
│   ├── recipe_search/
│   │   └── search.html           # extends base/main.html
│   ├── recipe_dashboard.html     # extends base/dashboard_base.html
│   └── recipe_detail.html
│
├── resources/
│   ├── resource_dashboard.html   # extends base/resources_base.html
│   ├── resource_center.html
│   ├── allergen_search/
│   │   └── a_search.html
│   ├── compliance/
│   │   ├── compliance_dashboard.html  # extends base/resources_base.html
│   │   ├── first_aid.html
│   │   ├── food_safety.html
│   │   ├── ohs.html
│   │   └── rsa.html
│   ├── employment/
│   │   ├── employment_dashboard.html
│   │   ├── fair_work.html
│   │   └── payroll/
│   │       ├── payroll_dashboard.html
│   │       ├── award_rates.html
│   │       └── leave_entitlements.html
│   ├── kitchen/
│   │   ├── kitchen_dashboard.html
│   │   ├── butchery/
│   │   │   ├── butchery_dashboard.html
│   │   │   ├── beef/
│   │   │   │   └── beef_catalouge.html
│   │   │   ├── lamb/
│   │   │   │   └── lamb_dashboard.html
│   │   │   ├── pork/
│   │   │   │   └── pork_dashboard.html
│   │   │   └── game/
│   │   │       └── game.html
│   │   ├── forms/
│   │   │   ├── forms_dashboard.html
│   │   │   ├── temp_logs.html
│   │   │   ├── cleaning_schedules.html
│   │   │   ├── inventory.html
│   │   │   ├── prep_sheets.html
│   │   │   ├── incident_report.html
│   │   │   └── wasteage_log.html
│   │   └── produce/
│   │       ├── produce_dashboard.html
│   │       ├── spring.html
│   │       ├── summer.html
│   │       ├── autumn.html
│   │       └── winter.html
│   ├── restaurant/
│   │   ├── restaurant_dashboard.html
│   │   ├── aperitifs/
│   │   │   └── aperitifs_dashboard.html
│   │   ├── beers/
│   │   │   └── beers_dashboard.html
│   │   ├── cocktails/
│   │   │   └── cocktails_dashboard.html
│   │   ├── spirits/
│   │   │   ├── spirits_dashboard.html
│   │   │   ├── whiskey.html
│   │   │   ├── bourbon.html
│   │   │   ├── gin.html
│   │   │   ├── rums.html
│   │   │   └── tequila.html
│   │   └── wines/
│   │       ├── wines_dashboard.html
│   │       ├── red.html
│   │       ├── white.html
│   │       ├── sparkling.html
│   │       ├── fortified.html
│   │       └── dessert.html
│   ├── suppliers/
│   │   ├── suppliers_dashboard.html
│   │   ├── kitchen.html
│   │   ├── restaurant.html
│   │   ├── local.html
│   │   └── sustainable.html
│   └── venue/
│       ├── venue_dashboard.html
│       ├── emergency.html
│       ├── history.html
│       └── sequence.html
│
├── staff_management/             # Staff management templates
│   ├── dashboard.html
│   ├── staff_dashboard.html
│   ├── components/
│   │   ├── _directory.html
│   │   ├── _roster.html
│   │   ├── employment_components/
│   │   │   ├── edit_work.html
│   │   │   ├── Leave_entitlements.html
│   │   │   ├── pay_details.html
│   │   │   └── working_hours.html
│   │   └── personal_components/
│   │       ├── contact.html
│   │       ├── edit_personal.html
│   │       ├── login_information.html
│   │       └── personal_details.html
│   └── partials/
│       ├── documents.html
│       ├── employment.html
│       ├── Journals.html
│       ├── onboarding.html
│       ├── onboarding_form.html
│       └── personal.html
│
├── home.html
└── index.html
```

---

## tests/ - Test Suite

```
tests/
├── __init__.py                   # Test package initialization
├── conftest.py                   # Pytest configuration
│
├── calendar/                     # Calendar tests
│   ├── __init__.py
│   └── test_calendar_permissions.py
│
├── chatkit/                      # ChatKit integration tests
│   ├── __init__.py
│   ├── conftest.py               # ChatKit test fixtures
│   ├── test_chatkit_api.py       # API endpoint tests
│   ├── test_chatkit_config.py    # Configuration tests
│   └── TEST_GUIDE.md             # Testing documentation
│
└── fixtures/                     # Test fixtures
    └── __init__.py
```

---

## Summary Statistics

**Total Directories:** 180+
**Total Python Files:** 236
**Total JavaScript Files:** 35+
**Total CSS Files:** 13
**Total HTML Templates:** 90+
**Total Font Files:** 60+
**Total Image Files:** 30+
**Total Documentation Files (READMEs):** 45+
**Total Plugin Directories:** 24
**Total Claude Code Agents:** 35+
**Total Claude Code Skills:** 20+

---

## Recent Changes (November 2025)

### Latest Commits (Nov 19-20)

1. **Staff Directory Feature** - Added comprehensive staff directory API and routes
   - `app/api/v1/features/staff_directory/` - Staff directory API endpoints
   - `app/routes/staff_directory/` - Staff directory routes
   - `app/services/staff_directory/` - Directory service logic

2. **Onboarding System** - Complete onboarding system for companies, employees, and venues
   - `app/routes/onboarding/` - Onboarding routes (company, employee, venue, utility)
   - `app/services/onboarding/` - Onboarding service modules
   - `templates/onboarding/` - Onboarding HTML templates

3. **Calendar Feature** - Calendar events and permissions system
   - `app/services/calendar/` - Calendar services and access control
   - `app/api/v1/features/calendar/CALENDAR_ARCHITECTURE.md` - Architecture documentation

4. **Security Enhancements**
   - `app/utils/security/csp_utils.py` - Content Security Policy utilities
   - `app/utils/validation/mongodb_sanitization.py` - MongoDB input sanitization
   - CSP fixes in onboarding templates

5. **Allergen Search**
   - `app/routes/allergens/allergen_routes.py` - Allergen search routes
   - `app/utils/allergens/allergen_utils.py` - Allergen utilities

### New READMEs Created

**API Features:**
- `app/api/v1/features/auth/README.md`
- `app/api/v1/features/calendar/README.md`
- `app/api/v1/features/calendar/services/README.md`
- `app/api/v1/features/maestro/personas/README.md`
- `app/api/v1/features/onboarding/README.md`
- `app/api/v1/features/product_search/README.md`
- `app/api/v1/features/staff_directory/README.md`

**Configuration:**
- `app/config/README.md`
- `app/config/auth/README.md`
- `app/config/gunicorn/README.md`
- `app/config/mongo/README.md`
- `app/config/payroll/README.md`
- `app/config/redis_langcache/README.md`

**Models:**
- `app/models/allergens/README.md`
- `app/models/business_entities/README.md`
- `app/models/calendar/README.md`
- `app/models/events/README.md`
- `app/models/tags/README.md`
- `app/models/users/README.md`

**Modules:**
- `app/modules/auth/README.md`
- `app/modules/recipe_populator/README.md`

**Registries (Full Documentation):**
- `app/registries/blueprint/README.md`
- `app/registries/config/README.md`
- `app/registries/models/README.md`
- `app/registries/modules/README.md`
- `app/registries/personas/README.md`
- `app/registries/routes/README.md` - Routes auto-discovery system
- `app/registries/services/README.md` - Services auto-discovery system
- `app/registries/utils/README.md`

**Routes:**
- `app/routes/allergens/README.md`
- `app/routes/main/README.md`
- `app/routes/menu_dev/README.md`
- `app/routes/navigation/README.md`
- `app/routes/onboarding/README.md`
- `app/routes/recipe/README.md`
- `app/routes/resources/README.md`
- `app/routes/resources/compliance/README.md`
- `app/routes/staff_directory/README.md`

**Services:**
- `app/services/README.md`
- `app/services/calendar/README.md`
- `app/services/staff_directory/README.md`

**Utilities:**
- `app/utils/chatbot/maestro/README.md`
- `app/utils/recipe/README.md`
- `app/utils/security/README.md`

---

## Key Architecture Components

### 1. Registry System
The application uses a comprehensive registry system for automatic discovery and registration:
- **Blueprint Registry** - Auto-discovers API blueprints (`bp.py` files)
- **Routes Registry** - Auto-discovers UI routes (`*_routes.py` files)
- **Services Registry** - Auto-discovers business logic services (`*_services.py` files)
- **Models Registry** - Registers data models (`*_models.py` files)
- **Config Registry** - Auto-loads configurations (`*_config.py` files)
- **Utils Registry** - Registers utility modules (`*_utils.py` files)
- **Personas Registry** - Discovers AI persona definitions

### 2. Feature-Based Organization
Features are organized under `app/api/v1/features/` with consistent structure:
- `bp.py` - Blueprint definition
- `routes/` - Route handlers (optional)
- `services/` - Business logic services (optional)
- `README.md` - Feature documentation

### 3. Separation of Concerns
- **API Layer** (`app/api/`) - API endpoints and feature blueprints
- **Routes Layer** (`app/routes/`) - UI/page routes
- **Services Layer** (`app/services/`) - Business logic
- **Models Layer** (`app/models/`) - Data models
- **Utils Layer** (`app/utils/`) - Utility functions
- **Config Layer** (`app/config/`) - Configuration management

### 4. Claude AI Integration
Comprehensive Claude Code plugin system with 24 specialized plugins covering:
- Backend development and architecture
- Code quality and review
- Testing and debugging
- Security and compliance
- Data engineering
- LLM application development
- Frontend and full-stack development

---

## Document Metadata

**Document Version:** 4.0
**Last Verified:** 2025-11-20
**Total Lines:** 1400+
**Filename:** `DIRECTORY_STRUCTURE.md` (corrected from `DIRECTORY_STRUCTUTRE.md`)
**Location:** `/home/user/MyLocalFoodie/claude/DIRECTORY_STRUCTURE.md`
**Next Review:** After next major feature addition

---

## Navigation Guide

This directory structure is organized to support:
1. **Feature Development** - Consistent patterns for adding new features
2. **Code Maintenance** - Clear separation of concerns
3. **Documentation** - READMEs at every major component
4. **Testing** - Organized test suite structure
5. **AI-Assisted Development** - Claude Code plugins and agents
6. **Automatic Discovery** - Registry system eliminates manual imports

For specific documentation on any component, refer to the README.md files in their respective directories.

---

**Status:** ✅ Complete & Production-Ready
