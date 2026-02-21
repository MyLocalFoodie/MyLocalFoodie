# Session 007 - Maestro Chat Overhaul & Recipe Search Fix

**Date:** 2025-11-18 (Planned)
**Status:** 📋 PLANNED - Ready to Execute
**Session Focus:** Feature Development & UI/UX Improvements
**Priority:** HIGH - User-Facing Features
**Estimated Duration:** 1-2 days

---

## Session Objectives

**PRIMARY OBJECTIVES:**
1. ✅ Comprehensive Maestro Chat Feature Overhaul
2. ✅ Recipe Search Functionality Repair & Enhancement
3. ⏳ Begin Test Suite Foundation (if time permits)

**STRATEGIC GOALS:**
- Modernize Maestro Chat UI/UX with global fonts and clean styling
- Fix and validate OpenAI Responses API integration for personas
- Restore recipe search functionality (venue/user/global filtering)
- Ensure recipe card icons display correctly in right-panel
- Apply learnings from Session 006 security fixes

---

## Background Context

### Current State Assessment
- **Maestro Chat:** Functional but UI needs modernization
- **Recipe Search:** Currently not working - filtering broken
- **Production Readiness:** 65-70% (post-Session 006)
- **P0 Blockers Remaining:** 1 (testing suite - deferred)

### Session 006 Achievements
- ✅ 11 of 12 P0 blockers resolved
- ✅ Security infrastructure in place (NoSQL prevention)
- ✅ Structured logging implemented
- ✅ Code quality improved (print statements replaced)

### Why This Session?
1. User-facing features need attention after infrastructure work
2. Maestro Chat is a key differentiator - needs polish
3. Recipe Search is core functionality - must work reliably
4. Build on security foundation from Session 006

---

## Phase 1: Maestro Chat Overhaul (HIGH PRIORITY)

### Objective
Transform Maestro Chat into a modern, polished, professional AI chatbot interface with properly configured OpenAI integration.

---

### Task 1.1: UI/UX Modernization

#### Global Fonts Implementation
**Goal:** Consistent, modern typography across Maestro Chat interface

**Files to Modify:**
- `static/css/maestro.css` or create `static/css/maestro-modern.css`
- `templates/chatbot/maestro.html`

**Changes Required:**
- [ ] Implement global font stack (e.g., Inter, SF Pro, system fonts)
  ```css
  :root {
    --font-primary: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    --font-mono: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
  }
  ```
- [ ] Apply consistent font sizes and weights
  ```css
  --text-xs: 0.75rem;   /* 12px */
  --text-sm: 0.875rem;  /* 14px */
  --text-base: 1rem;    /* 16px */
  --text-lg: 1.125rem;  /* 18px */
  --text-xl: 1.25rem;   /* 20px */
  ```
- [ ] Set proper line heights for readability
  ```css
  --leading-tight: 1.25;
  --leading-normal: 1.5;
  --leading-relaxed: 1.75;
  ```

**Validation:**
- Fonts load correctly across all browsers
- Text is readable and professional
- Consistent hierarchy maintained

---

#### Left-Panel Styling Modernization
**Goal:** Clean, modern left-panel design for Maestro Chat interface

**Current Issues:**
- Outdated styling patterns
- Inconsistent spacing
- Poor visual hierarchy
- Lacks modern design patterns

**Files to Modify:**
- `templates/chatbot/maestro.html` - Left panel HTML structure
- `static/css/maestro.css` - Left panel styles
- `static/js/chatbot/maestro/maestro.js` - Left panel interactions

**Design Requirements:**
```css
/* Modern left-panel styling */
.maestro-left-panel {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
}

/* Persona selection cards */
.persona-card {
  background: rgba(255, 255, 255, 0.1);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 8px;
  padding: 16px;
  transition: all 0.3s ease;
  cursor: pointer;
}

.persona-card:hover {
  background: rgba(255, 255, 255, 0.2);
  transform: translateY(-2px);
  box-shadow: 0 8px 12px -2px rgba(0, 0, 0, 0.2);
}

.persona-card.active {
  background: rgba(255, 255, 255, 0.25);
  border-color: rgba(255, 255, 255, 0.4);
}
```

**Left-Panel Components:**
1. **Persona Selector**
   - Modern card-based design
   - Icon + name + description
   - Active state styling
   - Smooth transitions

2. **Chat History**
   - Condensed view of recent conversations
   - Clear visual distinction
   - Clickable to load previous chats

3. **Actions Panel**
   - New conversation button
   - Clear chat button
   - Settings/preferences

**Changes Required:**
- [ ] Implement modern card-based persona selector
- [ ] Add glassmorphism effects for depth
- [ ] Improve spacing and alignment
- [ ] Add smooth transitions and hover states
- [ ] Implement active persona highlighting
- [ ] Add icons for each persona (Chef, Manager, Accountant, HR)

**Validation:**
- Left panel looks modern and professional
- All personas are clearly distinguishable
- Hover and active states work smoothly
- Responsive on different screen sizes

---

### Task 1.2: OpenAI Responses API Integration

#### Current State Analysis
**Goal:** Verify and fix OpenAI API integration for persona responses

**Files to Investigate:**
- `app/api/v1/features/maestro/bp.py` - Main chat endpoint
- `app/utils/chatbot/maestro/maestro_tools.py` - OpenAI client
- `app/utils/chatbot/maestro/maestro_utils.py` - Response utilities
- `app/api/v1/features/maestro/personas/*` - Persona configs

**Required Checks:**
- [ ] Verify OpenAI client initialization
- [ ] Check API key configuration
- [ ] Validate persona prompts and system messages
- [ ] Test response generation flow
- [ ] Verify error handling for API failures

**Expected Flow:**
```python
# 1. User sends message
POST /api/v1/maestro/chat
{
  "message": "How do I cost a recipe?",
  "persona": "executive-chef"
}

# 2. Backend processes
- Load persona configuration
- Build system prompt from persona
- Add user message to conversation
- Call OpenAI Chat Completions API
- Stream or return full response

# 3. Return response
{
  "ok": true,
  "output": "AI response here...",
  "persona": "executive-chef"
}
```

---

#### Persona System Configuration

**Goal:** Ensure all 4 personas are correctly configured with OpenAI

**Personas to Validate:**
1. **Executive Chef** - Culinary expertise
2. **Business Manager** - Operational insights
3. **Accountant** - Financial guidance
4. **Human Resource Manager** - Staffing & compliance

**Configuration Requirements for Each Persona:**
```python
# Example: Executive Chef Persona Config
{
  "name": "Executive Chef",
  "role": "expert_chef",
  "system_prompt": """You are an experienced Executive Chef with deep knowledge of:
    - Recipe development and costing
    - Culinary techniques and methods
    - Ingredient sourcing and quality
    - Menu planning and optimization
    - Kitchen operations and efficiency

    Provide professional, actionable advice in a friendly, approachable manner.
    """,
  "temperature": 0.7,
  "max_tokens": 500,
  "model": "gpt-4"
}
```

**Files to Modify:**
- [ ] `app/api/v1/features/maestro/personas/executive-chef/bp.py`
- [ ] `app/api/v1/features/maestro/personas/business-manager/bp.py`
- [ ] `app/api/v1/features/maestro/personas/accountant/bp.py`
- [ ] `app/api/v1/features/maestro/personas/hr-pro/bp.py`

**Changes Required:**
- [ ] Verify persona system prompts are clear and effective
- [ ] Ensure temperature and max_tokens are appropriate
- [ ] Add conversation context handling
- [ ] Implement conversation history management
- [ ] Add persona-specific tool functions if needed

**Integration with OpenAI:**
```python
from openai import OpenAI

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def generate_response(persona: str, message: str, history: list) -> str:
    """Generate AI response using OpenAI Chat Completions API."""

    # Load persona configuration
    persona_config = load_persona_config(persona)

    # Build messages array
    messages = [
        {"role": "system", "content": persona_config["system_prompt"]},
        *history,  # Previous conversation
        {"role": "user", "content": message}
    ]

    # Call OpenAI API
    response = client.chat.completions.create(
        model=persona_config.get("model", "gpt-4"),
        messages=messages,
        temperature=persona_config.get("temperature", 0.7),
        max_tokens=persona_config.get("max_tokens", 500)
    )

    return response.choices[0].message.content
```

**Validation:**
- [ ] All 4 personas respond correctly
- [ ] Responses are contextually appropriate
- [ ] Conversation history is maintained
- [ ] Error handling works for API failures
- [ ] Rate limiting is respected

---

#### OpenAI Integration Skill Application

**Use the `openai-integration` skill to:**
- [ ] Review current OpenAI client implementation
- [ ] Identify best practices for Chat Completions API
- [ ] Implement proper error handling
- [ ] Add retry logic for transient failures
- [ ] Optimize token usage
- [ ] Implement streaming responses (if desired)

**Skill Invocation:**
```bash
/backend-development:openai-integration
```

**Expected Improvements:**
1. Robust error handling
2. Efficient token management
3. Proper conversation context
4. Streaming support (optional)
5. Cost optimization

---

### Task 1.3: Maestro Chat Right-Panel (Main Content)

#### Chat Interface Modernization
**Goal:** Modern, clean chat message display area

**Components:**
1. **Message Bubbles**
   - User messages: Right-aligned, blue background
   - AI messages: Left-aligned, gray background
   - Proper spacing and padding
   - Markdown rendering support

2. **Loading States**
   - Typing indicator while AI generates response
   - Smooth animations

3. **Message Actions**
   - Copy message button
   - Regenerate response
   - Thumbs up/down feedback (optional)

**CSS Requirements:**
```css
/* User message */
.message-user {
  background: #3b82f6;
  color: white;
  border-radius: 18px 18px 4px 18px;
  padding: 12px 16px;
  margin-left: auto;
  max-width: 70%;
}

/* AI message */
.message-ai {
  background: #f3f4f6;
  color: #1f2937;
  border-radius: 18px 18px 18px 4px;
  padding: 12px 16px;
  margin-right: auto;
  max-width: 70%;
}

/* Typing indicator */
.typing-indicator {
  display: flex;
  gap: 4px;
}

.typing-indicator span {
  width: 8px;
  height: 8px;
  background: #9ca3af;
  border-radius: 50%;
  animation: bounce 1.4s infinite ease-in-out;
}
```

**Changes Required:**
- [ ] Implement modern message bubble design
- [ ] Add typing indicator animation
- [ ] Support markdown rendering in AI responses
- [ ] Add copy-to-clipboard functionality
- [ ] Implement smooth scroll to latest message
- [ ] Add message timestamps (optional)

**Validation:**
- Messages display clearly and professionally
- Typing indicator shows during AI generation
- Markdown renders correctly (code blocks, lists, bold, etc.)
- Chat scrolls smoothly to new messages

---

### Task 1.4: Maestro Chat Input Area

#### Modern Input Design
**Goal:** Clean, accessible message input with modern UX patterns

**Components:**
1. **Text Input**
   - Multi-line textarea with auto-expand
   - Placeholder text
   - Character count (optional)

2. **Send Button**
   - Modern icon button
   - Disabled state when empty
   - Loading state during API call

3. **Additional Actions**
   - Attach file button (future)
   - Voice input button (future)

**CSS Requirements:**
```css
.chat-input-container {
  display: flex;
  gap: 12px;
  padding: 16px;
  background: white;
  border-top: 1px solid #e5e7eb;
  align-items: flex-end;
}

.chat-textarea {
  flex: 1;
  min-height: 44px;
  max-height: 200px;
  padding: 12px 16px;
  border: 1px solid #d1d5db;
  border-radius: 12px;
  font-family: var(--font-primary);
  font-size: 14px;
  resize: none;
  transition: border-color 0.2s;
}

.chat-textarea:focus {
  outline: none;
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

.send-button {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: #3b82f6;
  color: white;
  border: none;
  cursor: pointer;
  transition: all 0.2s;
}

.send-button:hover:not(:disabled) {
  background: #2563eb;
  transform: scale(1.05);
}

.send-button:disabled {
  background: #9ca3af;
  cursor: not-allowed;
}
```

**JavaScript Requirements:**
```javascript
// Auto-expand textarea
textarea.addEventListener('input', function() {
  this.style.height = 'auto';
  this.style.height = this.scrollHeight + 'px';
});

// Enable send button only when text present
textarea.addEventListener('input', function() {
  sendButton.disabled = this.value.trim().length === 0;
});

// Send on Enter (Shift+Enter for new line)
textarea.addEventListener('keydown', function(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});
```

**Changes Required:**
- [ ] Implement auto-expanding textarea
- [ ] Add send button with proper states
- [ ] Handle Enter key for sending (Shift+Enter for new line)
- [ ] Add smooth transitions and animations
- [ ] Implement loading state during AI response

**Validation:**
- Textarea expands/contracts smoothly
- Send button enables/disables correctly
- Enter key sends message
- Shift+Enter creates new line
- Loading state prevents duplicate sends

---

## Phase 2: Recipe Search Functionality Repair (HIGH PRIORITY)

### Objective
Restore and enhance recipe search functionality with proper filtering for venue recipes, user recipes, and global recipes.

---

### Task 2.1: Assess Current State

#### Investigation Required
**Files to Analyze:**
- [ ] `app/api/v1/features/recipe_search/bp.py` - Search API endpoint
- [ ] `app/models/recipe/recipe_models.py` - Recipe model
- [ ] `static/js/recipe_search.js` - Frontend search logic
- [ ] `templates/recipe/recipe_search.html` - Search UI

**Questions to Answer:**
1. Is the search API endpoint functional?
2. Are database queries working?
3. Is the filtering logic correct?
4. Is the frontend properly calling the API?
5. Are recipe cards rendering?
6. Are icons/images loading?

**Testing Steps:**
```bash
# Test API directly
curl -X GET "http://localhost:5000/api/v1/recipe-search/search?query=pasta"

# Test with filters
curl -X GET "http://localhost:5000/api/v1/recipe-search/search?query=pasta&scope=venue"

# Check database connection
# Check recipe model queries
# Verify frontend API calls
```

---

### Task 2.2: Recipe Search API Fixes

#### Search Endpoint Requirements
**File:** `app/api/v1/features/recipe_search/bp.py`

**Expected Functionality:**
```python
@bp.get("/search")
@sanitize_request_args(['query', 'scope', 'venue_id', 'user_id', 'page', 'per_page'])
def search_recipes():
    """
    Search recipes with filtering by scope.

    Query Parameters:
    - query: Search text (matches recipe name, description, ingredients)
    - scope: 'venue', 'user', 'global', or 'all' (default: 'all')
    - venue_id: Filter by specific venue (required if scope='venue')
    - user_id: Filter by specific user (required if scope='user')
    - page: Page number (default: 1)
    - per_page: Results per page (default: 20, max: 100)

    Returns:
    {
      "success": true,
      "data": [
        {
          "id": "recipe_id",
          "name": "Recipe Name",
          "description": "Description",
          "image_url": "path/to/image",
          "scope": "venue|user|global",
          "venue_id": "venue_id",
          "created_by": "user_id",
          "cost_per_serving": 5.50
        },
        ...
      ],
      "count": 20,
      "total": 150,
      "page": 1,
      "pages": 8
    }
    ```

**Filtering Logic:**
```python
def build_recipe_query(query_text, scope, venue_id, user_id):
    """Build MongoEngine query based on filters."""
    from mongoengine import Q

    # Base text search
    text_filter = Q(name__icontains=query_text) | Q(description__icontains=query_text)

    # Scope filtering
    if scope == 'venue':
        if not venue_id:
            raise ValueError("venue_id required for scope='venue'")
        scope_filter = Q(venue_id=venue_id)
    elif scope == 'user':
        if not user_id:
            raise ValueError("user_id required for scope='user'")
        scope_filter = Q(created_by=user_id)
    elif scope == 'global':
        scope_filter = Q(is_global=True)
    else:  # scope == 'all'
        scope_filter = Q()  # No filter

    # Combine filters
    return text_filter & scope_filter
```

**Changes Required:**
- [ ] Implement proper scope filtering (venue/user/global)
- [ ] Add NoSQL injection prevention (@sanitize_request_args)
- [ ] Implement pagination correctly
- [ ] Add proper error handling
- [ ] Return standardized response format
- [ ] Add logging for debugging

**Validation:**
- Search returns correct results
- Venue filtering works (only shows venue's recipes)
- User filtering works (only shows user's recipes)
- Global filtering works (only shows global recipes)
- Pagination works correctly
- Error handling prevents crashes

---

### Task 2.3: Recipe Card Display Fix

#### Right-Panel Recipe Card Rendering
**Goal:** Display recipe cards with icons, images, and proper information in right-panel

**Files to Modify:**
- [ ] `templates/recipe/recipe_search.html` - Recipe card HTML
- [ ] `static/css/recipe_cards.css` - Card styling
- [ ] `static/js/recipe_search.js` - Card rendering logic

**Recipe Card Components:**
1. **Card Header**
   - Recipe image/icon
   - Recipe type badge (venue/user/global)
   - Favorite button

2. **Card Body**
   - Recipe name (title)
   - Description (truncated)
   - Cost per serving
   - Serving size

3. **Card Footer**
   - View recipe button
   - Edit button (if owner)
   - Share button

**Recipe Card HTML Structure:**
```html
<div class="recipe-card" data-recipe-id="{{ recipe.id }}">
  <div class="recipe-card-header">
    <img src="{{ recipe.image_url or '/static/img/recipe-placeholder.png' }}"
         alt="{{ recipe.name }}"
         class="recipe-card-image">
    <span class="recipe-badge recipe-badge-{{ recipe.scope }}">
      {{ recipe.scope }}
    </span>
    <button class="favorite-btn" data-recipe-id="{{ recipe.id }}">
      <i class="icon-heart"></i>
    </button>
  </div>

  <div class="recipe-card-body">
    <h3 class="recipe-card-title">{{ recipe.name }}</h3>
    <p class="recipe-card-description">
      {{ recipe.description[:100] }}...
    </p>
    <div class="recipe-card-meta">
      <span class="recipe-cost">
        ${{ recipe.cost_per_serving|round(2) }}/serving
      </span>
      <span class="recipe-servings">
        {{ recipe.servings }} servings
      </span>
    </div>
  </div>

  <div class="recipe-card-footer">
    <button class="btn btn-primary" onclick="viewRecipe('{{ recipe.id }}')">
      View Recipe
    </button>
    {% if recipe.can_edit %}
    <button class="btn btn-secondary" onclick="editRecipe('{{ recipe.id }}')">
      Edit
    </button>
    {% endif %}
  </div>
</div>
```

**CSS Styling:**
```css
.recipe-card {
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  overflow: hidden;
  transition: all 0.3s ease;
}

.recipe-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 16px rgba(0, 0, 0, 0.15);
}

.recipe-card-image {
  width: 100%;
  height: 200px;
  object-fit: cover;
}

.recipe-badge {
  position: absolute;
  top: 12px;
  right: 12px;
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 600;
  text-transform: uppercase;
}

.recipe-badge-venue { background: #3b82f6; color: white; }
.recipe-badge-user { background: #10b981; color: white; }
.recipe-badge-global { background: #f59e0b; color: white; }
```

**Icon Display Requirements:**
- [ ] Recipe type icons (venue/user/global badges)
- [ ] Placeholder image if no recipe image
- [ ] Category icons (appetizer, main, dessert, etc.)
- [ ] Dietary icons (vegetarian, vegan, gluten-free, etc.)

**Changes Required:**
- [ ] Create modern recipe card component
- [ ] Add recipe image handling (with fallback)
- [ ] Implement recipe type badges
- [ ] Add icon display for categories and dietary info
- [ ] Implement hover effects and animations
- [ ] Add responsive grid layout for cards

**Validation:**
- Recipe cards render in right-panel
- Images load correctly (or show placeholder)
- Badges display recipe scope correctly
- Icons show for categories and dietary info
- Hover effects work smoothly
- Cards are responsive on different screen sizes

---

### Task 2.4: Frontend Recipe Search Integration

#### JavaScript Search Implementation
**File:** `static/js/recipe_search.js`

**Required Functionality:**
```javascript
class RecipeSearch {
  constructor() {
    this.searchInput = document.getElementById('recipe-search-input');
    this.scopeFilter = document.getElementById('scope-filter');
    this.resultsContainer = document.getElementById('recipe-results');
    this.currentPage = 1;
    this.perPage = 20;

    this.init();
  }

  init() {
    // Debounced search on input
    this.searchInput.addEventListener('input',
      this.debounce(() => this.performSearch(), 500)
    );

    // Filter change
    this.scopeFilter.addEventListener('change', () => {
      this.currentPage = 1;
      this.performSearch();
    });
  }

  async performSearch() {
    const query = this.searchInput.value.trim();
    const scope = this.scopeFilter.value;

    if (query.length < 2) {
      this.clearResults();
      return;
    }

    try {
      const params = new URLSearchParams({
        query,
        scope,
        page: this.currentPage,
        per_page: this.perPage
      });

      const response = await fetch(`/api/v1/recipe-search/search?${params}`);
      const data = await response.json();

      if (data.success) {
        this.renderResults(data.data, data.total, data.pages);
      } else {
        this.showError(data.error);
      }
    } catch (error) {
      console.error('Search error:', error);
      this.showError('Failed to search recipes');
    }
  }

  renderResults(recipes, total, pages) {
    // Clear previous results
    this.resultsContainer.innerHTML = '';

    if (recipes.length === 0) {
      this.showNoResults();
      return;
    }

    // Render recipe cards
    recipes.forEach(recipe => {
      const card = this.createRecipeCard(recipe);
      this.resultsContainer.appendChild(card);
    });

    // Render pagination
    this.renderPagination(pages);
  }

  createRecipeCard(recipe) {
    const card = document.createElement('div');
    card.className = 'recipe-card';
    card.innerHTML = `
      <!-- Recipe card HTML from Task 2.3 -->
    `;
    return card;
  }

  debounce(func, wait) {
    let timeout;
    return function(...args) {
      clearTimeout(timeout);
      timeout = setTimeout(() => func.apply(this, args), wait);
    };
  }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
  new RecipeSearch();
});
```

**Changes Required:**
- [ ] Implement debounced search (avoid API spam)
- [ ] Add proper error handling
- [ ] Implement loading states (spinner during search)
- [ ] Add "No results" message
- [ ] Implement pagination controls
- [ ] Add filter change handling
- [ ] Cache recent searches (optional)

**Validation:**
- Search works without spamming API
- Loading indicator shows during search
- Results render correctly in right-panel
- "No results" message displays when appropriate
- Pagination works
- Filters update results correctly

---

## Phase 3: Test Suite Foundation (TIME PERMITTING)

### Objective
Begin implementing comprehensive test suite (deferred from Session 006)

---

### Task 3.1: Pytest Infrastructure Setup

**If Time Permits:**
- [ ] Create `tests/` directory structure
- [ ] Configure `pytest.ini`
- [ ] Set up `conftest.py` with fixtures
- [ ] Create test database configuration
- [ ] Configure coverage reporting

**Priority:** LOW (only if Phases 1-2 complete early)

---

## Success Criteria

### Maestro Chat (Phase 1)
- [ ] Global fonts applied consistently
- [ ] Left-panel has modern, clean styling
- [ ] Persona cards are visually appealing
- [ ] OpenAI API integration working for all 4 personas
- [ ] Chat messages display in modern bubbles
- [ ] Typing indicator shows during AI generation
- [ ] Input area is clean and functional
- [ ] Overall UI feels polished and professional

### Recipe Search (Phase 2)
- [ ] Search API endpoint functional
- [ ] Venue filtering works correctly
- [ ] User filtering works correctly
- [ ] Global filtering works correctly
- [ ] Recipe cards display in right-panel
- [ ] Recipe images/icons load correctly
- [ ] Recipe type badges display correctly
- [ ] Search is responsive and fast
- [ ] NoSQL injection prevention applied

### Testing (Phase 3 - Optional)
- [ ] Pytest infrastructure created (if time)
- [ ] Initial tests written (if time)

---

## Risk Assessment

### High Risk
- **OpenAI API Integration:** May require debugging if not configured correctly
- **Recipe Search Database:** Queries may need optimization
- **Frontend-Backend Integration:** May have async/state management issues

### Medium Risk
- **CSS Styling:** Browser compatibility issues
- **Icon Loading:** Path issues or missing assets
- **Pagination:** Off-by-one errors common

### Low Risk
- **Font Loading:** Well-established patterns
- **Hover Effects:** CSS transitions are reliable

---

## Dependencies & Blockers

### External Dependencies
- OpenAI API key must be configured
- Database must have recipe data for testing
- Static assets (icons, images) must exist

### Potential Blockers
- OpenAI API quota limits
- Missing recipe data in database
- Frontend framework conflicts

---

## Estimated Effort Breakdown

| Phase | Tasks | Hours | Priority |
|-------|-------|-------|----------|
| **Phase 1: Maestro Chat** | UI/UX + OpenAI | 6-8 | HIGH |
| - UI Modernization | Fonts, left-panel, styling | 3-4 | HIGH |
| - OpenAI Integration | API, personas config | 2-3 | HIGH |
| - Testing & Polish | Validation, fixes | 1 | HIGH |
| **Phase 2: Recipe Search** | Search + Display | 4-6 | HIGH |
| - API Assessment & Fix | Search endpoint, queries | 2-3 | HIGH |
| - Frontend Integration | Search UI, cards | 2-3 | HIGH |
| **Phase 3: Testing** | If time permits | 2+ | LOW |
| **TOTAL** | | **12-16** | |

**Realistic Timeline:** 1.5-2 days

---

## Session Categories (CLAUDE.md Compliance)

### Todos (Session Start)
- [ ] Implement global fonts for Maestro Chat
- [ ] Modernize left-panel styling
- [ ] Configure OpenAI persona system
- [ ] Verify OpenAI API integration
- [ ] Assess recipe search current state
- [ ] Fix recipe search API endpoint
- [ ] Implement recipe filtering (venue/user/global)
- [ ] Fix recipe card display in right-panel
- [ ] Ensure recipe icons load correctly
- [ ] Add NoSQL injection prevention to recipe search
- [ ] Test all features end-to-end
- [ ] Update documentation

### Completed
- (To be filled during session)

### Validated
- (To be filled during session)

### Next Session Recommended
- Complete test suite (Session 008 or dedicated testing session)
- API response format standardization (P1)
- Frontend design system implementation (P1)

---

## Session Files

**Context Files:**
- This file: `.claude/context/sessions/in-progress/20251118_1630_session-007-session-context.md`
- JSON: `.claude/context/sessions/in-progress/20251118_1630_session-007-session-context.json`

**Referenced Files:**
- Session 006: `.claude/context/sessions/completed/20251118_0010_session-006-session-context.md`
- Project Context: `.claude/context/20251118_1630_project-context.md` (to be created)
- CLAUDE.md: `.claude/CLAUDE.md`

---

## Notes

**IMPORTANT:** This session focuses on user-facing features after infrastructure work in Session 006.

**Session Can Be Split:**
- Session 007a: Maestro Chat Overhaul (6-8 hours)
- Session 007b: Recipe Search Fix (4-6 hours)
- Session 007c: Testing Foundation (if time)

**Skills to Use:**
- `/backend-development:openai-integration` - For Maestro Chat OpenAI fixes
- Standard development skills for UI/UX work

**Progress Tracking:** Update this file regularly with completion status and findings.

---

**Session Status:** 📋 PLANNED - Ready to Execute
**Priority:** HIGH - User-Facing Features
**Next Action:** Begin Phase 1 - Maestro Chat UI Modernization
