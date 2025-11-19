# Session 008 Instructions - Critical Bug Fixes & Security Hardening

**Date:** 2025-11-18  
**Priority:** P0 CRITICAL - Production Blockers  
**Estimated Duration:** 1-2 days  
**Target:** Resolve 4 P0 blockers, restore Maestro Chat to 90% production-ready

---

## Plugin Installation Required

Before beginning, install the following plugins from the marketplace:

```bash
# Core plugins for this session
/plugin marketplace add wshobson/agents
/plugin install debugging-toolkit
/plugin install backend-development
/plugin install security-scanning
/plugin install backend-api-security
/plugin install error-debugging
/plugin install code-review-ai
/plugin install unit-testing
/plugin install python-development
/plugin install database-design
```

---

## Phase-by-Phase Workflow

### **PHASE 1: Critical Bug Assessment & Planning (15 minutes)**

#### Objective
Validate bug reports, assess code structure, and create execution plan.

#### Agents to Employ
- **debugger** (sonnet) - Error analysis and root cause identification
- **error-detective** (sonnet) - Pattern recognition in bug reports
- **python-pro** (sonnet) - Python code analysis

#### Commands to Use
```bash
/debugging-toolkit:smart-debug "Maestro persona not being applied to OpenAI calls"
/error-debugging:error-analysis
```

#### Skills Activated
- **error-handling-patterns** - Systematic debugging techniques
- **python-testing-patterns** - Test-driven validation approach

#### Actions
1. Review all 4 critical bugs documented in session context
2. Analyze code structure in affected files:
   - `M:/app/api/v1/chatbot/services/maestro/maestro_agent.py`
   - `M:/app/api/v1/features/maestro/bp.py`
   - `M:/requirements.txt`
   - `M:/app/api/v1/chatbot/services/maestro_agent/config_from_registry.py`
3. Validate root cause analysis for each bug
4. Create prioritized execution sequence

#### Success Criteria
- [ ] All 4 bugs validated and understood
- [ ] Code structure mapped
- [ ] Execution plan confirmed

---

### **PHASE 2: Fix Maestro Persona Application Bug (30-60 minutes)**

**Priority:** P0 CRITICAL - Session Priority #1  
**Bug ID:** BUG-001  
**Impact:** Maestro Chat 60% → 90%

#### Objective
Restore persona system prompt application to OpenAI API calls in agentic RAG path.

#### Agents to Employ
- **python-pro** (sonnet) - Python code modifications
- **backend-architect** (opus) - Architecture validation
- **debugger** (sonnet) - Implementation verification

#### Commands to Use
```bash
/backend-development:feature-development "Fix persona system prompt propagation"
/debugging-toolkit:smart-debug "Verify persona content in OpenAI calls"
```

#### Skills Activated
- **async-python-patterns** - Python async/await implementation
- **api-design-principles** - Function signature best practices
- **error-handling-patterns** - Robust error handling

#### Implementation Steps

**Step 2.1: Update `maestro_agent.py` Function Signature**
```python
# File: M:/app/api/v1/chatbot/services/maestro/maestro_agent.py
# Lines: 347-351

# CHANGE: Add persona_system_prompt parameter
def generate_maestro_response(
    session_id: str,
    user_input: str,
    persona_name: Optional[str] = None,
    persona_system_prompt: Optional[str] = None,  # ✅ ADD THIS
) -> str:
```

**Step 2.2: Update `_build_rag_system_prompt` Function**
```python
# File: M:/app/api/v1/chatbot/services/maestro/maestro_agent.py
# Lines: 298-344

# CHANGE: Add persona_content parameter and prioritize full content
def _build_rag_system_prompt(
    persona_name: Optional[str],
    context_chunks: List[RetrievedChunk],
    persona_content: Optional[str] = None,  # ✅ ADD THIS
) -> str:
    # ✅ Use full persona content if provided
    if persona_content:
        context_text = "\n\n".join([c.text for c in context_chunks]) if context_chunks else ""
        if context_text:
            return f"{persona_content}\n\nRELEVANT CONTEXT:\n{context_text}"
        return persona_content
    
    # Fallback to generic template
    persona_label = (persona_name or "maestro").strip() or "maestro"
    # ... rest of generic implementation
```

**Step 2.3: Update Function Call**
```python
# File: M:/app/api/v1/chatbot/services/maestro/maestro_agent.py
# Line: 377

# CHANGE: Pass persona_system_prompt
system_prompt = _build_rag_system_prompt(persona_name, chunks, persona_system_prompt)
```

**Step 2.4: Update Blueprint Call**
```python
# File: M:/app/api/v1/features/maestro/bp.py
# Lines: 315-319

# CHANGE: Pass system_prompt to agent function
reply_text = generate_maestro_response(
    session_id=sid,
    user_input=msg,
    persona_name=persona or None,
    persona_system_prompt=system_prompt,  # ✅ ADD THIS (already loaded at line 305)
)
```

#### Validation & Testing
```bash
# Test 1: Executive Chef Persona
curl -X POST http://localhost:5000/api/v1/maestro/respond \
  -F "message=How should I cost a dish?" \
  -F "persona=executive-chef"

# Test 2: HR Manager Persona
curl -X POST http://localhost:5000/api/v1/maestro/respond \
  -F "message=How do I handle annual leave?" \
  -F "persona=hr-manager"

# Test 3: Business Manager Persona
curl -X POST http://localhost:5000/api/v1/maestro/respond \
  -F "message=What KPIs should I track?" \
  -F "persona=business-manager"

# Test 4: Accountant Persona
curl -X POST http://localhost:5000/api/v1/maestro/respond \
  -F "message=How do I handle GST?" \
  -F "persona=accountant"
```

#### Success Criteria
- [ ] All 4 personas apply full system prompts
- [ ] OpenAI API receives persona content (not just name)
- [ ] Responses demonstrate persona-specific expertise
- [ ] Agentic RAG path works correctly
- [ ] Debug logs show full persona content in system messages

---

### **PHASE 3: Add VoyageAI Dependency (5 minutes)**

**Priority:** P0 CRITICAL - Session Priority #2  
**Bug ID:** BUG-002  
**Impact:** Prevents runtime failures

#### Objective
Add missing `voyageai` package to requirements.txt to prevent import failures.

#### Agents to Employ
- **python-pro** (sonnet) - Python dependency management

#### Commands to Use
```bash
/python-development:python-scaffold
```

#### Skills Activated
- **python-packaging** - Dependency management best practices
- **dependency-upgrade** - Version specification

#### Implementation Steps

**Step 3.1: Update requirements.txt**
```bash
# File: M:/requirements.txt
# Add: voyageai>=0.3.0 (alphabetically or in embedding dependencies section)
```

**Step 3.2: Install Dependency**
```bash
pip install voyageai>=0.3.0
```

#### Validation & Testing
```bash
# Test import
python -c "import voyageai; print(voyageai.__version__)"

# Test application startup
python run.py
```

#### Success Criteria
- [ ] `voyageai>=0.3.0` added to requirements.txt
- [ ] Package installs without errors
- [ ] Application imports successfully
- [ ] No import-time crashes

---

### **PHASE 4: Fix MongoDB Database Name Inconsistency (15 minutes)**

**Priority:** P1 - Session Priority #3  
**Bug ID:** BUG-004  
**Impact:** Ensures RAG functionality

#### Objective
Standardize database name across all modules to ensure embeddings and queries use the same database.

#### Agents to Employ
- **database-architect** (opus) - Database configuration review
- **python-pro** (sonnet) - Code modifications
- **debugger** (sonnet) - Configuration validation

#### Commands to Use
```bash
/database-design:schema-review
```

#### Skills Activated
- **mongodb-patterns** - NoSQL best practices
- **error-handling-patterns** - Configuration management

#### Current Inconsistencies
- `maestro_ingest.py`: Uses "MyCookBook"
- `maestro_agent.py`: Uses "MyCookBook"
- `config_from_registry.py`: Uses "maestro_ai"
- `maestro_tools.py`: Uses "maestro_vector_db"

#### Implementation Steps

**Step 4.1: Identify Main Database Name**
```bash
# Check main configuration
grep -r "MONGODB_DBNAME" M:/app/config/
```

**Step 4.2: Update All Files to Use Consistent Name**
```python
# File: M:/app/api/v1/chatbot/services/ingestion/maestro_ingest.py
# Lines: 77-82
# CHANGE: Use main MONGODB_DBNAME from config

from app.config import Config
db_name = Config.MONGODB_DBNAME  # or os.getenv("MONGODB_DBNAME", "MyCookBook")
```

```python
# File: M:/app/api/v1/chatbot/services/maestro_agent/config_from_registry.py
# Line: 46
# CHANGE: Use main MONGODB_DBNAME

from app.config import Config
MAESTRO_DB_NAME = Config.MONGODB_DBNAME
```

```python
# File: M:/app/extensions/maestro_vector.py
# Line: 33
# CHANGE: Use main MONGODB_DBNAME

from app.config import Config
db_name = Config.MONGODB_DBNAME
```

#### Validation & Testing
```bash
# Search for remaining inconsistencies
grep -r "MAESTRO_DB_NAME\|maestro_ai\|maestro_vector_db" M:/app/

# Test embedding ingestion
python -c "from app.api.v1.chatbot.services.ingestion.maestro_ingest import ingest_document; print('Ingestion OK')"

# Test vector search
curl -X POST http://localhost:5000/api/v1/maestro/chat \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"message":"Test RAG retrieval"}'
```

#### Success Criteria
- [ ] All 4 files use consistent database name
- [ ] No hardcoded database names remain
- [ ] Embeddings written to correct database
- [ ] Vector search retrieves chunks successfully
- [ ] RAG functionality verified end-to-end

---

### **PHASE 5: Secure Maestro Endpoints (30 minutes)**

**Priority:** P0 CRITICAL - Session Priority #4  
**Bug ID:** BUG-003  
**Impact:** Closes P0 security vulnerability

#### Objective
Add authentication and input sanitization to Maestro endpoints to prevent unauthorized access and NoSQL injection.

#### Agents to Employ
- **security-auditor** (opus) - Security assessment
- **backend-security-coder** (opus) - Secure implementation
- **python-pro** (sonnet) - Code modifications

#### Commands to Use
```bash
/security-scanning:security-hardening --level comprehensive
/security-scanning:security-sast
/backend-api-security:auth-implement
```

#### Skills Activated
- **auth-implementation-patterns** - JWT, OAuth2, session management
- **api-design-principles** - Secure API design
- **solidity-security** - Input validation (applicable patterns)

#### Implementation Steps

**Step 5.1: Import Required Decorators**
```python
# File: M:/app/api/v1/features/maestro/bp.py
# Add at top with other imports

from app.api.middleware.auth import require_auth
from app.api.middleware.sanitization import sanitize_request_json, sanitize_form_data
```

**Step 5.2: Secure /chat Endpoint**
```python
# File: M:/app/api/v1/features/maestro/bp.py
# Add decorators to /chat route

@bp.route("/chat", methods=["POST"])
@require_auth  # ✅ ADD THIS
@sanitize_request_json()  # ✅ ADD THIS
def maestro_chat():
    # ... existing implementation
```

**Step 5.3: Secure /respond Endpoint**
```python
# File: M:/app/api/v1/features/maestro/bp.py
# Add decorators to /respond route

@bp.route("/respond", methods=["POST"])
@require_auth  # ✅ ADD THIS
@sanitize_form_data()  # ✅ ADD THIS
def maestro_respond():
    # ... existing implementation
```

**Step 5.4: Add Input Validation**
```python
# Add explicit validation for critical fields
def maestro_chat():
    data = request.get_json()
    
    # Validate message field
    message = data.get("message", "").strip()
    if not message or len(message) > 10000:
        return jsonify({"error": "Invalid message"}), 400
    
    # Validate persona field
    persona = data.get("persona", "").strip()
    allowed_personas = ["executive-chef", "business-manager", "accountant", "hr-manager"]
    if persona and persona not in allowed_personas:
        return jsonify({"error": "Invalid persona"}), 400
    
    # ... continue with processing
```

#### Validation & Testing
```bash
# Test 1: Unauthenticated access (should fail with 401)
curl -X POST http://localhost:5000/api/v1/maestro/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Test"}'
# Expected: 401 Unauthorized

# Test 2: Authenticated access (should work with 200)
curl -X POST http://localhost:5000/api/v1/maestro/chat \
  -H "Authorization: Bearer <valid_token>" \
  -H "Content-Type: application/json" \
  -d '{"message":"Test message"}'
# Expected: 200 OK

# Test 3: NoSQL injection prevention
curl -X POST http://localhost:5000/api/v1/maestro/chat \
  -H "Authorization: Bearer <valid_token>" \
  -H "Content-Type: application/json" \
  -d '{"message":{"$ne":"test"}}'
# Expected: 400 Bad Request or sanitized

# Test 4: Run security scan
/security-scanning:security-sast
```

#### Success Criteria
- [ ] Both `/chat` and `/respond` endpoints require authentication
- [ ] Unauthenticated requests return 401
- [ ] NoSQL injection attempts blocked/sanitized
- [ ] Authenticated valid requests work correctly
- [ ] Security audit passes for Maestro endpoints
- [ ] Rate limiting considered (if applicable)

---

### **PHASE 6: Make VoyageAI Optional (15 minutes)**

**Priority:** P1 - Session Priority #5  
**Impact:** Prevents import-time crashes

#### Objective
Make VoyageAI dependency conditional based on configuration to support graceful degradation.

#### Agents to Employ
- **python-pro** (sonnet) - Python code modifications
- **backend-architect** (opus) - Configuration architecture

#### Commands to Use
```bash
/backend-development:feature-development "Conditional VoyageAI initialization"
```

#### Skills Activated
- **error-handling-patterns** - Graceful degradation
- **python-packaging** - Optional dependencies

#### Implementation Steps

**Step 6.1: Update config_from_registry.py**
```python
# File: M:/app/api/v1/chatbot/services/maestro_agent/config_from_registry.py
# Lines: 81-83

# BEFORE:
VOYAGE_API_KEY = os.getenv("VOYAGE_API_KEY", "")
if not VOYAGE_API_KEY:
    raise RuntimeError("VOYAGE_API_KEY is required for Maestro RAG.")

# AFTER:
VOYAGE_API_KEY = os.getenv("VOYAGE_API_KEY", "")
VOYAGE_PROVIDER_ENABLED = os.getenv("MAESTRO_EMBED_PROVIDER", "openai").lower() in ("voyage", "hybrid")

if VOYAGE_PROVIDER_ENABLED and not VOYAGE_API_KEY:
    raise RuntimeError(
        "VOYAGE_API_KEY is required when MAESTRO_EMBED_PROVIDER is set to 'voyage' or 'hybrid'. "
        f"Current value: {os.getenv('MAESTRO_EMBED_PROVIDER', 'openai')}"
    )
```

**Step 6.2: Update .env.example**
```bash
# File: M:/.env.example
# Add documentation for embedding provider configuration

# Maestro Embedding Provider Configuration
# Options: "openai" (default), "voyage", "hybrid"
MAESTRO_EMBED_PROVIDER=openai

# VoyageAI API Key (required only if MAESTRO_EMBED_PROVIDER=voyage or hybrid)
# VOYAGE_API_KEY=your_voyage_api_key_here
```

**Step 6.3: Add Conditional Import**
```python
# File: M:/app/api/v1/chatbot/services/maestro_agent/config_from_registry.py
# Around line 94

# Make VoyageAI import conditional
if VOYAGE_PROVIDER_ENABLED:
    try:
        import voyageai
        voyage_client = voyageai.Client(api_key=VOYAGE_API_KEY)
    except ImportError:
        raise RuntimeError(
            "voyageai package not installed. "
            "Install with: pip install voyageai>=0.3.0"
        )
else:
    voyage_client = None  # Not needed for OpenAI-only mode
```

#### Validation & Testing
```bash
# Test 1: OpenAI only (no VOYAGE_API_KEY) - should work
export MAESTRO_EMBED_PROVIDER=openai
unset VOYAGE_API_KEY
python run.py
# Expected: Application starts successfully

# Test 2: VoyageAI selected but no key - should fail gracefully
export MAESTRO_EMBED_PROVIDER=voyage
unset VOYAGE_API_KEY
python run.py
# Expected: RuntimeError with clear message

# Test 3: VoyageAI with valid key - should work
export MAESTRO_EMBED_PROVIDER=voyage
export VOYAGE_API_KEY=voy_xxxxxxxxxxxx
python run.py
# Expected: Application starts successfully

# Test 4: Hybrid mode
export MAESTRO_EMBED_PROVIDER=hybrid
export VOYAGE_API_KEY=voy_xxxxxxxxxxxx
python run.py
# Expected: Application starts successfully
```

#### Success Criteria
- [ ] Application starts with OpenAI only (no VOYAGE_API_KEY)
- [ ] Application fails gracefully when VoyageAI selected without key
- [ ] Error message is clear and actionable
- [ ] `.env.example` updated with documentation
- [ ] All provider modes tested (openai, voyage, hybrid)

---

### **PHASE 7: Code Review & Validation (30 minutes)**

#### Objective
Comprehensive review of all changes, ensure no regressions, validate all fixes.

#### Agents to Employ
- **code-reviewer** (opus) - Comprehensive code review
- **security-auditor** (opus) - Security validation
- **test-automator** (sonnet) - Test coverage assessment

#### Commands to Use
```bash
/code-review-ai:ai-review
/comprehensive-review:full-review
/security-scanning:security-sast
/debugging-toolkit:smart-debug "Validate all bug fixes"
```

#### Skills Activated
- **code-review-excellence** - Systematic review approach
- **python-testing-patterns** - Validation strategies
- **error-handling-patterns** - Error case coverage

#### Review Checklist

**7.1: Code Quality Review**
- [ ] All modified files follow Python best practices
- [ ] Type hints present where appropriate
- [ ] Docstrings updated for modified functions
- [ ] No code duplication introduced
- [ ] Error handling is comprehensive
- [ ] Logging added for debugging

**7.2: Security Review**
- [ ] All Maestro endpoints protected with authentication
- [ ] Input sanitization applied consistently
- [ ] No SQL/NoSQL injection vulnerabilities
- [ ] API keys/secrets not hardcoded
- [ ] Security audit passes

**7.3: Functionality Validation**
- [ ] Maestro personas work (all 4 tested)
- [ ] VoyageAI dependency present
- [ ] MongoDB database names consistent
- [ ] Endpoints secured properly
- [ ] VoyageAI gracefully optional
- [ ] No import errors
- [ ] Application starts without crashes

**7.4: Testing Validation**
- [ ] All curl tests pass
- [ ] Manual testing completed for each persona
- [ ] Edge cases tested (empty inputs, invalid personas, etc.)
- [ ] Error messages are clear and helpful

#### Commands for Validation
```bash
# Run comprehensive review
/comprehensive-review:full-review

# Security audit
/security-scanning:security-sast

# Test all endpoints
./scripts/test_maestro_endpoints.sh  # Create this script with all curl tests

# Check for regressions
python -m pytest tests/ -v  # If tests exist
```

#### Success Criteria
- [ ] Code review passes (no critical issues)
- [ ] Security audit passes
- [ ] All functionality tests pass
- [ ] No regressions detected
- [ ] Documentation updated

---

### **PHASE 8: Repair Recipe Search (Day 2, 2-3 hours)**

**Priority:** P1 - Deferred from Session 007  
**Impact:** Recipe Search 70% → 85-90%

#### Objective
Fix recipe search API endpoint, implement filtering, and ensure proper display.

#### Agents to Employ
- **backend-architect** (opus) - API design review
- **python-pro** (sonnet) - Backend implementation
- **frontend-developer** (sonnet) - UI/display fixes
- **database-architect** (opus) - Query optimization
- **security-auditor** (opus) - NoSQL injection prevention

#### Commands to Use
```bash
/backend-development:feature-development "Recipe search with filtering"
/database-design:schema-review
/security-scanning:security-hardening
```

#### Skills Activated
- **api-design-principles** - RESTful API design
- **sql-optimization-patterns** - Query optimization (MongoDB equivalent)
- **error-handling-patterns** - Graceful error handling

#### Investigation Phase (30 minutes)

**Step 8.1: Analyze Current Implementation**
```bash
# Review recipe search blueprint
view M:/app/api/v1/features/recipe_search/bp.py

# Review recipe models
view M:/app/models/recipe/recipe_models.py

# Check frontend templates (if exists)
view M:/templates/recipe_search.html

# Test current endpoint
curl -X POST http://localhost:5000/api/v1/recipe/search \
  -H "Content-Type: application/json" \
  -d '{"query":"pasta"}'
```

#### Implementation Phase (90-120 minutes)

**Step 8.2: Fix Recipe Search API Endpoint**
```python
# Expected changes to M:/app/api/v1/features/recipe_search/bp.py

@bp.route("/search", methods=["POST"])
@require_auth
@sanitize_request_json()
def search_recipes():
    """Search recipes with filtering support."""
    data = request.get_json()
    
    # Extract parameters
    query = data.get("query", "").strip()
    venue_id = data.get("venue_id")
    user_id = data.get("user_id")
    scope = data.get("scope", "all")  # all, venue, user, global
    
    # Build query based on scope
    mongo_query = {
        "$text": {"$search": query}
    } if query else {}
    
    # Apply filters
    if scope == "venue" and venue_id:
        mongo_query["venue_id"] = venue_id
    elif scope == "user" and user_id:
        mongo_query["created_by"] = user_id
    elif scope == "global":
        mongo_query["is_public"] = True
    
    # Execute search
    recipes = Recipe.objects(__raw__=mongo_query).limit(50)
    
    # Return results
    return jsonify({
        "recipes": [recipe.to_dict() for recipe in recipes],
        "count": recipes.count()
    })
```

**Step 8.3: Implement Filtering Logic**
- Venue filtering: recipes associated with specific venue
- User filtering: recipes created by specific user
- Global filtering: public recipes available to all
- Hybrid filtering: combine multiple filters

**Step 8.4: Fix Recipe Card Display**
```html
<!-- Expected template updates for recipe cards -->
<div class="recipe-card">
    <img src="{{ recipe.image_url or '/static/images/recipe-placeholder.png' }}" 
         alt="{{ recipe.name }}"
         onerror="this.src='/static/images/recipe-placeholder.png'">
    <h3>{{ recipe.name }}</h3>
    <p>{{ recipe.description }}</p>
    <div class="recipe-meta">
        <span class="cuisine">{{ recipe.cuisine }}</span>
        <span class="difficulty">{{ recipe.difficulty }}</span>
    </div>
</div>
```

**Step 8.5: Apply NoSQL Injection Prevention**
```python
# Add input validation
def validate_search_input(data):
    """Validate and sanitize search input."""
    # Check for NoSQL operators
    disallowed_operators = ["$where", "$regex", "$ne", "$gt", "$lt"]
    
    for key, value in data.items():
        if isinstance(value, dict):
            for op in disallowed_operators:
                if op in value:
                    raise ValueError(f"Operator {op} not allowed")
    
    # Limit query length
    query = data.get("query", "")
    if len(query) > 200:
        raise ValueError("Query too long")
    
    return data
```

#### Testing Phase (30 minutes)

**Step 8.6: Test All Filters**
```bash
# Test 1: Basic search
curl -X POST http://localhost:5000/api/v1/recipe/search \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"query":"pasta"}'

# Test 2: Venue filtering
curl -X POST http://localhost:5000/api/v1/recipe/search \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"query":"pasta","scope":"venue","venue_id":"<venue_id>"}'

# Test 3: User filtering
curl -X POST http://localhost:5000/api/v1/recipe/search \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"query":"pasta","scope":"user","user_id":"<user_id>"}'

# Test 4: Global recipes
curl -X POST http://localhost:5000/api/v1/recipe/search \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"query":"pasta","scope":"global"}'

# Test 5: NoSQL injection prevention
curl -X POST http://localhost:5000/api/v1/recipe/search \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"query":{"$ne":"test"}}'
# Expected: 400 Bad Request
```

#### Success Criteria
- [ ] Search returns relevant recipes
- [ ] Venue filtering works correctly
- [ ] User filtering works correctly
- [ ] Global filtering works correctly
- [ ] Recipe cards display properly with images
- [ ] NoSQL injection prevention applied
- [ ] End-to-end testing completed
- [ ] Recipe Search: 70% → 85-90%

---

## Session Completion Checklist

### Day 1: Critical Bug Fixes (P0 Blockers)

- [ ] **Task 1:** Maestro persona application fixed ✅
  - [ ] Function signatures updated
  - [ ] System prompt propagation implemented
  - [ ] All 4 personas tested and working
  - [ ] Maestro Chat: 60% → 90%

- [ ] **Task 2:** VoyageAI dependency added ✅
  - [ ] requirements.txt updated
  - [ ] Package installed successfully
  - [ ] No import errors

- [ ] **Task 3:** MongoDB database names standardized ✅
  - [ ] All files using consistent name
  - [ ] Embeddings and queries use same DB
  - [ ] RAG functionality verified

- [ ] **Task 4:** Maestro endpoints secured ✅
  - [ ] Authentication required
  - [ ] Input sanitization applied
  - [ ] Security audit passed

- [ ] **Task 5:** VoyageAI made optional ✅
  - [ ] Conditional initialization implemented
  - [ ] Graceful degradation working
  - [ ] Documentation updated

- [ ] **All P0 blockers resolved** (4/4)
- [ ] **Production readiness: 70-75% → 75-80%**

### Day 2: Recipe Search Repair

- [ ] **Task 6:** Recipe search functionality repaired ✅
  - [ ] API endpoint fixed
  - [ ] All filtering modes working
  - [ ] Recipe cards displaying correctly
  - [ ] NoSQL injection prevention applied
  - [ ] End-to-end testing completed
  - [ ] Recipe Search: 70% → 85-90%

### Code Quality

- [ ] Code review passed (no critical issues)
- [ ] Security audit passed
- [ ] All tests passed
- [ ] No regressions introduced
- [ ] Documentation updated

---

## Post-Session Actions

### Documentation Updates

1. **Update CHANGELOG.md**
   - Document all bug fixes
   - List breaking changes (if any)
   - Update version number

2. **Update README.md**
   - Update production readiness scores
   - Document new environment variables
   - Update setup instructions

3. **Create Session Report**
   - Summarize all changes
   - Document lessons learned
   - Note any technical debt created

### Testing Recommendations

1. **Create Unit Tests** (Session 009)
   ```bash
   /unit-testing:test-generate
   ```
   - Test persona application
   - Test authentication
   - Test input sanitization
   - Test VoyageAI conditional logic

2. **Create Integration Tests**
   - Test full Maestro Chat flow
   - Test recipe search with all filters
   - Test RAG retrieval end-to-end

### Next Session Preview (Session 009)

**Focus:** Comprehensive Testing Suite (Week 1)  
**Priority:** P0 BLOCKER - Cannot deploy without tests  
**Target Coverage:** 30%

**Objectives:**
1. Set up pytest infrastructure
2. Unit tests for core utilities
3. Unit tests for authentication
4. Unit tests for Maestro personas (verify fix)
5. Unit tests for NoSQL injection prevention

**Plugins to Install:**
```bash
/plugin install unit-testing
/plugin install tdd-workflows
/plugin install code-review-ai
```

---

## Troubleshooting Guide

### Common Issues

**Issue 1: Import errors after adding VoyageAI**
- **Solution:** Ensure `pip install -r requirements.txt` completed
- **Verify:** `python -c "import voyageai"`

**Issue 2: Persona still not applying**
- **Solution:** Check debug logs for system prompt content
- **Verify:** Log the `persona_system_prompt` parameter value
- **Action:** Enable debug logging: `app.logger.setLevel(logging.DEBUG)`

**Issue 3: Authentication failing on Maestro endpoints**
- **Solution:** Verify JWT token is valid
- **Check:** Token expiration and signature
- **Test:** Use `/api/v1/auth/login` to get fresh token

**Issue 4: MongoDB connection errors**
- **Solution:** Verify all modules use consistent database name
- **Check:** `MONGODB_DBNAME` environment variable
- **Verify:** MongoDB connection string and database exists

**Issue 5: Recipe search returns no results**
- **Solution:** Check text index on Recipe collection
- **Verify:** `db.recipes.getIndexes()` in MongoDB
- **Action:** Create text index if missing

---

## Emergency Rollback Plan

If critical issues arise during implementation:

1. **Create backup branch:**
   ```bash
   git checkout -b session-008-backup
   git commit -am "Session 008 backup before changes"
   ```

2. **Tag current state:**
   ```bash
   git tag session-008-start
   ```

3. **Rollback commands:**
   ```bash
   # Rollback all changes
   git reset --hard session-008-start
   
   # Rollback specific file
   git checkout session-008-start -- <file_path>
   ```

4. **Restore database:**
   ```bash
   # If database changes were made
   mongorestore --db MyCookBook backup/MyCookBook
   ```

---

## Success Metrics

**Production Readiness:**
- Before Session 008: 70-75%
- After Day 1: 75-80% (+5 points)
- After Day 2: 78-83% (+3 points)

**Component Scores:**
- Maestro Chat: 60% → 90% (+30 points)
- Security: 75% → 80% (+5 points)
- Recipe Search: 70% → 85-90% (+15-20 points)

**P0 Blockers:**
- Before: 4 critical blockers
- After: 0 critical blockers ✅

**Test Coverage:**
- Current: 0%
- Target (Session 009): 30%

---

## Session Metadata

**Document Version:** 1.0  
**Created:** 2025-11-18  
**Status:** READY TO EXECUTE  
**Estimated Completion:** 2025-11-19 or 2025-11-20  
**Total Estimated Time:** 1-2 days

**Agents Used:** 15  
**Commands Used:** 12  
**Skills Activated:** 10  
**Files Modified:** 8  

**Session Owner:** Development Team  
**Reviewers:** Security Team, QA Team  
**Deployment Approval:** Required after all P0 blockers resolved

---

**END OF SESSION INSTRUCTIONS**
