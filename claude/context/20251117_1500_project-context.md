# Le Repertoire - Project Context

**Version:** 1.0.0 (Development)
**Last Updated:** 2025-11-17 15:00
**Context Version:** 20251117_1500

---

## Project Overview

**Name:** Le Repertoire (Internal: MyLocalFoodie)
**Type:** Hospitality Business & Venue Management System
**Domain:** Restaurant/Venue Operations Management
**Platform:** Flask Web Application with MongoDB Backend

### Purpose
Comprehensive hospitality management platform for Australian restaurant and venue operations providing:
- Recipe management (costing, generation, search)
- Staff management (payroll, rostering, compliance)
- Business operations (menu planning, inventory, reporting)
- AI-powered assistance (Maestro chatbot with specialized personas)
- Resource libraries (kitchen procedures, compliance documents, beverage catalogs)

### Target Users
- Kitchen Staff (head chefs, sous chefs, line cooks)
- Front-of-House (managers, wait staff)
- Business Operations (venue owners, administrators)
- HR/Compliance (payroll administrators, compliance officers)

---

## Current Status

### Production Readiness: **60%**

**Working Features (✅):**
- Authentication & Authorization (JWT, Google OAuth, RBAC foundation)
- Recipe Management System (coster, generator, search)
- Product/Ingredient Search API
- Allergen Management System
- Tags System (fixed in Session 2)
- Payroll Models & Calculations (8 Australian states)
- Compliance Resource Library
- Navigation & UI System

**Blocked Features (❌):**
- Maestro Chatbot System (P0 blocker - Session 1)
- Calendar Events API (P1 - Session 3, blocked by Session 1)

**Development Position:**
- Session 1: ❌ INCOMPLETE (critical Maestro blockers)
- Session 2: ✅ COMPLETED (Tags Search fixed)
- Session 3: ⏸️ BLOCKED (Calendar API - awaiting Session 1 resolution)
- Sessions 4-6: ⏳ PENDING

---

## Architecture

### Tech Stack
**Backend:**
- Flask 2.3.2 (application factory pattern)
- MongoDB (MongoEngine 0.29.1 ODM)
- Redis 5.0.0 (session storage, caching)
- Gunicorn 21.2.0 (production WSGI)

**AI/ML:**
- OpenAI GPT-4 (gpt-4.1-mini model)
- Voyage AI (voyage-3-large embeddings)
- MongoDB Vector Search (RAG implementation)

**Frontend:**
- TailwindCSS 3.4.0
- Vanilla JavaScript (modular)
- Jinja2 Templates

**Security:**
- BCrypt 4.0.1 (password hashing)
- PyJWT 2.8.0 (token authentication)
- Flask-WTF 1.2.1 (CSRF protection)
- Content Security Policy (CSP with nonces)

### Architectural Patterns

**1. Registry-Based Auto-Discovery**
- BlueprintRegistry: Auto-discovers API blueprints
- ConfigRegistry: Auto-loads configuration modules
- ModelRegistry: Centralizes MongoEngine models
- PersonasRegistry: Discovers chatbot personas
- RoutesRegistry: Auto-registers UI routes
- UtilsRegistry: Organizes utility functions

**2. Flask Factory Pattern**
- Environment-based configuration
- Delayed extension initialization
- Support for multiple app instances

**3. Modular Blueprint Architecture**
```
api/v1/features/
├── allergen_search/
├── auth/
├── maestro/ (+ nested personas/)
├── product_search/
├── recipe_search/
└── tags_search/
```

**4. Persona-Based AI**
- 4 specialized chatbot personas: HR-Pro, Compliance-Pro, Payroll-Pro, Cookery-Pro
- RAG (Retrieval-Augmented Generation) with MongoDB vector search
- Persistent conversation memory

---

## Completed Work

### Session 2 (2025-11-17, ~45 minutes) ✅
**Objective:** Fix Tags Search API (P1)

**Accomplishments:**
1. Fixed import path: `app.models.tags.tags_models` (was `app.models.tags_models`)
2. Removed non-existent `slug` field references from query
3. Corrected API response format (direct array instead of wrapped object)
4. Verified blueprint auto-registration
5. Tested integration with Recipe Coster frontend

**Outcome:** Tags Search API fully functional at `/api/v1/tags_search/suggest`

**Files Modified:**
- `M:/app/api/v1/features/tags_search/bp.py`

### Previous Implementations ✅

**Authentication System:**
- JWT token generation and validation
- Session management with Redis
- Google OAuth 2.0 flow
- Password policy enforcement
- RBAC foundation
- Files: `app/api/v1/features/auth/`, `app/utils/auth/`, `app/modules/auth/`

**Recipe Management:**
- Recipe Coster with dynamic calculations
- Recipe Generator (AI-powered)
- Recipe Search with full-text search
- PDF export capability
- Files: `app/models/recipe/`, `templates/recipe/`, `static/js/recipe_coster/`

**Product Search:**
- MongoEngine-based search with fuzzy matching
- Supplier and category filtering
- Bulk lookups, detailed product information
- Files: `app/api/v1/features/product_search/bp.py`

**Payroll System:**
- Australian tax system (8 states/territories)
- Leave entitlements tracking
- Accrual rate calculations
- Files: `app/config/payroll/`, `app/utils/payroll/`, `app/models/payroll/`

**Security Implementations:**
- CSP with nonces (no unsafe-inline)
- CSRF protection (all forms)
- Password policy (configurable, strict defaults)
- Security headers middleware
- Input validation utilities
- Files: `app/utils/security/`, `app/utils/validation/`

---

## Known Issues & Technical Debt

### Critical (P0) - Blocking Operations ⛔

**1. Maestro Chatbot Completely Broken (Session 1)**
- **Location:** `M:/app/utils/chatbot/maestro/__init__.py:158`
- **Error:** IndentationError preventing 3 utility modules from loading
- **Impact:** Entire chatbot system non-functional
- **Affected Modules:**
  - `maestro_enhanced_cache_utils` - FAIL
  - `maestro_security_utils` - FAIL
  - `maestro_performance_monitor_utils` - FAIL
- **Endpoint Status:** `POST /api/v1/maestro/respond` returns 500
- **Required Actions:**
  1. Fix IndentationError at line 158
  2. Install OpenAI package: `.venv/bin/pip install openai>=1.58.1`
  3. Verify maestro utilities import successfully
  4. Test endpoint returns 200 with valid response
  5. Fix frontend endpoint URL mismatch

**2. Missing OpenAI Dependency**
- **Error:** `ModuleNotFoundError: No module named 'openai'`
- **Impact:** GPT-4 API calls fail, Maestro responds with "openai_client_unavailable"
- **Resolution:** Install in `.venv` (see above)

**3. Frontend Endpoint Mismatch**
- **File:** `M:/static/js/chatbot/maestro/maestro.js` (line ~1401)
- **Issue:** Frontend calls `/api/v1/chatbot/maestro/respond` (404)
- **Actual Endpoint:** `/api/v1/maestro/respond` (500 - exists but fails)
- **Resolution:** Update frontend URL after fixing backend errors

### High Priority (P1) ⚠️

**4. Calendar Events API Missing**
- **Impact:** Dashboard calendar widget shows nothing
- **Status:** Planned for Session 3
- **Dependency:** Session 1 must complete first
- **Required Components:**
  - Calendar blueprint at `M:/app/api/calendar/`
  - Event model (needs creation)
  - Dashboard widget integration

**5. Missing Static Assets**
- Favicon: `/favicon.ico` returns 404
- Logo: `/static/img/logo.png` returns 404
- Impact: Minor visual issues

### Medium Priority (P2) ℹ️

**6. Directory Typo**
- Location: `M:/app/api/v1/chatbot/refrences/` (should be "references")
- Workaround: PersonasRegistry checks both spellings
- Recommendation: Rename in future refactor

**7. Test Coverage**
- Status: No tests found in `M:/tests/` directory
- Recommendation: Add pytest suite for all features
- Priority: After Session 6 completion

**8. Duplicate Route Modules**
- Issue: Some utilities exist in multiple locations
- Example: `app/routes/` vs `app/utils/`
- Impact: Potential confusion, no functional issue

### Low Priority (P3)

**9. Config Typo in .env.example**
- Line 95: `GOOLGE_MAPS_API` (should be `GOOGLE_MAPS_API`)
- Note: Kept for backwards compatibility

---

## Design Decisions

### 1. Registry-Based Component Discovery
**Decision:** Auto-discover and register all components via registries
**Rationale:** Reduces boilerplate, enforces consistency, enables runtime introspection
**Implementation:** 6 registry types in `app/registries/`
**Benefit:** Session 2 Tags Search auto-registered without manual app factory changes

### 2. Persona-Based AI Architecture
**Decision:** 4 specialized chatbot personas vs single general-purpose bot
**Rationale:** Focused system prompts for better accuracy, domain-specific knowledge
**Personas:** HR-Pro, Compliance-Pro, Payroll-Pro, Cookery-Pro
**RAG Integration:** MongoDB vector search (not separate vector DB)

### 3. Australian Localization
**Decision:** Hard-code Australian regulations and standards
**Implementations:**
- Payroll: 8 state/territory tax configs
- Allergens: FSANZ 14 major allergens
- Currency: AUD default
- Timezone: Australia/Melbourne default
**Rationale:** Target market is Australian hospitality, avoids multi-country complexity

### 4. Security-First Design
**Decisions:**
- CSP with nonces (not unsafe-inline)
- CSRF protection by default (opt-out for APIs)
- Password policy enforcement (configurable, strict defaults)
- BCrypt for passwords (log rounds: 12)
- JWT for stateless auth with refresh tokens
- Security headers on all responses (middleware-based)
**Rationale:** Hospitality industry handles sensitive employee, customer, financial data

### 5. MongoEngine as Primary ORM
**Decision:** Use MongoEngine instead of raw PyMongo
**Rationale:** Document-Object Mapping, schema validation, safer query builder
**Trade-off:** Slightly higher abstraction but better maintainability
**Configuration:** Keep `strict=False` to allow extra MongoDB fields

### 6. Virtual Environment Mandate (.venv)
**Decision:** All operations MUST use `.venv` (per CLAUDE.md §3)
**Enforcement:**
```bash
.venv/bin/pip install <package>
.venv/bin/python run.py
.venv/bin/python -m pytest
```
**Rationale:** Consistent dependency management, isolated from system Python

---

## Code Patterns & Conventions

### Blueprint Pattern
**Filename:** `bp.py`, `__init__.py`, or `routes.py`
**Variable:** `<feature>_bp`, `blueprint`, or `bp`
**Auto-Registration:** BlueprintRegistry scans `app/api/v1/features/`

### Model Pattern
**MongoEngine Document:**
```python
class MyModel(Document):
    meta = {
        "collection": "my_collection",
        "indexes": ["field"],
        "strict": False
    }

    field = StringField(required=True)
    created_at = DateTimeField(default=datetime.utcnow)

    def to_dict(self):
        return {"id": str(self.id), "field": self.field}
```

### API Response Pattern
**Success:** `{"success": True, "data": result, "count": len(result)}, 200`
**Error:** `{"success": False, "error": "message"}, 400`

### Error Handling Pattern
```python
try:
    result = perform_operation()
    return jsonify({"success": True, "data": result}), 200
except ValidationError as e:
    return jsonify({"success": False, "error": str(e)}), 422
except Exception as e:
    current_app.logger.error(f"Error: {e}")
    return jsonify({"success": False, "error": "Internal error"}), 500
```

### Security Patterns
- **XSS Prevention:** Jinja2 auto-escaping + CSP headers
- **SQL Injection Prevention:** MongoEngine query builder (parameterized)
- **Path Traversal Prevention:** `os.path.basename()` + resolve() validation
- **CSRF Protection:** Flask-WTF automatic for all forms

---

## Next Session Priorities

### Immediate: Session 1 Maestro Chat Fixes (P0) ⛔
**Estimated Time:** 30-45 minutes
**Blocking:** Sessions 3, 4, 5, 6

**Required Actions:**
1. Fix IndentationError: `M:/app/utils/chatbot/maestro/__init__.py:158`
2. Install OpenAI: `.venv/bin/pip install openai>=1.58.1`
3. Verify imports: Test all 7 maestro utility files
4. Test endpoint: `POST /api/v1/maestro/respond` should return 200
5. Fix frontend URL: Update `static/js/chatbot/maestro/maestro.js`

**Verification:**
```bash
.venv/bin/python -c "import app.utils.chatbot.maestro.enhanced_cache_utils"
.venv/bin/python -c "import app.utils.chatbot.maestro.security_utils"
.venv/bin/python -c "import openai; print(openai.__version__)"
curl -X POST http://localhost:5000/api/v1/maestro/respond \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello"}'
```

### Next: Session 3 Calendar Events API (P1)
**Estimated Time:** 1-1.5 hours
**Dependency:** Session 1 complete

**Tasks:**
1. Check if Event model exists in `app/models/`
2. Create Event model with MongoEngine
3. Create `app/api/calendar/` blueprint structure
4. Implement `/events` endpoint with pagination
5. Register blueprint in app factory
6. Test dashboard widget integration

**Success Criteria:**
- ✅ Endpoint returns 200 with events array
- ✅ Pagination works with limit parameter
- ✅ Dashboard shows upcoming events
- ✅ No 404 errors for /api/calendar/events

### Future Sessions
- **Session 4:** Maestro Endpoint Routing
- **Session 5:** Frontend Error Handling
- **Session 6:** Documentation & Testing

---

## Development Environment

### Virtual Environment (.venv)
**Location:** `M:/.venv`
**Python Version:** 3.x (check with `.venv/bin/python --version`)
**Activation:** `.venv/Scripts/activate` (Windows) or `source .venv/bin/activate` (Unix)

### Required Tools
- Python 3.x
- MongoDB (local or Atlas)
- Redis (optional, for caching)
- Node.js + npm (for TailwindCSS build)

### Environment Files
- `.env` - Active configuration (not in git)
- `.env.example` - Template configuration

### Build Commands
```bash
# Python dependencies
.venv/bin/pip install -r requirements.txt

# CSS build
npm install
npm run build:css  # Production
npm run watch:css  # Development

# Run application
.venv/bin/python run.py
```

### Database Collections
**MongoDB Collections:**
- `recipes`, `global_recipes` - Recipe documents
- `products_list` - Product/ingredient database
- `tags` - Tag system (4 types)
- `allergens` - FSANZ allergen database
- `employees` - Staff records
- `chat_history` - Maestro conversation logs (when working)
- `maestro_embeddings` - Vector search index (when working)

---

## Project Statistics

**Total Lines of Code:** ~50,000+ (estimated)
**Python Modules:** 100+ files
**Templates:** 50+ Jinja2 files
**JavaScript Files:** 20+ modules
**API Endpoints:** 30+ routes
**Dependencies:** 50+ Python packages

**Directory Structure:**
```
M:/
├── .claude/          # Claude Code orchestration
├── .venv/            # Virtual environment (REQUIRED)
├── app/              # Main application
│   ├── api/          # API blueprints (v1)
│   ├── config/       # Configuration modules
│   ├── models/       # MongoEngine models
│   ├── modules/      # Business logic
│   ├── registries/   # Auto-discovery (6 types)
│   ├── routes/       # UI routes
│   ├── scripts/      # Utility scripts
│   └── utils/        # Helper utilities
├── static/           # Frontend assets
│   ├── css/          # TailwindCSS
│   ├── js/           # JavaScript modules
│   └── img/          # Images
├── templates/        # Jinja2 templates
├── tests/            # Test suite (empty - needs work)
└── run.py            # Application entry point
```

---

## Session History

### Session 1: Critical Maestro Blockers (P0)
**Date:** 2025-11-17
**Status:** ❌ INCOMPLETE
**Issues:** IndentationError, missing OpenAI package, endpoint failures
**Blockers:** Sessions 3, 4, 5, 6

### Session 2: Tags Search API Fix (P1)
**Date:** 2025-11-17
**Duration:** ~45 minutes
**Status:** ✅ COMPLETED
**Accomplishment:** Fixed import path, removed slug references, corrected response format
**Outcome:** Tags Search API fully functional

### Session 3: Calendar Events API (P1)
**Date:** 2025-11-17 (current)
**Status:** ⏸️ BLOCKED (awaiting Session 1)
**Planned:** Event model, calendar blueprint, /events endpoint
**Dashboard Widget:** Upcoming events display

---

## Maintenance Notes

**Last Full Assessment:** 2025-11-17 15:00
**Context Format Version:** 2.0 (per CLAUDE.md)
**Project Phase:** Development
**Production Deployment:** Not yet deployed
**Staging Environment:** None configured

**Regular Tasks:**
- Update project context at end of each session (CLAUDE.md §6.2)
- Save session contexts to `.claude/context/sessions/`
- Monitor Session 1 blocker resolution
- Track technical debt in this document

**Critical Path:**
1. Fix Session 1 Maestro issues (MUST DO NEXT)
2. Complete Session 3 Calendar API
3. Proceed through Sessions 4-6
4. Add comprehensive test coverage
5. Production deployment preparation

---

**Document Status:** ✅ Production-Ready
**Last Updated:** 2025-11-17 15:00
**Next Update:** End of Session 3 (after Session 1 resolution)
