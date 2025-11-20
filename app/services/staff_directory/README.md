# Staff Directory Services

## Overview

The Staff Directory Services module provides business logic for employee directory operations within the MyLocalFoodie application. This service layer handles data retrieval, filtering, and role-based access control for the staff directory feature.

## Purpose

This service encapsulates all business logic related to:
- Employee directory retrieval and management
- Role-based access control and data filtering
- Employee search functionality
- Employee profile updates
- Directory statistics and analytics

## Directory Structure

```
app/services/staff_directory/
├── __init__.py              # Package initialization, exports DirectoryService
├── directory_service.py     # Main service class with business logic
└── README.md               # This file
```

## Key Components

### DirectoryService Class

**Location**: `directory_service.py`

The main service class that provides methods for all staff directory operations.

#### Core Methods

##### 1. `get_business_directory(user_role, business_id=None)`

Retrieves business-wide employee directory with role-based filtering.

**Parameters:**
- `user_role` (str): Role of the requesting user
- `business_id` (str, optional): Business ID for filtering

**Returns:**
- `Tuple[List[Dict], Optional[str]]`: (employee_list, error_message)

**Access Control:**
- Executive Management: Full access to all fields
- Senior Management: Limited access (no salary/payroll)
- Management: Basic employee information
- Default: Minimal information

**Example:**
```python
from app.services.staff_directory import DirectoryService

service = DirectoryService()
employees, error = service.get_business_directory(
    user_role='Executive Management',
    business_id='BUS-001'
)

if not error:
    for employee in employees:
        print(f"{employee['first_name']} {employee['last_name']}")
```

##### 2. `get_work_area_directory(work_area_id)`

Retrieves work area-specific employee directory.

**Parameters:**
- `work_area_id` (str): ID of the work area to filter by

**Returns:**
- `Tuple[List[Dict], Optional[str]]`: (employee_list, error_message)

**Example:**
```python
employees, error = service.get_work_area_directory('WA-001')
```

##### 3. `get_employee_by_id(employee_id)`

Fetches a single employee by their unique ID.

**Parameters:**
- `employee_id` (str): Unique identifier for the employee

**Returns:**
- `Tuple[Optional[Dict], Optional[str]]`: (employee_data, error_message)

**Example:**
```python
employee, error = service.get_employee_by_id('EMP-001')
if employee:
    print(f"Name: {employee['first_name']} {employee['last_name']}")
```

##### 4. `search_employees(query, user_role, business_id=None, work_area_id=None)`

Searches for employees by name, email, or position using regex matching.

**Parameters:**
- `query` (str): Search query string
- `user_role` (str): Role of the requesting user
- `business_id` (str, optional): Business ID for filtering
- `work_area_id` (str, optional): Work area ID for filtering

**Returns:**
- `Tuple[List[Dict], Optional[str]]`: (search_results, error_message)

**Search Fields:**
- `first_name` (case-insensitive)
- `last_name` (case-insensitive)
- `email` (case-insensitive)
- `position` (case-insensitive)

**Example:**
```python
results, error = service.search_employees(
    query='smith',
    user_role='Management',
    work_area_id='WA-001'
)
```

##### 5. `update_employee(employee_id, update_data, user_role)`

Updates employee information with authorization checks.

**Parameters:**
- `employee_id` (str): ID of the employee to update
- `update_data` (Dict[str, Any]): Dictionary of fields to update
- `user_role` (str): Role of the requesting user

**Returns:**
- `Tuple[bool, Optional[str]]`: (success, error_message)

**Authorization:**
- Only Executive Management can update employee profiles
- Protected fields (password, password_hash, salt, user_id) are automatically removed

**Example:**
```python
success, error = service.update_employee(
    employee_id='EMP-001',
    update_data={'position': 'Senior Chef', 'status': 'active'},
    user_role='Executive Management'
)
```

##### 6. `can_edit_employee(user_role, user_id, employee_id)`

Checks if a user has permission to edit an employee's profile.

**Parameters:**
- `user_role` (str): Role of the requesting user
- `user_id` (str): ID of the requesting user
- `employee_id` (str): ID of the employee to edit

**Returns:**
- `bool`: True if user can edit, False otherwise

**Business Rules:**
- Only Executive Management can edit profiles
- Users cannot edit their own profiles through this interface

**Example:**
```python
can_edit = service.can_edit_employee(
    user_role='Executive Management',
    user_id='EMP-001',
    employee_id='EMP-002'
)
```

##### 7. `get_directory_stats(business_id=None, work_area_id=None)`

Retrieves statistics about the directory.

**Parameters:**
- `business_id` (str, optional): Business ID for filtering
- `work_area_id` (str, optional): Work area ID for filtering

**Returns:**
- `Dict[str, Any]`: Dictionary with statistics

**Response Structure:**
```python
{
    'total_employees': 150,
    'status_breakdown': {
        'active': 140,
        'on_leave': 8,
        'inactive': 2
    },
    'last_updated': 'real-time'
}
```

**Example:**
```python
stats = service.get_directory_stats(business_id='BUS-001')
print(f"Total employees: {stats['total_employees']}")
```

## Role-Based Access Control

### Data Filtering by Role

The service implements role-based data filtering through the `_clean_employee_data()` private method:

#### Executive Management
- Access: All fields (no restrictions)
- Sensitive fields visible: payrate, salary, emergency_contact, bank_details, tax_file_number

#### Senior Management
- Removed fields: password, salt, password_hash
- Visible: Most employee information including contact details

#### Management
- Removed fields: password, salt, password_hash, payrate, salary
- Visible: Basic employee and work information

#### Default/Other Roles
- Removed fields: password, salt, password_hash, payrate, salary, emergency_contact, bank_details, tax_file_number
- Visible: Public employee information only

### MongoDB Field Sanitization

The service automatically removes the MongoDB `_id` field from all responses for clean JSON serialization.

## Dependencies

### Internal Dependencies
- `models.get_db`: Database connection provider

### External Dependencies
- Python Standard Library:
  - `typing`: Type hints (Tuple, List, Dict, Any, Optional)
  - `logging`: Error and event logging

## Integration Points

### Database Collections

**Users Collection** (`db.users`):
- Fields accessed:
  - `user_id`: Unique employee identifier
  - `business_id`: Business affiliation
  - `work_area_id`: Work area assignment
  - `first_name`, `last_name`: Employee name
  - `email`: Email address
  - `position`: Job position
  - `status`: Employment status
  - Sensitive fields (based on role permissions)

### Service Layer Integration

This service is consumed by:
- `app/routes/staff_directory/directory_routes.py`: Route handlers for web interface
- Other services requiring employee directory access

## Error Handling

All methods return tuples containing data and optional error messages:

```python
# Success case
data, None

# Error case
[], "Error message describing what went wrong"
```

### Common Error Scenarios

1. **Database Connection Errors**: Logged and returned as error messages
2. **Invalid Employee IDs**: Returns None with descriptive error message
3. **Missing Work Area IDs**: Returns empty list with validation error
4. **Authorization Failures**: Returns False or empty results with permission error

## Logging

The service uses Python's `logging` module for comprehensive event tracking:

```python
logger = logging.getLogger(__name__)
```

### Log Levels Used

- `logger.error()`: Database errors, update failures
- `logger.info()`: Not currently used (could add for audit trails)
- `logger.debug()`: Not currently used (could add for debugging)

### Sample Log Messages
```
ERROR - Error fetching business directory: Connection timeout
ERROR - Error fetching employee EMP-001: Employee not found
ERROR - Error updating employee EMP-001: Database write failed
ERROR - Error getting directory stats: Invalid query
```

## Usage Examples

### Complete Workflow Example

```python
from app.services.staff_directory import DirectoryService

# Initialize service
service = DirectoryService()

# Get directory for Executive Management
employees, error = service.get_business_directory(
    user_role='Executive Management',
    business_id='BUS-001'
)

if error:
    print(f"Error: {error}")
else:
    print(f"Found {len(employees)} employees")

    # Search for specific employees
    results, error = service.search_employees(
        query='manager',
        user_role='Executive Management',
        business_id='BUS-001'
    )

    # Update an employee
    if results:
        employee_id = results[0]['user_id']

        # Check edit permission
        can_edit = service.can_edit_employee(
            user_role='Executive Management',
            user_id='EMP-CURRENT',
            employee_id=employee_id
        )

        if can_edit:
            success, error = service.update_employee(
                employee_id=employee_id,
                update_data={'status': 'active'},
                user_role='Executive Management'
            )

    # Get statistics
    stats = service.get_directory_stats(business_id='BUS-001')
    print(f"Directory has {stats['total_employees']} total employees")
```

## Best Practices

### 1. Always Check for Errors
```python
employees, error = service.get_business_directory(user_role, business_id)
if error:
    # Handle error appropriately
    return handle_error(error)
# Proceed with data
```

### 2. Use Type Hints
The service uses comprehensive type hints for better IDE support and code clarity.

### 3. Role-Based Access
Always pass the correct `user_role` to ensure proper data filtering:
```python
# Good
employees, _ = service.get_business_directory(user_role=session.get('user_role'))

# Bad - could expose sensitive data
employees, _ = service.get_business_directory(user_role='Executive Management')
```

### 4. Protect Sensitive Operations
Update operations should always verify user role:
```python
if user_role != 'Executive Management':
    return False, "Insufficient permissions"
```

## Testing Recommendations

### Unit Tests Should Cover

1. **Data Filtering**:
   - Verify correct fields are removed for each role
   - Ensure MongoDB `_id` is always removed

2. **Search Functionality**:
   - Test regex matching for names, emails, positions
   - Verify case-insensitive search
   - Test with special characters

3. **Authorization**:
   - Verify Executive Management-only operations
   - Test self-edit prevention
   - Verify role-based filtering

4. **Error Handling**:
   - Database connection failures
   - Invalid employee IDs
   - Missing required parameters

### Sample Test Structure

```python
import unittest
from unittest.mock import Mock, patch
from app.services.staff_directory import DirectoryService

class TestDirectoryService(unittest.TestCase):

    def setUp(self):
        self.service = DirectoryService()

    @patch('app.services.staff_directory.directory_service.get_db')
    def test_get_business_directory_executive(self, mock_db):
        # Test executive management access
        mock_db.return_value.users.find.return_value = [
            {'user_id': 'EMP-001', 'first_name': 'John', 'salary': 50000}
        ]

        employees, error = self.service.get_business_directory(
            user_role='Executive Management'
        )

        self.assertIsNone(error)
        self.assertEqual(len(employees), 1)
        self.assertIn('salary', employees[0])  # Should see salary
```

## Configuration Requirements

### Database Configuration

Requires MongoDB connection configured through `models.get_db()`:

```python
# Expected configuration in app config
MONGODB_URI = "mongodb://localhost:27017/"
MONGODB_DB = "mylocalfoodie"
```

### Collection Schema

The service expects the `users` collection with these fields:
- `user_id` (str): Unique identifier
- `business_id` (str): Business association
- `work_area_id` (str): Work area assignment
- `first_name`, `last_name` (str): Name fields
- `email` (str): Email address
- `position` (str): Job title
- `status` (str): Employment status

## Performance Considerations

### Database Queries

1. **Indexing Recommendations**:
   ```javascript
   db.users.createIndex({ "business_id": 1 })
   db.users.createIndex({ "work_area_id": 1 })
   db.users.createIndex({ "user_id": 1 }, { unique: true })
   db.users.createIndex({ "first_name": 1, "last_name": 1 })
   db.users.createIndex({ "email": 1 })
   ```

2. **Query Optimization**:
   - Uses MongoDB's `find()` with query filters
   - Employs `$regex` for case-insensitive search
   - Uses `$and` operator for multiple search criteria
   - Aggregation pipeline for statistics

### Caching Considerations

For high-traffic applications, consider implementing caching:
- Cache directory lists with TTL (e.g., 5 minutes)
- Cache search results temporarily
- Invalidate cache on updates

## Security Considerations

1. **Data Protection**:
   - Automatic sensitive field removal based on role
   - Protected fields list prevents password exposure

2. **Authorization**:
   - Role-based access control at service layer
   - Edit permission checks before updates

3. **Input Sanitization**:
   - Consider adding input validation for search queries
   - Validate employee IDs before database queries

4. **Audit Logging**:
   - Consider logging all update operations
   - Track who accessed sensitive employee data

## Version History

- **v1.0**: Initial implementation with core directory operations
- Role-based access control
- Search and update capabilities
- Statistics generation

## Future Enhancements

### Recommended Improvements

1. **Pagination Support**:
   ```python
   def get_business_directory(self, user_role, business_id=None, page=1, per_page=50):
       # Add skip/limit for pagination
   ```

2. **Advanced Filtering**:
   - Filter by department, position, status
   - Date range filters (hire date, etc.)

3. **Bulk Operations**:
   ```python
   def bulk_update_employees(self, employee_ids, update_data, user_role):
       # Update multiple employees at once
   ```

4. **Export Functionality**:
   ```python
   def export_directory(self, user_role, format='csv'):
       # Export to CSV, Excel, PDF
   ```

5. **Audit Trail**:
   - Track all changes to employee records
   - Maintain history of updates

## Support

For issues or questions about the Staff Directory Services:
- Check application logs for error details
- Verify database connection and collection schema
- Ensure proper role configuration in session

## Related Documentation

- `app/routes/staff_directory/README.md`: Route handlers for staff directory
- Database schema documentation
- Authentication and authorization documentation
