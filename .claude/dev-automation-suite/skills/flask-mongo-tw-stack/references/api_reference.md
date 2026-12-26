# API Endpoint Best Practices

## Table of Contents

1. [RESTful Design Principles](#restful-design-principles)
2. [Request Handling](#request-handling)
3. [Response Patterns](#response-patterns)
4. [Error Handling](#error-handling)
5. [Validation](#validation)
6. [Authentication & Authorization](#authentication--authorization)
7. [Performance Optimization](#performance-optimization)

## RESTful Design Principles

### URL Structure

Follow consistent URL patterns:

```
/api/v1/{resource}              # Collection
/api/v1/{resource}/{id}         # Single item
/api/v1/{resource}/{id}/{sub}   # Sub-resource
```

**Examples**:
```
GET    /api/v1/employees              # List employees
POST   /api/v1/employees              # Create employee
GET    /api/v1/employees/EMP001       # Get specific employee
PUT    /api/v1/employees/EMP001       # Update employee
DELETE /api/v1/employees/EMP001       # Delete employee
GET    /api/v1/employees/EMP001/tasks # Get employee's tasks
```

### HTTP Methods

Use appropriate HTTP methods:

- **GET**: Retrieve resource(s) (idempotent, safe)
- **POST**: Create new resource
- **PUT**: Update entire resource (idempotent)
- **PATCH**: Partial update (idempotent)
- **DELETE**: Remove resource (idempotent)

### Status Codes

Use standard HTTP status codes:

**Success**:
- `200 OK`: Successful GET, PUT, PATCH, DELETE
- `201 Created`: Successful POST
- `204 No Content`: Successful DELETE with no response body

**Client Errors**:
- `400 Bad Request`: Invalid input
- `401 Unauthorized`: Authentication required
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource doesn't exist
- `409 Conflict`: Resource conflict (e.g., duplicate)
- `422 Unprocessable Entity`: Validation failed

**Server Errors**:
- `500 Internal Server Error`: Server-side error
- `503 Service Unavailable`: Temporary service issue

## Request Handling

### Input Validation Pattern

Always validate input before processing:

```python
from flask import Blueprint, request, jsonify
from app.utils.validation.input_validators import validate_input

resource_bp = Blueprint('resource', __name__, url_prefix='/api/v1/resource')


@resource_bp.route('/', methods=['POST'])
def create_resource():
    """Create new resource with validation"""
    
    # Get request data
    data = request.get_json()
    
    # Define validation schema
    schema = {
        'name': {
            'required': True,
            'type': str,
            'max_length': 100,
            'min_length': 3
        },
        'email': {
            'required': True,
            'type': str,
            'pattern': r'^[\w\.-]+@[\w\.-]+\.\w+$'
        },
        'age': {
            'required': False,
            'type': int,
            'min_value': 0,
            'max_value': 150
        },
        'status': {
            'required': True,
            'type': str,
            'choices': ['active', 'inactive', 'pending']
        }
    }
    
    # Validate
    validation_result = validate_input(data, schema)
    
    if not validation_result['valid']:
        return jsonify({
            'success': False,
            'errors': validation_result['errors']
        }), 400
    
    # Process valid data
    try:
        from app.models.resource_models import Resource
        
        resource = Resource(**data)
        resource.save()
        
        return jsonify({
            'success': True,
            'data': resource.to_dict(),
            'message': 'Resource created successfully'
        }), 201
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Failed to create resource'
        }), 500
```

### Query Parameters

Handle query parameters for filtering, sorting, pagination:

```python
@resource_bp.route('/', methods=['GET'])
def list_resources():
    """List resources with filtering and pagination"""
    
    # Get query parameters
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    sort_by = request.args.get('sort_by', 'created_at')
    sort_order = request.args.get('sort_order', 'desc')
    status = request.args.get('status')
    search = request.args.get('search')
    
    # Validate pagination
    if page < 1:
        page = 1
    if per_page < 1 or per_page > 100:
        per_page = 20
    
    # Build query
    from app.models.resource_models import Resource
    query_dict = {}
    
    if status:
        query_dict['status'] = status
    
    # Apply search if provided
    if search:
        from mongoengine import Q
        query = Resource.objects(**query_dict).filter(
            Q(name__icontains=search) | Q(description__icontains=search)
        )
    else:
        query = Resource.objects(**query_dict)
    
    # Get total count
    total = query.count()
    
    # Apply sorting
    order = f"{'-' if sort_order == 'desc' else ''}{sort_by}"
    query = query.order_by(order)
    
    # Apply pagination
    skip = (page - 1) * per_page
    resources = list(query.skip(skip).limit(per_page))
    
    return jsonify({
        'success': True,
        'data': [r.to_dict() for r in resources],
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': total,
            'pages': (total + per_page - 1) // per_page
        }
    }), 200
```

## Response Patterns

### Success Response

Consistent success response structure:

```python
def success_response(data=None, message=None, status_code=200):
    """
    Generate standardized success response
    
    Args:
        data: Response data
        message: Success message
        status_code: HTTP status code
        
    Returns:
        Tuple of (response, status_code)
    """
    response = {'success': True}
    
    if data is not None:
        response['data'] = data
    
    if message:
        response['message'] = message
    
    return jsonify(response), status_code
```

**Usage**:
```python
return success_response(
    data=resource.to_dict(),
    message='Resource created successfully',
    status_code=201
)
```

**Response Format**:
```json
{
  "success": true,
  "data": {
    "id": "507f1f77bcf86cd799439011",
    "name": "Sample Resource",
    "created_at": "2024-01-15T10:30:00Z"
  },
  "message": "Resource created successfully"
}
```

### Error Response

Consistent error response structure:

```python
def error_response(error, status_code=400, details=None):
    """
    Generate standardized error response
    
    Args:
        error: Error message
        status_code: HTTP status code
        details: Additional error details
        
    Returns:
        Tuple of (response, status_code)
    """
    response = {
        'success': False,
        'error': error
    }
    
    if details:
        response['details'] = details
    
    return jsonify(response), status_code
```

**Usage**:
```python
return error_response(
    error='Validation failed',
    status_code=400,
    details={'email': 'Invalid email format'}
)
```

**Response Format**:
```json
{
  "success": false,
  "error": "Validation failed",
  "details": {
    "email": "Invalid email format"
  }
}
```

### List Response with Metadata

For paginated lists, include metadata:

```json
{
  "success": true,
  "data": [
    {"id": "1", "name": "Item 1"},
    {"id": "2", "name": "Item 2"}
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 45,
    "pages": 3
  },
  "filters": {
    "status": "active",
    "search": "example"
  }
}
```

## Error Handling

### Global Error Handler

Register global error handlers in app factory:

```python
# app/__init__.py
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException


def create_app():
    app = Flask(__name__)
    
    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({
            'success': False,
            'error': 'Bad request',
            'message': str(e)
        }), 400
    
    @app.errorhandler(401)
    def unauthorized(e):
        return jsonify({
            'success': False,
            'error': 'Unauthorized',
            'message': 'Authentication required'
        }), 401
    
    @app.errorhandler(403)
    def forbidden(e):
        return jsonify({
            'success': False,
            'error': 'Forbidden',
            'message': 'Insufficient permissions'
        }), 403
    
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({
            'success': False,
            'error': 'Not found',
            'message': 'Resource not found'
        }), 404
    
    @app.errorhandler(500)
    def internal_error(e):
        app.logger.error(f'Internal error: {str(e)}')
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'message': 'An unexpected error occurred'
        }), 500
    
    @app.errorhandler(Exception)
    def handle_exception(e):
        # Handle non-HTTP exceptions
        if isinstance(e, HTTPException):
            return e
        
        app.logger.error(f'Unhandled exception: {str(e)}')
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'message': 'An unexpected error occurred'
        }), 500
    
    return app
```

### Endpoint Error Handling

Wrap endpoint logic in try-except:

```python
@resource_bp.route('/<resource_id>', methods=['GET'])
def get_resource(resource_id):
    """Get resource with comprehensive error handling"""
    try:
        from app.models.resource_models import Resource
        from app.utils.mongodb.mongodb_helpers import validate_object_id, get_or_404
        
        # Validate ID format
        if not validate_object_id(resource_id):
            return error_response('Invalid resource ID format', 400)
        
        # Get resource or 404
        resource = get_or_404(Resource, id=resource_id)
        
        return success_response(data=resource.to_dict())
        
    except NotFound:
        return error_response('Resource not found', 404)
    except Exception as e:
        current_app.logger.error(f'Error retrieving resource: {str(e)}')
        return error_response('Failed to retrieve resource', 500)
```

## Validation

### Input Validator

Comprehensive input validation utility:

```python
# app/utils/validation/input_validators.py
import re
from typing import Any, Dict, List


def validate_input(data: Dict, schema: Dict) -> Dict:
    """
    Validate input data against schema
    
    Args:
        data: Input data dictionary
        schema: Validation schema
        
    Returns:
        Dictionary with validation result
    """
    errors = {}
    
    for field, rules in schema.items():
        value = data.get(field)
        
        # Check required
        if rules.get('required') and value is None:
            errors[field] = f'{field} is required'
            continue
        
        # Skip further validation if not required and None
        if value is None:
            continue
        
        # Type validation
        if 'type' in rules:
            if not isinstance(value, rules['type']):
                errors[field] = f'{field} must be {rules["type"].__name__}'
                continue
        
        # String validations
        if isinstance(value, str):
            if 'max_length' in rules and len(value) > rules['max_length']:
                errors[field] = f'{field} must be at most {rules["max_length"]} characters'
            
            if 'min_length' in rules and len(value) < rules['min_length']:
                errors[field] = f'{field} must be at least {rules["min_length"]} characters'
            
            if 'pattern' in rules and not re.match(rules['pattern'], value):
                errors[field] = f'{field} format is invalid'
        
        # Number validations
        if isinstance(value, (int, float)):
            if 'min_value' in rules and value < rules['min_value']:
                errors[field] = f'{field} must be at least {rules["min_value"]}'
            
            if 'max_value' in rules and value > rules['max_value']:
                errors[field] = f'{field} must be at most {rules["max_value"]}'
        
        # Choices validation
        if 'choices' in rules and value not in rules['choices']:
            errors[field] = f'{field} must be one of: {", ".join(rules["choices"])}'
    
    return {
        'valid': len(errors) == 0,
        'errors': errors
    }


def sanitize_input(value: str) -> str:
    """
    Sanitize string input
    
    Args:
        value: Input string
        
    Returns:
        Sanitized string
    """
    if not isinstance(value, str):
        return value
    
    # Strip whitespace
    value = value.strip()
    
    # Remove potentially dangerous characters
    # This is basic; adjust based on security requirements
    dangerous_chars = ['<', '>', '"', "'", '&']
    for char in dangerous_chars:
        value = value.replace(char, '')
    
    return value
```

## Authentication & Authorization

### Permission Decorator

```python
# app/modules/auth/permissions_system_module.py
from functools import wraps
from flask import abort, g, current_app


def require_permission(permission: str):
    """
    Decorator to require specific permission
    
    Args:
        permission: Required permission (e.g., 'resource.read')
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Check if user is authenticated
            if not hasattr(g, 'user') or g.user is None:
                current_app.logger.warning(f'Unauthorized access attempt to {permission}')
                abort(401)
            
            # Check permission
            if not g.user.has_permission(permission):
                current_app.logger.warning(
                    f'User {g.user.id} lacks permission: {permission}'
                )
                abort(403)
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def require_any_permission(*permissions):
    """
    Decorator requiring any of the specified permissions
    
    Args:
        *permissions: List of acceptable permissions
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not hasattr(g, 'user') or g.user is None:
                abort(401)
            
            # Check if user has any of the permissions
            if not any(g.user.has_permission(p) for p in permissions):
                abort(403)
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator
```

## Performance Optimization

### Efficient Queries

Use select_related for referenced documents:

```python
# INEFFICIENT: N+1 queries
employees = Employee.objects()
for emp in employees:
    company_name = emp.company.name  # Separate query each time

# EFFICIENT: Single query with select_related
employees = Employee.objects().select_related()
for emp in employees:
    company_name = emp.company.name  # Already loaded
```

### Pagination

Always paginate large result sets:

```python
@resource_bp.route('/', methods=['GET'])
def list_resources():
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)
    
    query = Resource.objects()
    total = query.count()
    
    skip = (page - 1) * per_page
    resources = list(query.skip(skip).limit(per_page))
    
    return success_response(data={
        'items': [r.to_dict() for r in resources],
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': total
        }
    })
```

### Field Selection

Only return required fields:

```python
# Full document
resources = Resource.objects().only('id', 'name', 'status')

# Exclude fields
resources = Resource.objects().exclude('large_text_field')
```

### Caching

Implement caching for frequently accessed data:

```python
from flask import current_app
from functools import wraps


def cached(timeout=300):
    """Cache decorator for endpoints"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            cache_key = f'{f.__name__}:{str(args)}:{str(kwargs)}'
            
            # Try to get from cache
            cached_result = current_app.cache.get(cache_key)
            if cached_result:
                return cached_result
            
            # Execute function and cache result
            result = f(*args, **kwargs)
            current_app.cache.set(cache_key, result, timeout=timeout)
            
            return result
        return decorated_function
    return decorator
```

