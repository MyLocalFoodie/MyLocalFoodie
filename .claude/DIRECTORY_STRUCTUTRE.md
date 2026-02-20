# Le Repertoire - Complete Directory Structure

**Last Updated:** 2025-11-19
**Status:** ✅ Current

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
├── prompt.txt                    # 🆕 Prompt configuration
├── pytest.ini                    # 🆕 Pytest configuration
├── requirements.txt              # Python dependencies
├── run.py                        # Flask application entry point
├── tailwind.config.js            # Tailwind CSS configuration
└── README.md                     # Project documentation
```

---

## .claude/ - Claude AI Context Management

```
.claude/
├── assesments/
│   └── 20251117_144500_initial_startup.md
│
├── context/
│   ├── 20251117_1500_project-context.json
│   ├── 20251117_1500_project-context.md
│   └── sessions/
│       ├── completed/
│       │   ├── 20251117_1402_session-001-session-context.json
│       │   ├── 20251117_1402_session-001-session-context_.md
│       │   ├── 20251117_1430_session-002-session-context.json
│       │   └── 20251117_1430_session-002-session-context.md
│       └── in-progress/
│           ├── 20251117_1500_session-003-session-context.json
│           ├── 20251117_1500_session-003-session-context.md
│           ├── 20251117_1730_session-004-session-context.json
│           └── 20251117_1730_session-004-session-context.md
│
├── logs/
│   ├── cmd_terminal_logs/
│   │   └── 20251117_144500_startup.logs
│   └── terminal.logs
│
├── sessional_plans/
│   ├── session_block_one/
│   │   ├── plugin_commands_for_session_block_one.md
│   │   ├── session_1.md
│   │   ├── session_2.md
│   │   ├── session_3.md
│   │   ├── session_4.md
│   │   ├── session_5.md
│   │   └── session_6.md
│   ├── 20251117_122700_post.md
│   ├── 20251117_144500_pre_assesment.md
│   └── README.md
│
├── summaries/                    # 🆕 Session summaries
│   ├── 2025-11-19_session-010-summary.md
│   └── 2025-11-19_21-00_session-012.md
│
├── docs/                         # 🆕 Documentation
│   ├── agents.md
│   ├── agent-skills.md
│   ├── architecture.md
│   ├── plugins.md
│   └── usage.md
│
├── plugins/                      # 🆕 Claude Code plugins (extensive structure)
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
│   │   ├── commands/
│   │   │   └── feature-development.md
│   │   └── skills/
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
├── DIRECTORY_STRUCTUTRE.md       # This file
├── maestro-report.json           # Maestro issues report (JSON)
├── maestro-report.md             # Maestro issues report (Markdown)
└── settings.local.json           # Local settings
```

---

## .venv/ - Python Virtual Environment

```
.venv/
└── (Python virtual environment - standard structure)
```

---

## app/ - Main Application

### app/ Root

```
app/
├── __init__.py                   # Application factory (create_app)
└── __pycache__/
```

---

### app/api/ - API Layer

```
app/api/
├── __init__.py
├── README.md
├── __pycache__/
└── v1/
    ├── __init__.py
    ├── README.md
    ├── __pycache__/
    ├── chatbot/                  # Chatbot system (separate from features)
    └── features/                 # Feature API endpoints
```

---

### app/api/v1/chatbot/ - Chatbot System

```
app/api/v1/chatbot/
├── __init__.py
├── __pycache__/
├── conversation_logger.py        # Chat history logging
├── multi_agent_orchestrator.py  # Multi-agent orchestration
├── persona_loader.py             # Persona loading logic
├── responses.py                  # Chat response handling
├── task_classifier.py            # Task classification
├── README.md
│
├── core/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── bp.py                     # Core chatbot blueprint
│   ├── chatbot.py                # Core chatbot logic
│   └── README.md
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
│   │   ├── accountant/           # 🆕 Accountant persona
│   │   │   └── accountant.md
│   │   ├── business-manager/     # 🆕 Business manager persona
│   │   │   └── business-manager.md
│   │   ├── hr-pro/
│   │   │   ├── README.md
│   │   │   └── hr-persona.md
│   │   ├── compliance-pro/
│   │   │   ├── README.md
│   │   │   └── compliance-persona.md
│   │   ├── payroll-pro/
│   │   │   ├── README.md
│   │   │   └── payroll-persona.md
│   │   ├── cookery-pro/
│   │   │   ├── README.md
│   │   │   └── modernist-cuisine-persona.md
│   │   ├── README/
│   │   │   └── persona_schema.md
│   │   ├── index.yaml
│   │   ├── maestro.yaml
│   │   ├── training.md
│   │   └── README.txt
│   │
│   └── system/                   # System-level personas
│       ├── maestro/
│       │   ├── business/
│       │   │   └── business-analyst.md
│       │   ├── commands/
│       │   │   └── doc-generate.md
│       │   ├── content-marketing/
│       │   │   ├── content-marketer.md
│       │   │   └── search-specialist.md
│       │   ├── document-creator/
│       │   │   └── doc-architect.md
│       │   ├── legal/
│       │   │   └── legal-advisor.md
│       │   ├── index.yaml
│       │   ├── maestro_system_settings.yaml
│       │   └── README.txt
│       ├── index.yaml
│       ├── README.txt
│       ├── docs-architect.md
│       ├── hr-docs-architect.md
│       ├── legal-advisor.md
│       └── quality-review-agent.md
│
└── services/                     # Chatbot services
    ├── __init__.py
    ├── __pycache__/
    ├── employment_role_search.py
    ├── hr_context_resolver.py
    ├── maestro_agent.py
    ├── maestro_tools.py
    ├── voyage_ingest.py
    ├── voyage_search.py
    ├── README.md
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
    │   ├── __pycache__/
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

### app/api/v1/features/ - Feature API Endpoints

```
app/api/v1/features/
├── __init__.py
├── README.md
├── __pycache__/
│
├── allergen_search/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── bp.py
│   └── README.md
│
├── auth/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── bp.py
│   └── README.md
│
├── calendar/                     # ✨ NEW - Session 3
│   ├── __init__.py
│   ├── __pycache__/
│   ├── bp.py                     # Calendar API endpoints
│   ├── README.md                 # Calendar API documentation
│   └── services/                 # 🆕 Calendar services
│
├── maestro/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── bp.py
│   ├── README.md
│   └── personas/
│       ├── __init__.py
│       ├── __pycache__/
│       ├── bp.py
│       ├── README.md
│       └── hr-pro/
│           ├── __init__.py
│           ├── __pycache__/
│           ├── bp.py
│           └── README.md
│
├── onboarding/                   # 🆕 Employee/Company/Venue onboarding
│   ├── __init__.py
│   ├── bp.py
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
│   ├── __pycache__/
│   ├── bp.py
│   └── README.md
│
├── recipe_search/
│   ├── __init__.py
│   ├── __pycache__/
│   └── bp.py
│
├── repositories/                 # 🆕 Data repository layer
│   ├── __init__.py
│   ├── query_builder.py
│   └── user_repository.py
│
└── tags_search/
    ├── __init__.py
    ├── __pycache__/
    ├── bp.py
    └── README.md
```

---

### app/config/ - Configuration Modules

```
app/config/
├── __init__.py
├── __pycache__/
├── base_config.py                # Base configuration classes
├── README.md
│
├── auth/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── google_oauth_config.py
│   └── README.md
│
├── chatbot/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── .key                      # Encryption key (Git ignored)
│   ├── config.json
│   ├── config.secure.example.json
│   ├── maestro_config.py
│   └── README.md
│
├── gunicorn/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── gunicorn_config.py
│   └── README.md
│
├── mongo/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── mongoDB_config.py
│   └── README.md
│
├── payroll/
│   ├── __init__.py
│   ├── __pycache__/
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
    ├── __pycache__/
    ├── redis_langcache_config.py
    └── README.md
```

---

### app/extensions/ - Flask Extensions

```
app/extensions/
├── __pycache__/
└── maestro_vector.py             # Maestro vector search extension
```

---

### app/models/ - Data Models

```
app/models/
├── __init__.py                   # Model auto-registration
├── __pycache__/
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
├── calendar/                     # 🆕 Calendar models (separate from events)
│   ├── __init__.py
│   ├── calendar_models.py
│   └── README.md
│
├── chatbot/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── chatbot_models.py
│   └── README.md
│
├── events/                       # ✨ NEW - Session 3
│   ├── __init__.py
│   ├── __pycache__/
│   ├── events_models.py          # Calendar events model
│   └── README.md                 # Events model documentation
│
├── payroll/
│   ├── __init__.py
│   ├── README.md
│   └── payslip_models.py
│
├── recipe/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── README.md
│   └── recipe_models.py
│
├── roles/
│   ├── __init__.py
│   ├── README.md
│   └── employment/
│       ├── employment_role_models.py
│       ├── employment.txt
│       ├── __init__.py
│       └── README.md
│
├── tags/
│   ├── __init__.py
│   ├── __pycache__/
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

### app/modules/ - Business Logic Modules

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

### app/registries/ - Registry System

```
app/registries/
├── __init__.py
├── __pycache__/
│
├── blueprint/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── blueprint_registry.py     # Blueprint auto-discovery
│   └── README.md
│
├── config/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── config_registry.py        # Config auto-loading
│   └── README.md
│
├── models/
│   ├── __init__.py
│   ├── __pycache__/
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
│   ├── __pycache__/
│   ├── personas_registry.py      # Persona discovery
│   └── README.md
│
├── routes/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── routes_registry.py        # Route auto-registration
│   └── README.md
│
└── utils/
    ├── __init__.py
    ├── utils_registry.py
    └── README.md
```

---

### app/routes/ - Route Handlers

```
app/routes/
├── __init__.py
├── __pycache__/
│
├── main/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── main_routes.py
│   └── README.md
│
├── menu_dev/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── menu_dev_routes.py
│   └── README.md
│
├── navigation/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── sidebar_routes.py
│   └── README.md
│
├── recipe/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── recipe_routes.py
│   └── README.md
│
└── resources/
    ├── __init__.py
    ├── __pycache__/
    ├── resources_routes.py
    ├── README.md
    └── compliance/
        ├── __init__.py
        ├── __pycache__/
        ├── compliance_routes.py
        └── README.md
```

---

### app/scripts/ - Utility Scripts

```
app/scripts/
├── recipe/
│   ├── create_pdf_template.py
│   └── recipe_script_A4.py
│
├── roles/
│   └── import_employment_roles.py
│
└── utils/                        # 🆕 Script utilities
```

---

### app/utils/ - Utility Functions

```
app/utils/
├── __init__.py
│
├── auth/
│   ├── __init__.py
│   ├── __pycache__/
│   ├── auth_utils.py
│   └── decorators.py
│
├── business_entities/            # 🆕 Business entity utilities
│   ├── __init__.py
│   └── id_generators.py
│
├── chatbot/
│   ├── __init__.py
│   ├── __pycache__/
│   └── maestro/
│       ├── __init__.py           # ⚠️ IndentationError at line 158 (Session 1 blocker)
│       ├── __pycache__/
│       ├── maestro_enhanced_cache_utils.py
│       ├── maestro_guardrails_utils.py
│       ├── maestro_hr_context_utils.py
│       ├── maestro_openai_helper_utils.py
│       ├── maestro_openai_wrapper_utils.py
│       ├── maestro_performance_monitor_utils.py
│       ├── maestro_security_utils.py
│       └── README.md
│
├── onboarding/                   # 🆕 Onboarding helper utilities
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
│   ├── __pycache__/
│   ├── csp_utils.py
│   ├── passwordManager_utils.py
│   └── README.md
│
└── validation/
    ├── __init__.py
    ├── input_validators.py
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
│   ├── bp.py                     # Note: Misplaced Python file in CSS directory
│   └── carousel.css
│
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
├── AdventPro_Expanded-ExtraLight.ttf
├── AdventPro_Expanded-ExtraLightItalic.ttf
├── AdventPro_Expanded-Italic.ttf
├── AdventPro_Expanded-Light.ttf
├── AdventPro_Expanded-LightItalic.ttf
├── AdventPro_Expanded-Medium.ttf
├── AdventPro_Expanded-MediumItalic.ttf
├── AdventPro_Expanded-Regular.ttf
├── AdventPro_Expanded-Thin.ttf
├── AdventPro_Expanded-ThinItalic.ttf
├── AdventPro_ExtraExpanded-Italic.ttf
├── AdventPro_ExtraExpanded-Light.ttf
├── AdventPro_ExtraExpanded-LightItalic.ttf
├── AdventPro_ExtraExpanded-Medium.ttf
├── AdventPro_ExtraExpanded-MediumItalic.ttf
├── AdventPro_ExtraExpanded-Regular.ttf
├── AdventPro_ExtraExpanded-SemiBold.ttf
├── AdventPro_ExtraExpanded-Thin.ttf
├── AdventPro_ExtraExpanded-ThinItalic.ttf
├── AdventPro_SemiExpanded-Black.ttf
├── AdventPro_SemiExpanded-BlackItalic.ttf
├── AdventPro_SemiExpanded-Italic.ttf
├── AdventPro_SemiExpanded-Light.ttf
├── AdventPro_SemiExpanded-LightItalic.ttf
├── AdventPro-Italic-VariableFont_wdth,wght.ttf
├── AdventPro-LightItalic.ttf
├── AdventPro-Medium.ttf
├── AdventPro-MediumItalic.ttf
├── AdventPro-Regular.ttf
├── AdventPro-SemiBold.ttf
├── AdventPro-SemiBoldItalic.ttf
├── AdventPro-Thin.ttf
├── AdventPro-ThinItalic.ttf
├── Analogist.ttf
├── Arial (file)
├── Caveat-Regular.ttf
├── Cinzel-Black.ttf
├── Cinzel-Bold.ttf
├── Cinzel-ExtraBold.ttf
├── Cinzel-Medium.ttf
├── Cinzel-Regular.ttf
├── Cinzel-SemiBold.ttf
├── Cinzel-VariableFont_wght.ttf
├── Oswald-Bold.ttf
├── Oswald-ExtraLight.ttf
├── Oswald-Light.ttf
├── Oswald-Medium.ttf
├── Oswald-Regular.ttf
├── Oswald-SemiBold.ttf
├── Oswald-VariableFont_wght.ttf
├── RobotoCondensed-ExtraLight.ttf
├── RobotoCondensed-ExtraLightItalic.ttf
├── RobotoCondensed-Medium.ttf
├── RobotoCondensed-MediumItalic.ttf
├── RobotoCondensed-Regular.ttf
├── RobotoCondensed-SemiBold.ttf
├── RobotoCondensed-SemiBoldItalic.ttf
├── RobotoCondensed-Thin.ttf
├── RobotoCondensed-ThinItalic.ttf
├── Ubuntu-Bold.ttf
├── Ubuntu-BoldItalic.ttf
├── Ubuntu-Italic.ttf
├── Ubuntu-Light.ttf
├── Ubuntu-LightItalic.ttf
├── Ubuntu-Medium.ttf
├── Ubuntu-MediumItalic.ttf
└── Ubuntu-Regular.ttf
```

---

### static/img/ - Images & Icons

```
static/img/
├── 1.png
├── 404.png
├── 500.png
├── ab.jpg
├── bg-home_OG.jpg
├── black logo.png
├── calulator_icon_black.svg
├── calulator_icon_white.svg
├── camera_icon_black.svg
├── camera_icon_white.svg
├── chief_avatar.png
├── complete coles products - Sheet7.csv
├── drawer-button.png
├── error-bg.jpg
├── favicon.jpg
├── forms-bg.jpg
├── forms-bg-1.jpg
├── forms-bg2.jpg
├── hash_tag_icon_black.svg
├── hash_tag_icon_white.svg
├── home-bg.jpg
├── icons8-clock-250.png
├── image_icon.png
├── ingredients_icon.png
├── ingredients_icon_black.svg
├── ingredients_icon_white.svg
└── kitchen_equipment.jpg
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
├── calendar/                     # 🆕 Calendar JavaScript
│   └── calendar.js
│
├── chatbot/
│   └── maestro/
│       └── maestro.js             # ⚠️ Endpoint URL needs fixing (Session 1)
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
│   └── maestro.html               # extends base/main.html
│
├── common/                       # 🆕 Common/shared templates
│   ├── account_settings.html
│   └── change_password.html
│
├── components/
│   ├── allergens/
│   │   └── _allergen_search.html
│   ├── _allergen_search.html
│   ├── calendar/                 # 🆕 Calendar components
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
├── onboarding/                   # 🆕 Onboarding templates
│   ├── company_onboarding.html
│   ├── dashboard.html
│   ├── employee_onboarding.html
│   └── venue_onboarding.html
│
├── recipe/
│   ├── recipe_coster/
│   │   ├── coster.html            # extends base/main.html
│   │   └── modals/
│   │       ├── ingredients_modal.html  # extends base/modal_base.html
│   │       └── instructions_modal.html # extends base/modal_base.html
│   ├── recipe_generator/
│   │   └── generator.html         # extends base/main.html
│   ├── recipe_search/
│   │   └── search.html            # extends base/main.html
│   ├── recipe_dashboard.html      # extends base/dashboard_base.html
│   └── recipe_detail.html
│
├── resources/
│   ├── resource_dashboard.html    # extends base/resources_base.html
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
│   │   ├── employment_dashboard.html  # extends base/resources_base.html
│   │   ├── fair_work.html
│   │   └── payroll/
│   │       ├── payroll_dashboard.html  # extends base/resources_base.html
│   │       ├── award_rates.html
│   │       └── leave_entitlements.html
│   ├── kitchen/
│   │   ├── kitchen_dashboard.html     # extends base/resources_base.html
│   │   ├── butchery/
│   │   │   ├── butchery_dashboard.html  # extends base/resources_base.html
│   │   │   ├── beef/
│   │   │   │   └── beef_catalouge.html  # note: project spelling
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
├── staff_management/             # 🆕 Staff management templates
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
├── __init__.py                   # 🆕 Test package initialization
├── conftest.py                   # 🆕 Pytest configuration
│
├── calendar/                     # 🆕 Calendar tests
│   ├── __init__.py
│   └── test_calendar_permissions.py
│
└── fixtures/                     # 🆕 Test fixtures
    └── __init__.py
```

---

## Legend

| Symbol | Meaning |
|--------|---------|
| ✨ | Added in Session 3 (2025-11-17) |
| 🆕 | Added in Sessions 10-12 (2025-11-19) |
| ⚠️ | Known issue (see maestro-report.md) |
| 📁 | Directory |
| 📄 | File |

---

## Summary Statistics

**Total Directories:** 150+
**Total Python Files:** 200+
**Total JavaScript Files:** 35+
**Total CSS Files:** 13
**Total HTML Templates:** 55+
**Total Font Files:** 60+
**Total Image Files:** 25+
**Total Documentation Files:** 120+
**Total Plugin Directories:** 20+

---

## Recent Changes

### Session 3 (2025-11-17)
1. `app/api/v1/features/calendar/` - Calendar Events API
2. `app/models/events/` - Events data models
3. `.claude/` - Complete Claude AI context management structure

### Sessions 10-12 (2025-11-19)

#### New Root Files
1. `prompt.txt` - Prompt configuration
2. `pytest.ini` - Pytest configuration

#### New Claude Infrastructure
1. `.claude/docs/` - Complete documentation suite (5 files)
2. `.claude/plugins/` - Extensive plugin system (20+ plugin directories)
3. `.claude/summaries/` - Now populated with session summaries

#### New App Features & Infrastructure
1. `app/api/v1/features/onboarding/` - Complete onboarding system
   - Company, employee, and venue onboarding routes and services
2. `app/api/v1/features/repositories/` - Data repository layer
3. `app/api/v1/features/calendar/services/` - Calendar services
4. `app/api/v1/chatbot/references/personas/accountant/` - Accountant persona
5. `app/api/v1/chatbot/references/personas/business-manager/` - Business manager persona

#### New Models
1. `app/models/calendar/` - Calendar models (separate from events)

#### New Utilities
1. `app/utils/business_entities/` - Business entity utilities
2. `app/utils/onboarding/` - Onboarding helper utilities (7 files)
3. `app/scripts/utils/` - Script utilities

#### New Frontend Assets
1. `static/js/calendar/` - Calendar JavaScript
2. `templates/common/` - Common/shared templates
3. `templates/onboarding/` - Onboarding templates (4 files)
4. `templates/staff_management/` - Complete staff management UI
   - Dashboard, components, partials (18+ files)
5. `templates/components/calendar/` - Calendar components

#### New Tests
1. `tests/conftest.py` - Pytest configuration
2. `tests/calendar/` - Calendar permission tests
3. `tests/fixtures/` - Test fixtures

### Known Issues
1. `app/utils/chatbot/maestro/__init__.py:158` - IndentationError (P0)
2. `static/js/chatbot/maestro/maestro.js` - Endpoint URL mismatch (P1)

See `.claude/maestro-report.md` for full details.

---

**Document Version:** 3.0
**Last Verified:** 2025-11-19
**Next Review:** After next major feature addition
