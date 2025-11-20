# Staff Directory Feature

## Overview

The Staff Directory feature provides comprehensive employee directory and profile management functionality with role-based access control (RBAC). This feature enables organizations to manage and view employee information securely based on user roles and permissions.

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Installation](#installation)
- [Configuration](#configuration)
- [API Endpoints](#api-endpoints)
- [Role-Based Access Control](#role-based-access-control)
- [File Structure](#file-structure)
- [Usage Examples](#usage-examples)
- [Development](#development)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)

---

## Features

### Core Functionality

- **Employee Directory**: View all employees with customizable column visibility
- **Employee Profiles**: Detailed employee information pages
- **Role-Based Access**: Different data visibility based on user roles
- **Search Functionality**: Search employees by name, email, or position
- **Column Toggle**: Dynamic column visibility based on permissions
- **Health Monitoring**: Built-in health check endpoint

### Security Features

- Role-based data filtering
- Sensitive data protection
- Session-based authentication
- Permission validation for all operations
- Audit logging for data access

---

## Architecture

### Blueprint Registry Integration

This feature is designed to work seamlessly with the MyLocalFoodie blueprint registry system. The blueprint auto-discovery mechanism locates and registers the staff directory blueprint automatically.

**Registry Pattern:**
```python
# The registry looks for these patterns (in order):
1. get_blueprint() function in __init__.py
2. {module_name}_bp in bp.py
3. blueprint in bp.py
4. bp in bp.py
```

**Metadata:**
- `__bpname__`: "staff_directory"
- `__bpprefix__`: "/api/v1/staff-directory"
- `__bptag__`: "Staff Directory"
- `__bpdescription__`: "Employee directory and profile management with RBAC"

### Component Structure

```
staff_directory/
├── __init__.py          # Package initialization & blueprint exports
├── bp.py                # Blueprint definition & metadata
├── README.md            # This file
├── routes/              # Route handlers directory
│   ├── __init__.py      # Routes package initialization
│   └── directory_routes.py  # Route handlers & endpoints
├── services/            # Business logic directory
│   ├── __init__.py      # Services package initialization
│   └── directory_service.py # DirectoryService class
└── directory_routes.py  # Legacy file (deprecated - remove after migration)
```

---

## Installation

### Prerequisites

- Flask application with MongoDB backend
- Session management configured
- User authentication system in place

### Setup

1. **Automatic Registration** (Recommended):
   The blueprint registry will automatically discover and register this feature:
   ```python
   # In your Flask app initialization
   from app.registries.blueprint import BlueprintRegistry

   registry = BlueprintRegistry(app)
   registry.register_api_v1()  # Auto-discovers staff_directory
   ```

2. **Manual Registration** (If needed):
   ```python
   from app.api.v1.features.staff_directory import get_blueprint

   app.register_blueprint(get_blueprint(), url_prefix='/api/v1/staff-directory')
   ```

3. **Verify Installation**:
   ```bash
   curl http://localhost:5000/api/v1/staff-directory/health
   ```
   Expected response:
   ```json
   {
     "service": "staff_directory",
     "status": "healthy",
     "version": "1.0.0"
   }
   ```

---

## Configuration

### Environment Variables

No specific environment variables required. Uses the application's MongoDB connection via `models.get_db()`.

### Session Requirements

The following session keys must be set by the authentication system:

```python
session['user_role']      # User's role (e.g., 'Executive Management')
session['user_id']        # Unique user identifier
session['business_id']    # Business/organization identifier
session['work_area_id']   # Work area/department identifier
```

### MongoDB Collections

**Required Collection:**
- `users`: Employee data collection

**Expected Schema:**
```javascript
{
  user_id: String,          // Unique identifier
  first_name: String,       // Employee first name
  last_name: String,        // Employee last name
  email: String,            // Email address
  position: String,         // Job title/position
  work_area_id: String,     // Department/work area
  business_id: String,      // Organization identifier
  status: String,           // Employment status
  // ... additional fields based on role access
}
```

---

## API Endpoints

### Web Routes

#### 1. People Directory
```
GET /api/v1/staff-directory/people
GET /api/v1/staff-directory/directory/people
```

**Description:** Main employee directory view

**Access:** All authenticated users

**Query Parameters:** None

**Response:** HTML page with employee directory

**Role-Based Visibility:**
- **Executive Management**: Full directory with all columns
- **Senior Management**: Business-wide directory, limited columns
- **Other Roles**: Work area directory only

---

#### 2. Employee Profile
```
GET /api/v1/staff-directory/employee/<employee_id>
GET /api/v1/staff-directory/directory/employee/<employee_id>
```

**Description:** Individual employee profile page

**Access:** Senior Management and above

**Parameters:**
- `employee_id` (path): Unique employee identifier

**Response:** HTML page with employee details

**Permissions:**
- View: Senior Management and above
- Edit: Executive Management only

---

### API Routes

#### 3. Toggle Columns API
```
POST /api/v1/staff-directory/api/toggle-columns
```

**Description:** Validate column visibility permissions

**Access:** All authenticated users

**Request Body:**
```json
{
  "columns": ["access", "position", "venue", "payrates"]
}
```

**Response:**
```json
{
  "permitted_columns": ["position", "venue"]
}
```

**Note:** Returns only columns permitted for the user's role

---

#### 4. Health Check
```
GET /api/v1/staff-directory/health
```

**Description:** Service health status

**Access:** Public

**Response:**
```json
{
  "service": "staff_directory",
  "status": "healthy",
  "version": "1.0.0"
}
```

---

## Role-Based Access Control

### Access Levels

#### Executive Management
- **Directory Access**: Full business directory
- **Visible Columns**: All columns including sensitive data
- **Employee Profiles**: Full access to all sections
- **Edit Permissions**: Can edit all employee profiles (except own)
- **Available Columns**:
  - Access level
  - Position
  - Venue
  - Work area
  - Status
  - Email
  - Contact information
  - Pay rates

#### Senior Management
- **Directory Access**: Full business directory
- **Visible Columns**: Most columns, excluding sensitive financial data
- **Employee Profiles**: Limited sections
- **Edit Permissions**: View only
- **Available Columns**:
  - Position
  - Venue
  - Work area
  - Status
  - Email
  - Contact information

#### Management
- **Directory Access**: Work area directory only
- **Visible Columns**: Basic information
- **Employee Profiles**: Limited access
- **Edit Permissions**: None
- **Available Columns**:
  - Position
  - Work area
  - Status
  - Email
  - Contact information

#### Default (Other Roles)
- **Directory Access**: Work area directory only
- **Visible Columns**: Minimal information
- **Employee Profiles**: No access
- **Edit Permissions**: None
- **Available Columns**:
  - Position
  - Work area
  - Email
  - Contact information

### Data Protection

**Sensitive Fields** (automatically filtered based on role):
- Password/authentication data (all roles except Executive)
- Pay rates/salary information (all roles except Executive)
- Emergency contact details (Management and below)
- Bank account information (Management and below)
- Tax file numbers (Management and below)

---

## File Structure

### `__init__.py`
Package initialization file that exports the blueprint and metadata for the registry system.

**Exports:**
- `get_blueprint()`: Returns the configured blueprint
- `staff_directory_bp`: Direct blueprint reference
- `blueprint`: Alias for blueprint
- Metadata variables for registry

### `bp.py`
Blueprint definition and configuration.

**Contents:**
- Blueprint instance creation
- Metadata definitions
- `get_blueprint()` function for registry
- Route registration coordination

### `routes/directory_routes.py`
HTTP route handlers and endpoint logic.

**Routes:**
- `/people` - People directory view
- `/employee/<id>` - Employee profile view
- `/api/toggle-columns` - Column permission API
- `/health` - Health check endpoint

**Import Path:**
```python
from app.api.v1.features.staff_directory.routes.directory_routes import *
```

### `services/directory_service.py`
Business logic and data access layer.

**DirectoryService Class Methods:**
- `get_business_directory()` - Fetch business-wide employee list
- `get_work_area_directory()` - Fetch work area employee list
- `get_employee_by_id()` - Fetch single employee
- `can_edit_employee()` - Check edit permissions
- `search_employees()` - Search employee records
- `update_employee()` - Update employee data
- `get_directory_stats()` - Get directory statistics

**Import Path:**
```python
from app.api.v1.features.staff_directory.services import DirectoryService
```

---

## Usage Examples

### Basic Directory Access

```python
from flask import session

# Set up user session (typically done by auth system)
session['user_role'] = 'Senior Management'
session['user_id'] = 'user123'
session['business_id'] = 'biz456'

# Navigate to directory
# GET /api/v1/staff-directory/people
# Returns directory with role-appropriate data
```

### Using DirectoryService in Code

```python
from app.api.v1.features.staff_directory.services.directory_service import DirectoryService

# Initialize service
service = DirectoryService()

# Get business directory
employees, error = service.get_business_directory(
    user_role='Executive Management',
    business_id='biz123'
)

if error:
    print(f"Error: {error}")
else:
    print(f"Found {len(employees)} employees")

# Search employees
results, error = service.search_employees(
    query='John',
    user_role='Senior Management',
    business_id='biz123'
)

# Get directory statistics
stats = service.get_directory_stats(business_id='biz123')
print(f"Total employees: {stats['total_employees']}")
```

### Permission Checking

```python
from app.api.v1.features.staff_directory.services import DirectoryService

service = DirectoryService()

# Check if user can edit employee
can_edit = service.can_edit_employee(
    user_role='Executive Management',
    user_id='admin123',
    employee_id='emp456'
)

if can_edit:
    # Proceed with edit operation
    success, error = service.update_employee(
        employee_id='emp456',
        update_data={'position': 'Senior Chef'},
        user_role='Executive Management'
    )
```

---

## Development

### Adding New Routes

1. Add route handler to `routes/directory_routes.py`:
   ```python
   @staff_directory_bp.route('/new-endpoint')
   def new_endpoint():
       # Your logic here
       return jsonify({'status': 'success'})
   ```

2. Add business logic to `services/directory_service.py`:
   ```python
   def new_service_method(self, param):
       """New service method documentation."""
       try:
           # Implementation
           return result, None
       except Exception as e:
           logger.error(f"Error: {e}")
           return None, str(e)
   ```

3. Update tests to cover new functionality

### Extending Permissions

To add new role-based permissions:

1. Update `visible_columns` dict in `routes/directory_routes.py`
2. Update `allowed_columns` dict in API endpoints
3. Update `sensitive_fields` dict in `services/directory_service.py`
4. Update this README's RBAC section

### Code Style

- Follow PEP 8 guidelines
- Use type hints for function signatures
- Document all public methods with docstrings
- Log errors appropriately with context
- Return tuple of (result, error) from service methods

---

## Testing

### Unit Tests

```python
import unittest
from app.api.v1.features.staff_directory.services.directory_service import DirectoryService

class TestDirectoryService(unittest.TestCase):
    def setUp(self):
        self.service = DirectoryService()

    def test_get_business_directory(self):
        employees, error = self.service.get_business_directory(
            user_role='Executive Management',
            business_id='test123'
        )
        self.assertIsNone(error)
        self.assertIsInstance(employees, list)

    def test_permission_check(self):
        can_edit = self.service.can_edit_employee(
            user_role='Executive Management',
            user_id='admin',
            employee_id='emp123'
        )
        self.assertTrue(can_edit)
```

### Integration Tests

```python
def test_directory_endpoint(client):
    """Test people directory endpoint."""
    with client.session_transaction() as sess:
        sess['user_role'] = 'Executive Management'
        sess['business_id'] = 'test123'

    response = client.get('/api/v1/staff-directory/people')
    assert response.status_code == 200
```

### Manual Testing

```bash
# Health check
curl http://localhost:5000/api/v1/staff-directory/health

# Test column toggle API (requires session)
curl -X POST http://localhost:5000/api/v1/staff-directory/api/toggle-columns \
  -H "Content-Type: application/json" \
  -d '{"columns": ["position", "payrates"]}'
```

---

## Troubleshooting

### Blueprint Not Registered

**Symptom:** 404 errors on staff directory routes

**Solutions:**
1. Check blueprint registry logs for discovery errors
2. Verify `__init__.py` exports `get_blueprint()`
3. Ensure `bp.py` returns proper Blueprint instance
4. Check Flask app configuration for base packages

**Debug:**
```python
# Check registered blueprints
from flask import current_app
print(current_app.blueprints.keys())
# Should include 'staff_directory'
```

### Permission Denied Errors

**Symptom:** 403 Forbidden on employee profiles

**Solutions:**
1. Verify session contains `user_role`
2. Check role matches expected values exactly
3. Ensure user has required role level (Senior Management+)

**Debug:**
```python
from flask import session
print(f"User Role: {session.get('user_role')}")
print(f"Required: Senior Management or Executive Management")
```

### No Employees Displayed

**Symptom:** Empty directory page

**Solutions:**
1. Check MongoDB users collection has data
2. Verify session contains correct `business_id` or `work_area_id`
3. Check database query filters in DirectoryService
4. Review logs for database connection errors

**Debug:**
```python
from models import get_db
db = get_db()
count = db.users.count_documents({})
print(f"Total users in database: {count}")
```

### Import Errors

**Symptom:** `ModuleNotFoundError` or `ImportError`

**Solutions:**
1. Ensure `models` module is in PYTHONPATH
2. Verify MongoDB connection is configured
3. Check all dependencies are installed

**Debug:**
```python
import sys
print(sys.path)  # Verify app path is included
```

---

## Blueprint Registry Compatibility

### Discovery Process

The blueprint registry discovers this feature through these steps:

1. **Package Scan**: Registry scans `app.api.v1.features`
2. **Module Detection**: Finds `staff_directory` package
3. **Blueprint Load**: Calls `get_blueprint()` from `__init__.py`
4. **Route Import**: `bp.py` imports `routes.py` to register handlers
5. **Registration**: Registers blueprint with URL prefix `/api/v1/staff-directory`

### Registry Configuration

**In app configuration:**
```python
app.config['BLUEPRINT_BASE_PACKAGES'] = [
    'app.api.v1.features'
]

app.config['BLUEPRINT_URL_PREFIXES'] = {
    'staff_directory': '/api/v1/staff-directory'
}
```

### Validation

The registry validates:
- Blueprint has a name attribute
- URL prefix starts with '/'
- No duplicate blueprint names
- No conflicting URL prefixes

---

## Contributing

### Development Workflow

1. Create feature branch from `main`
2. Implement changes in appropriate files
3. Add/update tests
4. Update this README if needed
5. Submit pull request

### Pull Request Checklist

- [ ] Code follows PEP 8 style guidelines
- [ ] All tests pass
- [ ] New code has test coverage
- [ ] Documentation updated
- [ ] RBAC considerations addressed
- [ ] Logging added for errors
- [ ] No breaking changes to public API

### Reporting Issues

Include in bug reports:
- Flask version
- MongoDB version
- User role attempting access
- Full error message and traceback
- Steps to reproduce

---

## Changelog

### Version 1.0.0 (Current)

**Initial Release:**
- Employee directory with RBAC
- Employee profile pages
- Column toggle API
- Search functionality
- Blueprint registry integration
- Comprehensive documentation

**Breaking Changes from Legacy:**
- Blueprint renamed: `directory` → `staff_directory_bp`
- Module structure reorganized
- Import paths updated

**Migration from directory_routes.py:**
- Routes moved to `routes.py`
- Service logic extracted to `services.py`
- Blueprint configuration in `bp.py`
- Legacy file kept for compatibility

---

## License

Internal use only - MyLocalFoodie platform

---

## Support

For questions or issues:
1. Check this README and troubleshooting section
2. Review application logs for errors
3. Contact platform development team
4. Submit issue with full context and logs

---

## API Reference Quick Guide

| Endpoint | Method | Auth Required | Min Role | Description |
|----------|--------|---------------|----------|-------------|
| `/people` | GET | Yes | Any | Employee directory |
| `/employee/<id>` | GET | Yes | Senior Mgmt | Employee profile |
| `/api/toggle-columns` | POST | Yes | Any | Validate columns |
| `/health` | GET | No | None | Health check |

---

**Last Updated:** 2025-11-20
**Maintainer:** MyLocalFoodie Development Team
**Status:** Production Ready
