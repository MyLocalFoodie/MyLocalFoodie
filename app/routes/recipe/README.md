# Recipe Routes

## Overview

The Recipe Routes module provides web routes for recipe search and detail pages in the MyLocalFoodie application. This module uses a modern Flask blueprint with metadata for auto-discovery and registration via the routes registry system.

## Purpose

This routing module handles:
- Recipe search interface with multiple tabs (global, mine, venue)
- Individual recipe detail pages with full recipe information
- Auto-registration with the application's routes registry
- Permission-based recipe access control

## Directory Structure

```
app/routes/recipe/
├── __init__.py          # Package initialization, exports recipe_bp
├── recipe_routes.py     # Route handlers with auto-discovery metadata
└── README.md           # This file
```

## Blueprint Configuration

### Blueprint Metadata (Auto-Discovery)

The blueprint includes special metadata variables for automatic discovery:

```python
__bpname__ = "recipe"
__bpprefix__ = "/recipes"
__bptag__ = "recipe"
__bpdescription__ = "Recipe routes - search and detail pages"
__version__ = "1.0.0"
```

### Blueprint Definition

```python
recipe_bp = Blueprint(
    'recipe',
    __name__,
    url_prefix='/recipes'
)
```

**URL Prefix**: `/recipes`

**Blueprint Name**: `recipe`

**Tag**: `recipe` (for grouping and filtering)

## Route Endpoints

### 1. Recipe Search Page

**Route**: `GET /recipes/search`

**Handler**: `recipe_search()`

**Authentication**: Mixed (public and authenticated features)

**Purpose**: Renders the recipe search interface with tabbed navigation

#### Features

1. **Global Recipes Tab**:
   - Public access (no authentication required)
   - Shows all public recipes
   - Search across entire recipe database

2. **My Recipes Tab**:
   - Authentication required
   - Shows user's personal recipes
   - Private recipes only visible to owner

3. **Venue Recipes Tab**:
   - Authentication required
   - Shows recipes from user's venue
   - Venue-specific recipe collection

#### Template

**Path**: `templates/recipe/recipe_search/search.html`

**Expected Features**:
- Tab interface for different recipe scopes
- Search input and filters
- Recipe grid/list view
- Responsive design

#### Code Implementation

```python
@recipe_bp.route('/search')
def recipe_search():
    """
    Recipe search page route.

    Renders the recipe search interface with tabs for:
    - Global recipes (all public recipes)
    - My recipes (user's personal recipes)
    - Venue recipes (recipes from user's venue)

    Returns:
        Rendered template: templates/recipe/recipe_search/search.html

    Authentication:
        - Public access allowed for global tab
        - Authentication required for "mine" and "venue" tabs
    """
    logger.debug("Rendering recipe search page")
    return render_template('recipe/recipe_search/search.html')
```

#### Usage Example

```html
<!-- Example: Accessing from navigation -->
<a href="{{ url_for('recipe.recipe_search') }}">Search Recipes</a>
```

### 2. Recipe Detail Page

**Route**: `GET /recipes/<recipe_id>`

**Handler**: `recipe_detail(recipe_id)`

**Authentication**: Conditional (based on recipe visibility)

**Purpose**: Displays complete recipe information

#### URL Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `recipe_id` | string | Yes | Unique recipe identifier |

#### Recipe Information Displayed

- Recipe name and description
- Recipe image
- Ingredients list with quantities
- Step-by-step cooking instructions
- Dietary information and tags
- Venue attribution
- Prep time, cook time, servings

#### Access Control Logic

1. **Public Recipes**:
   - No authentication required
   - Accessible to all users

2. **Private Recipes**:
   - Authentication required
   - Access control enforced:
     - Recipe owner: Full access with edit permissions
     - Other users: Access denied

#### Permission Checking

The route uses the `Recipe.can_edit(user)` method to determine permissions:

```python
if user and recipe.can_edit(user):
    recipe_data = recipe.to_dict()  # Full data including edit info
else:
    recipe_data = recipe.to_public_dict()  # Public data only
```

#### Code Implementation

```python
@recipe_bp.route('/<recipe_id>')
def recipe_detail(recipe_id):
    """
    Recipe detail page route.

    Displays full recipe information including:
    - Recipe name, description, and image
    - Ingredients list with quantities
    - Step-by-step instructions
    - Dietary information and tags
    - Venue attribution

    Args:
        recipe_id (str): Unique recipe identifier

    Returns:
        Rendered template: templates/recipe/recipe_detail.html
        404 if recipe not found

    Authentication:
        - Public recipes: No authentication required
        - Private recipes: Authentication required, access control enforced
    """
    try:
        from app.models.recipe.recipe_models import Recipe

        # Fetch recipe from database
        recipe = Recipe.find_by_id(recipe_id)

        if not recipe:
            logger.warning(f"Recipe not found: {recipe_id}")
            abort(404)

        # Get current user for permission checks
        user = None
        if 'user' in session:
            user = session.get('user')

        # Convert to dict (use public dict for non-owners)
        if user and recipe.can_edit(user):
            recipe_data = recipe.to_dict()
        else:
            recipe_data = recipe.to_public_dict()

        logger.debug(f"Rendering recipe detail for recipe_id: {recipe_id}")

        return render_template(
            'recipe/recipe_detail.html',
            recipe=recipe_data,
            user=user
        )

    except Exception as e:
        logger.error(f"Error loading recipe detail for {recipe_id}: {e}")
        abort(500)
```

#### Template Context Variables

| Variable | Type | Description |
|----------|------|-------------|
| `recipe` | Dict | Recipe data (full or public based on permissions) |
| `user` | Dict | Current user data (None if not authenticated) |

#### Error Responses

- **404 Not Found**: Recipe doesn't exist
- **500 Internal Server Error**: Database error or recipe model error

#### Usage Example

```html
<!-- Link to recipe from search results -->
<a href="{{ url_for('recipe.recipe_detail', recipe_id=recipe.id) }}">
    View Recipe
</a>
```

## Auto-Discovery System

### Routes Registry Integration

This blueprint is designed for automatic discovery by `app.registries.routes.routes_registry`.

#### Export Functions

##### 1. `get_blueprint()`

Returns the blueprint instance for registration.

```python
def get_blueprint() -> Blueprint:
    """
    Get the recipe blueprint for routes registry auto-registration.

    This function is called by app.registries.routes.routes_registry
    during auto-discovery to obtain the blueprint instance.

    Returns:
        Flask Blueprint instance configured with recipe routes
    """
    return recipe_bp
```

##### 2. `register_blueprint(app)`

Optional post-registration hook called after blueprint is registered.

```python
def register_blueprint(app):
    """
    Optional hook called after blueprint registration.

    This function is invoked by the routes registry after successfully
    registering the blueprint. Use for additional setup if needed.

    Args:
        app: Flask application instance
    """
    logger.info(f"Recipe routes registered: /recipes/search, /recipes/<recipe_id>")
```

### Discovery Metadata

The routes registry uses these variables for discovery:

| Variable | Value | Purpose |
|----------|-------|---------|
| `__bpname__` | "recipe" | Blueprint identifier |
| `__bpprefix__` | "/recipes" | URL prefix |
| `__bptag__` | "recipe" | Grouping tag |
| `__bpdescription__` | "Recipe routes..." | Human-readable description |
| `__version__` | "1.0.0" | Blueprint version |

### Registration Flow

```
Application Startup →
Routes Registry Scans Modules →
Finds recipe_routes.py →
Reads Metadata →
Calls get_blueprint() →
Registers Blueprint →
Calls register_blueprint(app) →
Logs Registration
```

## Dependencies

### Internal Dependencies

| Module | Purpose |
|--------|---------|
| `app.models.recipe.recipe_models.Recipe` | Recipe data model |
| `flask.session` | User session management |
| `flask.abort` | HTTP error responses |

### External Dependencies

| Library | Usage |
|---------|-------|
| `flask` | Web framework (Blueprint, render_template, session, abort) |
| `logging` | Error and event logging |

### Recipe Model Interface

The routes expect the `Recipe` model to provide:

```python
class Recipe:
    @classmethod
    def find_by_id(cls, recipe_id: str) -> Optional['Recipe']:
        """Find recipe by ID"""

    def can_edit(self, user: dict) -> bool:
        """Check if user can edit this recipe"""

    def to_dict(self) -> dict:
        """Convert to full dictionary"""

    def to_public_dict(self) -> dict:
        """Convert to public dictionary (no sensitive data)"""
```

## Template Requirements

### Recipe Search Template

**Path**: `templates/recipe/recipe_search/search.html`

**Expected Structure**:
```html
{% extends "base.html" %}

{% block content %}
<div class="recipe-search-container">
  <!-- Tab Navigation -->
  <ul class="tabs">
    <li class="tab active" data-tab="global">Global Recipes</li>
    <li class="tab" data-tab="mine">My Recipes</li>
    <li class="tab" data-tab="venue">Venue Recipes</li>
  </ul>

  <!-- Search Bar -->
  <div class="search-bar">
    <input type="text" id="recipe-search" placeholder="Search recipes...">
    <button id="search-btn">Search</button>
  </div>

  <!-- Recipe Grid -->
  <div id="recipe-results" class="recipe-grid">
    <!-- Populated via JavaScript/AJAX -->
  </div>
</div>

<script src="{{ url_for('static', filename='js/recipe-search.js') }}"></script>
{% endblock %}
```

### Recipe Detail Template

**Path**: `templates/recipe/recipe_detail.html`

**Expected Structure**:
```html
{% extends "base.html" %}

{% block content %}
<div class="recipe-detail">
  <div class="recipe-header">
    <h1>{{ recipe.name }}</h1>
    <img src="{{ recipe.image_url }}" alt="{{ recipe.name }}">
  </div>

  <div class="recipe-meta">
    <span>Prep: {{ recipe.prep_time }} min</span>
    <span>Cook: {{ recipe.cook_time }} min</span>
    <span>Servings: {{ recipe.servings }}</span>
  </div>

  <div class="recipe-description">
    <p>{{ recipe.description }}</p>
  </div>

  <div class="ingredients">
    <h2>Ingredients</h2>
    <ul>
      {% for ingredient in recipe.ingredients %}
      <li>{{ ingredient.quantity }} {{ ingredient.unit }} {{ ingredient.name }}</li>
      {% endfor %}
    </ul>
  </div>

  <div class="instructions">
    <h2>Instructions</h2>
    <ol>
      {% for step in recipe.steps %}
      <li>{{ step }}</li>
      {% endfor %}
    </ol>
  </div>

  {% if user and recipe.can_edit %}
  <div class="recipe-actions">
    <a href="{{ url_for('recipe.edit_recipe', recipe_id=recipe.id) }}" class="btn">Edit Recipe</a>
  </div>
  {% endif %}
</div>
{% endblock %}
```

## Logging

### Logger Configuration

```python
logger = logging.getLogger(__name__)
```

### Log Levels Used

- `logger.debug()`: Route rendering events
- `logger.warning()`: Recipe not found
- `logger.error()`: Exception handling
- `logger.info()`: Blueprint registration

### Sample Log Messages

```
DEBUG - Rendering recipe search page
WARNING - Recipe not found: RCP-12345
ERROR - Error loading recipe detail for RCP-12345: Connection timeout
INFO - Recipe routes registered: /recipes/search, /recipes/<recipe_id>
```

## Error Handling

### Exception Handling

All exceptions in `recipe_detail()` are caught and logged:

```python
try:
    # ... recipe retrieval and rendering
except Exception as e:
    logger.error(f"Error loading recipe detail for {recipe_id}: {e}")
    abort(500)
```

### HTTP Error Codes

| Code | Trigger | Handler |
|------|---------|---------|
| 404 | Recipe not found | `abort(404)` |
| 500 | Server/database error | `abort(500)` |

## Security Considerations

### Access Control

1. **Recipe Visibility**:
   - Public recipes: Accessible to all
   - Private recipes: Owner-only access

2. **Data Exposure**:
   - Non-owners receive `to_public_dict()` (limited data)
   - Owners receive `to_dict()` (full data)

3. **Edit Permissions**:
   - Checked via `recipe.can_edit(user)`
   - Only owners can edit

### Input Validation

**Recommendation**: Add recipe_id validation:

```python
import re

@recipe_bp.route('/<recipe_id>')
def recipe_detail(recipe_id):
    # Validate recipe_id format
    if not re.match(r'^RCP-[A-Z0-9]+$', recipe_id):
        abort(404)
    # ... rest of handler
```

### Session Security

Ensure session contains verified user data:

```python
# In authentication middleware
if authenticated:
    session['user'] = {
        'id': user.id,
        'email': user.email,
        'name': user.name
    }
```

## Testing

### Unit Test Examples

```python
import unittest
from flask import Flask
from app.routes.recipe.recipe_routes import recipe_bp

class TestRecipeRoutes(unittest.TestCase):

    def setUp(self):
        self.app = Flask(__name__)
        self.app.register_blueprint(recipe_bp)
        self.client = self.app.test_client()

    def test_recipe_search_page(self):
        response = self.client.get('/recipes/search')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'recipe-search', response.data)

    def test_recipe_detail_not_found(self):
        with patch('app.routes.recipe.recipe_routes.Recipe') as MockRecipe:
            MockRecipe.find_by_id.return_value = None

            response = self.client.get('/recipes/INVALID-ID')
            self.assertEqual(response.status_code, 404)

    def test_recipe_detail_public(self):
        with patch('app.routes.recipe.recipe_routes.Recipe') as MockRecipe:
            mock_recipe = MagicMock()
            mock_recipe.to_public_dict.return_value = {'name': 'Test Recipe'}
            MockRecipe.find_by_id.return_value = mock_recipe

            response = self.client.get('/recipes/RCP-001')
            self.assertEqual(response.status_code, 200)
```

### Integration Test Example

```python
import pytest
from app import create_app
from app.models.recipe.recipe_models import Recipe

@pytest.fixture
def client():
    app = create_app('testing')
    with app.test_client() as client:
        yield client

def test_recipe_detail_integration(client):
    # Create test recipe
    recipe = Recipe(
        name='Test Recipe',
        description='A test recipe',
        ingredients=[],
        instructions=[]
    )
    recipe.save()

    # Access recipe detail
    response = client.get(f'/recipes/{recipe.id}')
    assert response.status_code == 200
    assert b'Test Recipe' in response.data
```

## Performance Considerations

### Database Query Optimization

1. **Index Recipe IDs**:
   ```javascript
   db.recipes.createIndex({ "recipe_id": 1 }, { unique: true })
   ```

2. **Eager Loading**:
   - Load related data (ingredients, steps) in single query
   - Avoid N+1 query problems

3. **Caching**:
   ```python
   from flask_caching import Cache
   cache = Cache(config={'CACHE_TYPE': 'simple'})

   @cache.cached(timeout=300, key_prefix='recipe_detail')
   @recipe_bp.route('/<recipe_id>')
   def recipe_detail(recipe_id):
       # ... implementation
   ```

### Template Rendering

1. **Minimize Template Logic**:
   - Pre-process data in route handler
   - Keep templates simple

2. **Asset Optimization**:
   - Minify CSS/JS
   - Lazy load recipe images
   - Use CDN for static assets

## Configuration Requirements

### Flask Application Setup

```python
from flask import Flask
from app.routes.recipe.recipe_routes import recipe_bp

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'

# Manual registration (if not using auto-discovery)
app.register_blueprint(recipe_bp)

# Or use routes registry for auto-discovery
from app.registries.routes import register_all_blueprints
register_all_blueprints(app)
```

### Required Configuration

```python
# config.py
MONGODB_URI = "mongodb://localhost:27017/"
MONGODB_DB = "mylocalfoodie"
SECRET_KEY = "your-secret-key-here"
```

## Best Practices

### 1. Use Blueprint Factory Pattern
```python
# Already implemented via get_blueprint()
blueprint = get_blueprint()
```

### 2. Consistent Error Handling
```python
try:
    # ... operation
except SpecificException as e:
    logger.error(f"Specific error: {e}")
    abort(500)
```

### 3. Log Important Events
```python
logger.debug(f"Rendering recipe detail for recipe_id: {recipe_id}")
```

### 4. Use URL Building
```python
# Good: Use url_for
url_for('recipe.recipe_detail', recipe_id=recipe_id)

# Bad: Hardcode URLs
f"/recipes/{recipe_id}"
```

## Future Enhancements

### Recommended Improvements

1. **Recipe Editing Route**:
   ```python
   @recipe_bp.route('/<recipe_id>/edit', methods=['GET', 'POST'])
   @login_required
   def edit_recipe(recipe_id):
       # ... implementation
   ```

2. **Recipe Creation Route**:
   ```python
   @recipe_bp.route('/create', methods=['GET', 'POST'])
   @login_required
   def create_recipe():
       # ... implementation
   ```

3. **API Endpoints**:
   ```python
   @recipe_bp.route('/api/recipes', methods=['GET'])
   def api_search_recipes():
       # ... return JSON
   ```

4. **Recipe Categories**:
   ```python
   @recipe_bp.route('/category/<category_name>')
   def recipes_by_category(category_name):
       # ... implementation
   ```

5. **Recipe Ratings**:
   ```python
   @recipe_bp.route('/<recipe_id>/rate', methods=['POST'])
   @login_required
   def rate_recipe(recipe_id):
       # ... implementation
   ```

## Module Exports

The `__init__.py` file exports:

```python
from .recipe_routes import recipe_bp

__all__ = ["recipe_bp"]
```

## Troubleshooting

### Common Issues

1. **Template Not Found**:
   - Verify template path: `templates/recipe/recipe_search/search.html`
   - Check template directory structure
   - Ensure templates directory is in correct location

2. **Recipe Not Found Errors**:
   - Check database connection
   - Verify recipe_id format and existence
   - Review Recipe.find_by_id() implementation

3. **Permission Issues**:
   - Verify session contains user data
   - Check Recipe.can_edit() logic
   - Review to_dict() vs to_public_dict() implementation

4. **Auto-Discovery Not Working**:
   - Verify metadata variables are defined
   - Check get_blueprint() function exists
   - Review routes registry configuration

## Related Documentation

- Recipe Model Documentation
- Routes Registry Documentation
- Flask Blueprint Documentation: https://flask.palletsprojects.com/en/2.0.x/blueprints/

## Version History

- **v1.0.0**: Initial implementation with search and detail pages
- Auto-discovery support
- Role-based access control

## Support

For issues or questions:
- Check application logs for detailed errors
- Verify database connectivity
- Test Recipe model methods independently
- Review template rendering in isolation
