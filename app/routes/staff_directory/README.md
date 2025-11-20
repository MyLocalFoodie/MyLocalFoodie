# Staff Directory Routes

## Overview

The Staff Directory Routes module provides web routes and API endpoints for the employee directory feature in MyLocalFoodie. This module handles HTTP requests, renders templates, and implements role-based access control for viewing and managing employee information.

## Purpose

This routing module handles:
- People directory view with role-based data filtering
- Individual employee profile pages
- Column visibility toggle API for directory customization
- Health check endpoint for monitoring
- Integration with DirectoryService for business logic

## Directory Structure

```
app/routes/staff_directory/
├── __init__.py              # Package initialization
├── directory_routes.py      # Main route handlers
└── README.md               # This file
```

## Blueprint Configuration

**Blueprint Name**: `staff_directory_bp`

**Import Location**: `from ..bp import staff_directory_bp`

**URL Prefixes**: Routes support multiple URL patterns for flexibility

## Route Endpoints

### 1. People Directory View

**Routes**:
- `GET /people`
- `GET /directory/people`

**Handler**: `people_directory()`

**Authentication**: Required (via session)

**Authorization**: All authenticated users

**Purpose**: Displays the main employee directory with role-based filtering

#### Functionality

1. **Role-Based Data Retrieval**:
   - Executive/Senior Management: Business-wide directory
   - Other roles: Work area-specific directory

2. **Visible Columns by Role**:
   - **Executive Management**: access, position, venue, work-area, status, email, contact, payrates
   - **Senior Management**: position, venue, work-area, status, email, contact
   - **Management**: position, work-area, status, email, contact
   - **Default**: position, work-area, email, contact

3. **Template Rendering**:
   - Template: `staff_directory/directory_base.html`
   - Passes employees data, user role, visible columns, and edit permissions

#### Request Flow

```
Request → Extract session data → Determine role →
Call DirectoryService → Render template with filtered data
```

#### Code Example

```python
@staff_directory_bp.route('/people')
@staff_directory_bp.route('/directory/people')
def people_directory():
    user_role = session.get('user_role')
    user_id = session.get('user_id')

    directory_service = DirectoryService()

    # Role-based data retrieval
    if user_role in ['Executive Management', 'Senior Management']:
        employees, error = directory_service.get_business_directory(
            user_role=user_role,
            business_id=session.get('business_id')
        )
    else:
        employees, error = directory_service.get_work_area_directory(
            session.get('work_area_id')
        )

    if error:
        return render_template('errors/500.html', error=error), 500

    return render_template(
        'staff_directory/directory_base.html',
        employees=employees,
        user_role=user_role,
        user_id=user_id,
        visible_columns=visible_columns.get(user_role, visible_columns['default']),
        can_edit=user_role == 'Executive Management'
    )
```

#### Template Context Variables

| Variable | Type | Description |
|----------|------|-------------|
| `employees` | List[Dict] | List of employee objects |
| `user_role` | str | Current user's role |
| `user_id` | str | Current user's ID |
| `visible_columns` | List[str] | Columns visible to this role |
| `can_edit` | bool | Whether user can edit employees |

#### Error Handling

- **500 Internal Server Error**: If directory service returns an error
- Renders `errors/500.html` with error details

### 2. Employee Profile View

**Routes**:
- `GET /employee/<employee_id>`
- `GET /directory/employee/<employee_id>`

**Handler**: `employee_profile(employee_id)`

**Authentication**: Required

**Authorization**: Senior Management or higher

**Purpose**: Displays detailed employee profile with edit capabilities

#### URL Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `employee_id` | string | Yes | Unique employee identifier |

#### Access Control

1. **Minimum Role**: Senior Management
2. **View Access**: Senior Management and Executive Management
3. **Edit Access**: Executive Management only (cannot edit own profile)

#### Visible Sections by Role

| Role | Visible Sections |
|------|------------------|
| Executive Management | all |
| Senior Management | personal, contact, work_details, leave_entitlements |
| Management | personal, contact, work_details |
| Default | personal, contact |

#### Request Flow

```
Request → Check role authorization → Verify edit permissions →
Fetch employee data → Render profile template
```

#### Code Example

```python
@staff_directory_bp.route('/employee/<employee_id>')
@staff_directory_bp.route('/directory/employee/<employee_id>')
def employee_profile(employee_id):
    user_role = session.get('user_role')
    user_id = session.get('user_id')

    # Authorization check
    if user_role not in ['Executive Management', 'Senior Management']:
        return render_template('errors/403.html'), 403

    directory_service = DirectoryService()

    # Check edit permission
    can_edit = False
    if user_role == 'Executive Management':
        can_edit = directory_service.can_edit_employee(user_role, user_id, employee_id)

    # Get employee data
    db = get_db()
    employee = db.users.find_one({'user_id': employee_id})

    if not employee:
        return render_template('errors/404.html'), 404

    return render_template(
        'staff_directory/employee_profile.html',
        employee=employee,
        user_role=user_role,
        can_edit=can_edit,
        visible_sections=visible_sections.get(user_role, visible_sections['default'])
    )
```

#### Template Context Variables

| Variable | Type | Description |
|----------|------|-------------|
| `employee` | Dict | Employee data object |
| `user_role` | str | Current user's role |
| `can_edit` | bool | Whether user can edit this profile |
| `visible_sections` | List[str] | Profile sections visible to role |

#### Error Responses

- **403 Forbidden**: User lacks sufficient role
- **404 Not Found**: Employee ID doesn't exist
- **500 Internal Server Error**: Database or service errors

### 3. Column Toggle API

**Route**: `POST /api/toggle-columns`

**Handler**: `toggle_columns()`

**Authentication**: Required

**Content-Type**: `application/json`

**Purpose**: Validates column visibility permissions for role-based UI customization

#### Request Schema

```json
{
  "columns": ["column1", "column2", "column3"]
}
```

#### Response Schema

```json
{
  "permitted_columns": ["column1", "column2"]
}
```

#### Allowed Columns by Role

| Role | Allowed Columns |
|------|----------------|
| Executive Management | access, position, venue, work-area, status, email, contact, payrates |
| Senior Management | position, venue, work-area, status, email, contact |
| Management | position, work-area, status, email, contact |
| Default | position, work-area, email, contact |

#### Code Example

```python
@staff_directory_bp.route('/api/toggle-columns', methods=['POST'])
def toggle_columns():
    user_role = session.get('user_role')
    requested_columns = request.json.get('columns', [])

    allowed_columns = {
        'Executive Management': [
            'access', 'position', 'venue', 'work-area',
            'status', 'email', 'contact', 'payrates'
        ],
        # ... other roles
    }

    # Filter requested columns based on permissions
    permitted_columns = [
        col for col in requested_columns
        if col in allowed_columns.get(user_role, allowed_columns['default'])
    ]

    return jsonify({
        'permitted_columns': permitted_columns
    })
```

#### Usage Example (JavaScript)

```javascript
// Request column visibility validation
async function toggleColumns(requestedColumns) {
  const response = await fetch('/api/toggle-columns', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      columns: requestedColumns
    })
  });

  const data = await response.json();
  return data.permitted_columns;
}

// Example usage
const wantedColumns = ['position', 'payrates', 'email'];
const allowedColumns = await toggleColumns(wantedColumns);
console.log('Allowed columns:', allowedColumns);
```

### 4. Health Check Endpoint

**Route**: `GET /health`

**Handler**: `health_check()`

**Authentication**: None (Public)

**Purpose**: Service health monitoring

#### Response Schema

```json
{
  "service": "staff_directory",
  "status": "healthy",
  "version": "1.0.0"
}
```

#### Code Example

```python
@staff_directory_bp.route('/health')
def health_check():
    return jsonify({
        'service': 'staff_directory',
        'status': 'healthy',
        'version': '1.0.0'
    })
```

#### Usage

```bash
# Check service health
curl http://localhost:5000/health

# Expected response
{"service":"staff_directory","status":"healthy","version":"1.0.0"}
```

## Dependencies

### Internal Dependencies

| Module | Purpose |
|--------|---------|
| `models.get_db` | MongoDB database connection |
| `..services.DirectoryService` | Business logic layer |
| `..bp.staff_directory_bp` | Blueprint instance |

### External Dependencies

| Library | Usage |
|---------|-------|
| `flask` | Web framework (render_template, request, jsonify, session) |
| `logging` | Error and event logging |

## Session Requirements

Routes expect these session variables:

| Key | Type | Description |
|-----|------|-------------|
| `user_role` | str | User's role for authorization |
| `user_id` | str | Current user's unique ID |
| `business_id` | str | Business affiliation |
| `work_area_id` | str | Work area assignment |

**Session Setup Example**:
```python
from flask import session

@app.before_request
def load_user_session():
    # After authentication
    session['user_role'] = 'Executive Management'
    session['user_id'] = 'EMP-001'
    session['business_id'] = 'BUS-001'
    session['work_area_id'] = 'WA-001'
```

## Template Requirements

### Required Templates

1. **Directory Base Template**:
   - Path: `templates/staff_directory/directory_base.html`
   - Purpose: Main directory listing
   - Variables: employees, user_role, user_id, visible_columns, can_edit

2. **Employee Profile Template**:
   - Path: `templates/staff_directory/employee_profile.html`
   - Purpose: Individual employee details
   - Variables: employee, user_role, can_edit, visible_sections

3. **Error Templates**:
   - `templates/errors/403.html`: Forbidden access
   - `templates/errors/404.html`: Not found
   - `templates/errors/500.html`: Server error

### Template Example (directory_base.html)

```html
{% extends "base.html" %}

{% block content %}
<div class="directory-container">
  <h1>Staff Directory</h1>

  <table class="employee-table">
    <thead>
      <tr>
        <th>Name</th>
        {% if 'position' in visible_columns %}
        <th>Position</th>
        {% endif %}
        {% if 'email' in visible_columns %}
        <th>Email</th>
        {% endif %}
        <!-- More columns based on visible_columns -->
      </tr>
    </thead>
    <tbody>
      {% for employee in employees %}
      <tr>
        <td>
          <a href="{{ url_for('staff_directory.employee_profile', employee_id=employee.user_id) }}">
            {{ employee.first_name }} {{ employee.last_name }}
          </a>
        </td>
        {% if 'position' in visible_columns %}
        <td>{{ employee.position }}</td>
        {% endif %}
        <!-- More cells based on visible_columns -->
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% endblock %}
```

## Role-Based Access Control

### Access Matrix

| Route | Public | Default | Management | Senior Mgmt | Executive Mgmt |
|-------|--------|---------|------------|-------------|----------------|
| `/people` | ❌ | ✅ (Work Area) | ✅ (Work Area) | ✅ (Business) | ✅ (Business) |
| `/employee/<id>` | ❌ | ❌ | ❌ | ✅ (View) | ✅ (Edit) |
| `/api/toggle-columns` | ❌ | ✅ | ✅ | ✅ | ✅ |
| `/health` | ✅ | ✅ | ✅ | ✅ | ✅ |

### Authorization Flow

```
Request → Check session → Verify role →
Determine data scope → Apply filters → Render response
```

## Logging

The module uses Python's logging framework:

```python
logger = logging.getLogger(__name__)
```

### Log Levels Used

- `logger.error()`: Service errors, data retrieval failures
- `logger.debug()`: Route execution debugging

### Sample Log Messages

```
ERROR - Error fetching directory data: Connection timeout
DEBUG - Rendering recipe search page
```

## Error Handling

### HTTP Error Codes

| Code | Scenario | Response |
|------|----------|----------|
| 200 | Success | Rendered template or JSON |
| 403 | Forbidden | Insufficient role |
| 404 | Not Found | Employee doesn't exist |
| 500 | Server Error | Service or database error |

### Error Response Examples

#### 403 Forbidden
```html
<!-- Rendered from errors/403.html -->
<h1>Access Denied</h1>
<p>You don't have permission to access this resource.</p>
```

#### 404 Not Found
```html
<!-- Rendered from errors/404.html -->
<h1>Employee Not Found</h1>
<p>The requested employee profile does not exist.</p>
```

#### 500 Server Error
```html
<!-- Rendered from errors/500.html -->
<h1>Server Error</h1>
<p>{{ error }}</p>
```

## Testing

### Unit Test Examples

```python
import unittest
from flask import Flask, session
from unittest.mock import patch, MagicMock
from app.routes.staff_directory.directory_routes import staff_directory_bp

class TestStaffDirectoryRoutes(unittest.TestCase):

    def setUp(self):
        self.app = Flask(__name__)
        self.app.secret_key = 'test_secret'
        self.app.register_blueprint(staff_directory_bp)
        self.client = self.app.test_client()

    def test_people_directory_executive(self):
        with self.client.session_transaction() as sess:
            sess['user_role'] = 'Executive Management'
            sess['user_id'] = 'EMP-001'
            sess['business_id'] = 'BUS-001'

        with patch('app.routes.staff_directory.directory_routes.DirectoryService') as MockService:
            mock_service = MockService.return_value
            mock_service.get_business_directory.return_value = ([], None)

            response = self.client.get('/people')
            self.assertEqual(response.status_code, 200)

    def test_employee_profile_forbidden(self):
        with self.client.session_transaction() as sess:
            sess['user_role'] = 'Default'

        response = self.client.get('/employee/EMP-001')
        self.assertEqual(response.status_code, 403)

    def test_employee_profile_not_found(self):
        with self.client.session_transaction() as sess:
            sess['user_role'] = 'Senior Management'

        with patch('app.routes.staff_directory.directory_routes.get_db') as mock_db:
            mock_db.return_value.users.find_one.return_value = None

            response = self.client.get('/employee/INVALID')
            self.assertEqual(response.status_code, 404)

    def test_toggle_columns_api(self):
        with self.client.session_transaction() as sess:
            sess['user_role'] = 'Management'

        response = self.client.post('/api/toggle-columns',
                                   json={'columns': ['position', 'payrates']})

        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn('position', data['permitted_columns'])
        self.assertNotIn('payrates', data['permitted_columns'])
```

### Integration Test Example

```python
import pytest
from app import create_app

@pytest.fixture
def client():
    app = create_app('testing')
    with app.test_client() as client:
        yield client

def test_directory_integration(client):
    # Login as executive
    with client.session_transaction() as sess:
        sess['user_role'] = 'Executive Management'
        sess['user_id'] = 'EMP-001'
        sess['business_id'] = 'BUS-001'

    # Access directory
    response = client.get('/people')
    assert response.status_code == 200
    assert b'Staff Directory' in response.data
```

## Performance Considerations

### Database Query Optimization

1. **Index Session Variables**: Ensure fast lookups
   ```javascript
   db.users.createIndex({ "business_id": 1 })
   db.users.createIndex({ "work_area_id": 1 })
   db.users.createIndex({ "user_id": 1 })
   ```

2. **Limit Data Transfer**: Only fetch necessary fields
   ```python
   # Instead of fetching all fields
   employees = db.users.find(query)

   # Fetch only needed fields (future improvement)
   employees = db.users.find(query, {
       'first_name': 1, 'last_name': 1, 'position': 1, 'email': 1
   })
   ```

3. **Cache Directory Lists**: For frequently accessed data
   ```python
   from flask_caching import Cache
   cache = Cache(config={'CACHE_TYPE': 'simple'})

   @cache.memoize(timeout=300)  # 5 minutes
   def get_cached_directory(user_role, business_id):
       # ... fetch directory
   ```

## Security Best Practices

### 1. Session Security

```python
# In app configuration
app.config['SESSION_COOKIE_SECURE'] = True  # HTTPS only
app.config['SESSION_COOKIE_HTTPONLY'] = True  # No JavaScript access
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'  # CSRF protection
```

### 2. Input Validation

```python
# Validate employee_id format
import re

@staff_directory_bp.route('/employee/<employee_id>')
def employee_profile(employee_id):
    # Validate ID format
    if not re.match(r'^EMP-\d{3}$', employee_id):
        return render_template('errors/404.html'), 404
    # ... rest of handler
```

### 3. CSRF Protection

```python
from flask_wtf.csrf import CSRFProtect

csrf = CSRFProtect(app)

# For AJAX requests
@staff_directory_bp.route('/api/toggle-columns', methods=['POST'])
@csrf.exempt  # If using token-based auth
def toggle_columns():
    # ... handler
```

### 4. Rate Limiting

```python
from flask_limiter import Limiter

limiter = Limiter(app, key_func=lambda: session.get('user_id'))

@staff_directory_bp.route('/api/toggle-columns', methods=['POST'])
@limiter.limit("30 per minute")
def toggle_columns():
    # ... handler
```

## Configuration Requirements

### Flask Application Setup

```python
from flask import Flask
from app.routes.staff_directory.directory_routes import staff_directory_bp

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'

# Register blueprint
app.register_blueprint(staff_directory_bp)
```

### Required Environment Variables

```bash
# .env file
SECRET_KEY=your-secret-key-here
MONGODB_URI=mongodb://localhost:27017/
MONGODB_DB=mylocalfoodie
```

## Best Practices

### 1. Always Check Session
```python
user_role = session.get('user_role')
if not user_role:
    return redirect(url_for('auth.login'))
```

### 2. Use Service Layer
```python
# Good: Use service for business logic
directory_service = DirectoryService()
employees, error = directory_service.get_business_directory(user_role)

# Bad: Direct database access in routes
employees = db.users.find({'business_id': business_id})
```

### 3. Consistent Error Handling
```python
if error:
    logger.error(f"Error in people_directory: {error}")
    return render_template('errors/500.html', error=error), 500
```

### 4. Template Variable Validation
```python
return render_template(
    'staff_directory/directory_base.html',
    employees=employees or [],  # Ensure list, not None
    user_role=user_role or 'Default',
    can_edit=can_edit if can_edit else False
)
```

## Future Enhancements

### Recommended Improvements

1. **Pagination**:
   ```python
   @staff_directory_bp.route('/people')
   def people_directory():
       page = request.args.get('page', 1, type=int)
       per_page = 50
       # ... implement pagination
   ```

2. **Search Endpoint**:
   ```python
   @staff_directory_bp.route('/api/search-employees', methods=['POST'])
   def search_employees_api():
       query = request.json.get('query')
       # ... return JSON results
   ```

3. **Export Functionality**:
   ```python
   @staff_directory_bp.route('/export/csv')
   def export_directory_csv():
       # ... generate CSV download
   ```

4. **Real-time Updates**:
   - WebSocket support for live directory updates
   - Server-Sent Events for notifications

5. **Advanced Filtering**:
   - Filter by department, status, position
   - Multi-select filters
   - Saved filter preferences

## Troubleshooting

### Common Issues

1. **Template Not Found**:
   - Verify template path matches exactly
   - Check template directory structure

2. **403 Forbidden on Valid Routes**:
   - Check session contains required role
   - Verify role name matches exactly

3. **Empty Employee List**:
   - Check database connection
   - Verify business_id/work_area_id in session
   - Review DirectoryService error logs

4. **Column Toggle Not Working**:
   - Verify JSON content-type header
   - Check column names match exactly
   - Review browser console for errors

## Related Documentation

- `app/services/staff_directory/README.md`: Service layer documentation
- Flask Session Documentation: https://flask.palletsprojects.com/en/2.0.x/api/#sessions
- Flask Blueprint Documentation: https://flask.palletsprojects.com/en/2.0.x/blueprints/

## Version History

- **v1.0.0**: Initial implementation with role-based access control

## Support

For issues or questions:
- Check session variables are properly set
- Review application logs for errors
- Verify database connectivity
- Test DirectoryService independently
