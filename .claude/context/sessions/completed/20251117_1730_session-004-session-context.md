---
session_number: 4
title: "Maestro Chatbot Restoration (P0 - CRITICAL)"
priority: P0
status: pending
estimated_time: "30-45 minutes"
token_budget:
  plugins: 18000
  code_scope: 12000
  testing: 8000
  total: 38000
  remaining: 162000
dependencies:
  - session_1.md (INCOMPLETE)
  - session_2.md (COMPLETED)
  - session_3.md (BLOCKED)
next_session: session_3.md
blocking_critical: true
---

# Session 4: Maestro Chatbot Restoration (P0 - CRITICAL)

## 🚨 CRITICAL BLOCKER - ALL CHATBOT FEATURES NON-FUNCTIONAL

**Status:** 🔴 COMPLETELY NON-FUNCTIONAL  
**Impact:** Blocking Sessions 3-6, 20-30% of system features unavailable

---

## 🎯 Session Scope

**Objective:** Restore full Maestro AI chatbot functionality

### Affected Directories
- `app/utils/chatbot/maestro/` (IndentationError + utility imports)
- `app/api/v1/features/maestro/` (endpoint definitions)
- `app/api/v1/chatbot/` (OpenAI usage)
- `static/js/chatbot/maestro/` (frontend URL mismatch)
- `requirements.txt` (OpenAI package)

### System Architecture
**Maestro Chatbot:** Persona-based AI assistant with:
- 4 specialized personas (HR-Pro, Compliance-Pro, Payroll-Pro, Cookery-Pro)
- RAG with MongoDB vector search
- OpenAI GPT-4 integration (gpt-4.1-mini)
- Voyage AI embeddings (voyage-3-large)
- Persistent conversation memory

---

## 📦 Required Plugins

```bash
# Core Python debugging
/plugin install python-development

# Error analysis & debugging
/plugin install error-debugging

# Debugging strategies
/plugin install developer-essentials

# Backend/API work
/plugin install backend-development

# Optional: Frontend JavaScript fix
/plugin install frontend-mobile-development
```

**Plugin Purposes:**
- `python-development`: Python-pro agent, debugging skills
- `error-debugging`: debugger + error-detective agents
- `developer-essentials`: debugging-strategies skill
- `backend-development`: backend-architect agent, API patterns
- `frontend-mobile-development`: JavaScript/frontend fixes

---

## ✅ Critical Issues to Resolve

### Issue #1: IndentationError (P0 - CRITICAL)

**Location:** `app/utils/chatbot/maestro/__init__.py:158`

**Error:**
```
IndentationError: unindent does not match any outer indentation level
```

**Impact:** 3 utility modules cannot import, entire chatbot system fails

**Affected Imports:**
```python
from app.utils.chatbot.maestro.enhanced_cache_utils import *
from app.utils.chatbot.maestro.security_utils import *
from app.utils.chatbot.maestro.performance_monitor_utils import *
```

**Tasks:**
- [ ] Open `app/utils/chatbot/maestro/__init__.py`
- [ ] Navigate to line 158
- [ ] Check indentation level (must be 0, 4, 8, 12 spaces)
- [ ] Convert tabs to spaces if present
- [ ] Verify block structure (function/class/module)
- [ ] Test import: `.venv/bin/python -c "import app.utils.chatbot.maestro.enhanced_cache_utils"`

**Probable Causes:**
- Mixed tabs and spaces
- Incorrect indentation level (not multiple of 4)
- Misaligned code block
- Extra/missing indentation in control structure

---

### Issue #2: Missing OpenAI Package (P0 - CRITICAL)

**Error:**
```
ModuleNotFoundError: No module named 'openai'
Location: app/api/v1/chatbot/responses.py:1406
```

**Impact:** GPT-4 API calls fail, all chat requests return 500 error

**Current State:**
- Listed in requirements.txt: `openai==1.35.12`
- Actually installed: NO
- Recommended version: `openai>=1.58.1`

**Tasks:**
- [ ] Verify OPENAI_API_KEY in `.env`
- [ ] Install: `.venv/bin/pip install openai>=1.58.1`
- [ ] Verify: `.venv/bin/python -c "import openai; print(openai.__version__)"`
- [ ] Update requirements.txt to `openai>=1.58.1`
- [ ] Test OpenAI client initialization

**Dependencies to verify:**
- httpx (installed: 0.27.0)
- pydantic
- typing-extensions

---

### Issue #3: Frontend/Backend URL Mismatch (P1 - HIGH)

**The Problem:**

**Frontend calls:**
```javascript
// File: static/js/chatbot/maestro/maestro.js (line ~1401)
const endpoint = "/api/v1/chatbot/maestro/respond";
// Result: 404 Not Found
```

**Backend provides:**
```python
# File: app/api/v1/features/maestro/bp.py
# Registered at: /api/v1/maestro/respond
# Result: 500 (due to Issues #1 and #2)
```

**Tasks:**
- [ ] Open `static/js/chatbot/maestro/maestro.js`
- [ ] Find endpoint definition (around line 1401)
- [ ] Change: `/api/v1/chatbot/maestro/respond` → `/api/v1/maestro/respond`
- [ ] Test in browser console

---

## 🎯 Success Criteria

✅ **All 3 maestro utility modules import without errors**  
✅ **OpenAI client initializes successfully**  
✅ **Health endpoint returns 200: `GET /api/v1/maestro/health`**  
✅ **Chat endpoint returns 200: `POST /api/v1/maestro/respond`**  
✅ **All 4 personas respond correctly**  
✅ **Frontend chat interface displays messages**  
✅ **No IndentationError in logs**  
✅ **No 500 errors from maestro endpoints**

---

## 📊 Token Budget Breakdown

| Component | Tokens | Notes |
|-----------|--------|-------|
| Plugins | 18K | python-development, error-debugging, developer-essentials, backend-development |
| Code Scope | 12K | Focused on maestro utilities, OpenAI install, JS endpoint fix |
| Testing | 8K | Import verification, endpoint testing, frontend testing |
| **Total** | **38K** | Critical P0 resolution |
| **Remaining** | **162K** | Available for remaining work |

---

## 🚀 Execution Workflow

### Step 1: Context Restore & Assessment
```bash
# Load project context
# Review maestro-report.md and maestro-report.json
# Confirm all three issues are present
```

### Step 2: Fix IndentationError
```bash
# Use python-pro agent + debugging-strategies skill
# Open app/utils/chatbot/maestro/__init__.py
# Fix line 158 indentation
# Verify: .venv/bin/python -c "import app.utils.chatbot.maestro.enhanced_cache_utils"
```

### Step 3: Install OpenAI Package
```bash
# Verify API key exists
.venv/bin/python -c "import os; print('API Key:', 'SET' if os.getenv('OPENAI_API_KEY') else 'MISSING')"

# Install OpenAI
.venv/bin/pip install openai>=1.58.1

# Verify installation
.venv/bin/python -c "import openai; print(f'OpenAI version: {openai.__version__}')"

# Test client initialization
.venv/bin/python -c "from openai import OpenAI; import os; client = OpenAI(api_key=os.getenv('OPENAI_API_KEY')); print('✅ Client OK')"
```

### Step 4: Fix Frontend URL
```javascript
// File: static/js/chatbot/maestro/maestro.js
// Line ~1401

// BEFORE:
const endpoint = "/api/v1/chatbot/maestro/respond";

// AFTER:
const endpoint = "/api/v1/maestro/respond";
```

### Step 5: Comprehensive Testing
```bash
# Test 1: Import verification
.venv/bin/python -c "from app.utils.chatbot.maestro import *; print('✅ All imports OK')"

# Test 2: Health endpoint
curl -X GET http://localhost:5000/api/v1/maestro/health
# Expected: {"ok": true}

# Test 3: Chat endpoint
curl -X POST http://localhost:5000/api/v1/maestro/respond \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello", "persona": "hr-pro", "session_id": "test-123"}'
# Expected: 200 with GPT-4 response

# Test 4: Frontend UI
# Open browser, navigate to chat interface
# Send test message
# Verify response displays
```

---

## 📋 Verification Checklist

### Code Quality
- [ ] No IndentationError in any maestro modules
- [ ] All imports pass lint checks
- [ ] OpenAI package installed (version >=1.58.1)
- [ ] Frontend endpoint URL matches backend
- [ ] No mixed tabs/spaces in Python files

### Functionality
- [ ] Health endpoint returns 200 OK
- [ ] Chat endpoint returns 200 with valid GPT-4 response
- [ ] All 4 personas respond correctly:
  - [ ] HR-Pro (employment law, payroll)
  - [ ] Compliance-Pro (food safety, OHS, RSA)
  - [ ] Payroll-Pro (Australian tax, leave entitlements)
  - [ ] Cookery-Pro (cooking techniques, recipes)
- [ ] Frontend chat interface functional
- [ ] Conversation memory persists
- [ ] RAG retrieval working (if enabled)

### Testing
- [ ] Import tests pass (all 3 utility modules)
- [ ] Endpoint tests pass (all routes return 200)
- [ ] Persona tests pass (4/4 personas respond)
- [ ] Frontend tests pass (UI displays messages)
- [ ] No console errors in browser
- [ ] No 500 errors in Flask logs

---

## 🔄 Impact Cascade Resolution

**Current State (BROKEN):**
```
IndentationError (line 158)
    ↓ blocks
3 Utility Module Imports
    ↓ blocks
Maestro Initialization
    ↓ blocks
All Chatbot Endpoints
    ↓ blocks
Frontend Chat Interface
    ↓ blocks
All 4 Personas
    ↓ blocks
RAG Functionality
```

**After Session 4 (FIXED):**
```
✅ Clean imports
    ↓ enables
✅ Maestro initialization
    ↓ enables
✅ OpenAI client ready
    ↓ enables
✅ All endpoints functional (200 OK)
    ↓ enables
✅ Frontend chat working
    ↓ enables
✅ All 4 personas operational
    ↓ enables
✅ Full RAG functionality
    ↓ enables
✅ Sessions 3-6 unblocked
```

---

## 📄 Next Steps

Upon successful completion:
1. Update Session 1 status to COMPLETE (was left incomplete)
2. Save project-context (remove P0 blocker)
3. Save session-context (mark session-004 complete)
4. Unblock Session 3 (Calendar Events API)
5. Add maestro endpoint tests to test suite
6. Document chatbot usage in user guide

---

## 📝 Notes

- **HIGHEST PRIORITY** - This is a P0 blocker affecting 20-30% of system features
- All operations must use `.venv` for Python
- Test incrementally: fix one issue, verify, then proceed to next
- Use hybrid orchestration: Sonnet for diagnosis, Haiku for fixes
- Expected resolution time: 30-45 minutes
- All chatbot features have been non-functional since initial deployment

### Risk Mitigation
- **Risk:** Additional issues discovered during fix
  - **Mitigation:** Phase-based approach, test after each fix
- **Risk:** Cascading import errors
  - **Mitigation:** Fix one issue at a time, verify incrementally
- **Risk:** OpenAI API compatibility issues
  - **Mitigation:** Install known compatible version (1.58.1)

### Contingency Plans
- If IndentationError persists: Use Black auto-formatter
- If OpenAI import fails: Clear pip cache, reinstall with --force-reinstall
- If endpoints still fail: Enable Flask debug mode, check logs

### File Locations Quick Reference
```
IndentationError:     app/utils/chatbot/maestro/__init__.py:158
OpenAI Import:        app/api/v1/chatbot/responses.py:1406
Frontend URL:         static/js/chatbot/maestro/maestro.js:~1401
Endpoint Definitions: app/api/v1/features/maestro/bp.py
Requirements:         requirements.txt:123
Environment:          .env (OPENAI_API_KEY)
```
