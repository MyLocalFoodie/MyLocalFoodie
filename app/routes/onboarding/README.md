# Onboarding Routes

## Overview

The Onboarding Routes module provides API endpoints for onboarding new companies, venues, and employees into the MyLocalFoodie system. This module handles the complete onboarding workflow with validation, security, and audit logging.

**Note**: This directory contains API route handlers (returning JSON), not template-based routes. The files in this directory are identical to those in `app/api/v1/features/onboarding/routes/`.

## Purpose

This routing module handles:
- Company registration with admin user creation
- Venue creation and assignment to companies
- Employee onboarding with full employment details
- Utility endpoints for fetching reference data (roles, companies, venues, work areas)
- ID generation for preview functionality
- ACN (Australian Company Number) validation

## Directory Structure

```
app/routes/onboarding/
├── __init__.py              # Package initialization, imports all route modules
├── company_routes.py        # Company registration API routes
├── venue_routes.py          # Venue creation API routes
├── employee_routes.py       # Employee onboarding API routes
├── utility_routes.py        # Utility endpoints for forms
└── README.md               # This file
```

## Relationship with API Module

The files in this directory are **identical** to those in:
```
app/api/v1/features/onboarding/routes/
```

This may be due to:
1. Symbolic linking for organizational purposes
2. Module aliasing for backward compatibility
3. Duplicate import locations

## Blueprint Configuration

All routes use the `onboarding_bp` blueprint defined in `app/api/v1/features/onboarding/bp.py`:

```python
onboarding_bp = Blueprint(
    "onboarding",
    __name__,
    url_prefix="/api/v1/onboarding",
)
```

**URL Prefix**: `/api/v1/onboarding`

**Blueprint Name**: `onboarding`

## Route Modules

### 1. Company Routes (`company_routes.py`)

Handles company registration and ACN validation.

#### Endpoints

##### POST `/api/v1/onboarding/company`
Register a new company with admin user.

**Authentication**: None (public registration)

**Request Schema**:
```json
{
  "company_name": "My Restaurant Group",
  "director_name": "John Smith",
  "acn": "123 456 789",
  "head_office": {
    "address": "123 Main St",
    "suburb": "Sydney",
    "state": "NSW",
    "post_code": "2000"
  },
  "admin_user": {
    "first_name": "Jane",
    "last_name": "Doe",
    "email": "jane@example.com",
    "phone": "+61412345678",
    "password": "SecurePassword123!"
  }
}
```

**Response (200 OK)**:
```json
{
  "company_id": "CNY-0001",
  "company_name": "My Restaurant Group",
  "admin_user_id": "CNY-0001-0001",
  "admin_email": "jane@example.com",
  "jwt_token": "eyJ...",
  "venue_id": "VEN-0001-01",
  "message": "Company onboarded successfully"
}
```

**Features**:
- ACN validation with checksum verification
- Duplicate ACN detection
- Admin user creation with Executive permissions
- Head office venue creation
- JWT token generation for immediate login
- Audit logging

##### POST `/api/v1/onboarding/company/validate-acn`
Validate an Australian Company Number (ACN).

**Authentication**: None

**Request Schema**:
```json
{
  "acn": "123456789"
}
```

**Response (200 OK)**:
```json
{
  "valid": true,
  "normalized": "123 456 789",
  "message": "ACN is valid"
}
```

### 2. Venue Routes (`venue_routes.py`)

Handles venue creation for existing companies.

#### Endpoints

##### POST `/api/v1/onboarding/venue`
Add a new venue to an existing company.

**Authentication**: Required (JWT token)

**Authorization**: Senior Management or Executive

**Request Schema**:
```json
{
  "company_id": "CNY-0001",
  "venue_name": "Downtown Location",
  "location": {
    "address": "456 King St",
    "suburb": "Melbourne",
    "state": "VIC",
    "post_code": "3000"
  },
  "work_areas": [
    {"name": "Kitchen"},
    {"name": "Bar"},
    {"name": "Dining Room"}
  ],
  "venue_manager_id": "CNY-0001-0001-000001"
}
```

**Response (200 OK)**:
```json
{
  "venue_id": "VEN-0001-02",
  "venue_name": "Downtown Location",
  "work_area_ids": ["WAI-0001-0001", "WAI-0001-0002", "WAI-0001-0003"],
  "work_areas": ["Kitchen", "Bar", "Dining Room"],
  "message": "Venue Downtown Location onboarded successfully"
}
```

**Features**:
- Company existence validation
- Venue manager authorization check
- Entity type constraint enforcement
- Work area taxonomy validation
- Atomic ID generation
- Audit logging

### 3. Employee Routes (`employee_routes.py`)

Handles employee onboarding with full employment details.

#### Endpoints

##### POST `/api/v1/onboarding/employee`
Onboard a new employee to a venue and work area.

**Authentication**: Required

**Authorization**: Senior Management or Executive

**Request Schema**:
```json
{
  "company_id": "CNY-0001",
  "venue_id": "VEN-0001-01",
  "work_area_id": "WAI-0001-0001",
  "work_area_name": "Kitchen",
  "role_id": "BOH-EMP-001",
  "role_name": "Line Cook",
  "personal": {
    "first_name": "Michael",
    "last_name": "Johnson",
    "preferred_name": "Mike",
    "date_of_birth": "1990-05-15",
    "address": "789 Oak Ave",
    "suburb": "Brisbane",
    "state": "QLD",
    "post_code": "4000",
    "personal_contact": "+61487654321"
  },
  "employment": {
    "hired_date": "2023-01-15",
    "employment_type": "full time",
    "pay_type": "hourly",
    "hourly_rate": 28.50,
    "currency": "AUD"
  },
  "next_of_kin": {
    "name": "Sarah Johnson",
    "relationship": "Spouse",
    "contact": "+61412345678"
  },
  "temporary_password": "TempPass123456!"
}
```

**Response (200 OK)**:
```json
{
  "linking_id": "CNY-0001-0001",
  "payroll_id": "KIT-0001",
  "work_email": "KIT-0001@mylocalfoodie.com",
  "first_name": "Michael",
  "last_name": "Johnson",
  "role_name": "Line Cook",
  "message": "Employee Michael Johnson onboarded successfully"
}
```

**Features**:
- Complete ID generation (linking_id, payroll_id, work_email)
- Leave entitlements initialization (Australian standards)
- Role and permissions assignment
- Password hashing with BCrypt
- Australian phone number validation
- Audit logging

### 4. Utility Routes (`utility_routes.py`)

Provides utility endpoints for onboarding forms.

#### Endpoints

##### GET `/api/v1/onboarding/roles`
Get all role mappings for employee onboarding form.

**Authentication**: None (public)

**Response (200 OK)**:
```json
{
  "BOH": {
    "BOH-EXE-001": {
      "role_name": "Executive Chef",
      "description": "Head of kitchen operations"
    },
    "BOH-EMP-001": {
      "role_name": "Line Cook",
      "description": "Prepares food items"
    }
  },
  "FOH": {
    "FOH-EXE-001": {
      "role_name": "General Manager",
      "description": "Oversees front-of-house operations"
    }
  }
}
```

##### GET `/api/v1/onboarding/companies`
Get companies accessible by the authenticated user.

**Authentication**: Required

**Response (200 OK)**:
```json
[
  {
    "company_id": "CNY-0001",
    "company_name": "My Restaurant Group"
  }
]
```

##### GET `/api/v1/onboarding/venues?company_id=CNY-0001`
Get venues for a specified company.

**Authentication**: Required

**Query Parameters**:
- `company_id` (required): Company ID to fetch venues for

**Response (200 OK)**:
```json
[
  {
    "venue_id": "VEN-0001-01",
    "venue_name": "Downtown Location"
  },
  {
    "venue_id": "VEN-0001-02",
    "venue_name": "Beachside Restaurant"
  }
]
```

##### GET `/api/v1/onboarding/work-areas?venue_id=VEN-0001-01`
Get work areas for a specified venue.

**Authentication**: Required

**Query Parameters**:
- `venue_id` (required): Venue ID to fetch work areas for

**Response (200 OK)**:
```json
[
  {
    "work_area_id": "WAI-0001-0001",
    "name": "Kitchen"
  },
  {
    "work_area_id": "WAI-0001-0002",
    "name": "Bar"
  }
]
```

##### POST `/api/v1/onboarding/generate-employee-ids`
Generate linking_id and payroll_id for employee preview.

**Authentication**: Required

**Request Schema**:
```json
{
  "company_id": "CNY-0001",
  "work_area_id": "WAI-0001-0001",
  "work_area_name": "Kitchen"
}
```

**Response (200 OK)**:
```json
{
  "linking_id": "CNY-0001-0005",
  "payroll_id": "KIT-0005"
}
```

## Security Features

### Input Sanitization

All POST endpoints use the `@sanitize_request_json` decorator:
```python
@sanitize_request_json(required=True)
```

This prevents MongoDB injection and ensures safe data handling.

### Authentication & Authorization

#### Authentication Decorator
```python
@require_auth
```

Validates JWT token and loads user into `g.current_user`.

#### Authorization Checks

**Company Registration**: Public (no auth required)

**Venue Creation**: Senior Management or Executive

**Employee Onboarding**: Senior Management or Executive

**Utility Endpoints**: Mixed (some public, some authenticated)

### Password Security

- Minimum 12 characters enforced
- BCrypt hashing with salt
- Password history tracking
- Temporary passwords for new employees

### Audit Logging

All operations log:
- Request metadata (IP address, timestamp)
- Requesting user ID
- Entity IDs created
- Success/failure status

Example:
```
INFO - Company onboarded successfully: CNY-0001 | Admin: CNY-0001-0001 | IP: 192.168.1.1
INFO - Venue onboarded successfully: VEN-0001-02 | Company: CNY-0001 | Manager: EMP-001 | IP: 192.168.1.1
INFO - Employee onboarded successfully: CNY-0001-0005 | Payroll ID: KIT-0005 | IP: 192.168.1.1
```

## Data Validation

### ACN Validation

Australian Company Number validation includes:
1. Format check (9 digits)
2. Checksum algorithm verification
3. Normalization to "XXX XXX XXX" format
4. Duplicate detection

### Phone Number Validation

Australian phone number validation for:
- Domestic numbers
- Mobile numbers
- Toll-free numbers
- International numbers (E.164 format)

### Date Validation

ISO format date strings converted to datetime objects:
```python
datetime.fromisoformat("2023-01-15")
```

### Entity Validation

- Company existence before venue creation
- Venue existence before employee assignment
- Work area existence in venue
- Manager role and permissions

## Leave Entitlements (Australian Standards)

Employees receive leave entitlements based on Australian Fair Work standards:

### Full-Time Employees
- Annual leave: 152 hours (4 weeks)
- Sick leave: 76 hours (2 weeks)
- Carers leave: 38 hours (1 week)
- Bereavement leave: 15.2 hours (2 days)
- Maternity leave: 1976 hours (52 weeks unpaid)

### Part-Time Employees
- Pro-rated at 50% of full-time entitlements

### Casual Employees
- No leave entitlements (casual loading instead)

## Permission Assignment

Permissions are automatically assigned based on role classification:

| Classification | Permissions |
|----------------|-------------|
| EXE (Executive) | manage_company, create_locations, onboard_new_hire, manage_payroll, view_all_data, edit_all_data, delete_records, manage_permissions, view_reports, edit_team_members |
| SRM (Senior Mgmt) | create_locations, onboard_new_hire, manage_payroll, view_department_data, edit_department_data, view_reports, edit_team_members |
| MGT (Management) | view_department_data, edit_team_members, view_reports, manage_work_area |
| EMP (Employee) | view_own_data, edit_own_profile |

## ID Generation

### Company ID
Format: `CNY-XXXX`

Example: `CNY-0001`, `CNY-0002`

### Venue ID
Format: `VEN-XXXX-YY`

Example: `VEN-0001-01`, `VEN-0001-02`

### Work Area ID
Format: `WAI-XXXX-YYYY`

Example: `WAI-0001-0001`, `WAI-0001-0002`

### Linking ID
Format: `CNY-XXXX-YYYY`

Example: `CNY-0001-0001`, `CNY-0001-0002`

### Payroll ID
Format: `{AREA_CODE}-XXXX`

Example: `KIT-0001` (Kitchen), `BAR-0002` (Bar), `FOH-0003` (Front of House)

## Error Handling

### HTTP Status Codes

| Code | Meaning | Example |
|------|---------|---------|
| 200 | Success | Resource created/retrieved successfully |
| 400 | Bad Request | Missing required fields, validation error |
| 401 | Unauthorized | Missing/invalid JWT token |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Company/venue/employee not found |
| 409 | Conflict | ACN already exists |
| 500 | Server Error | Database error, unexpected exception |

### Error Response Format

```json
{
  "error": "Error message description"
}
```

### Validation Error Examples

```json
{
  "error": "Missing required fields: company_name, acn"
}
```

```json
{
  "error": "Invalid ACN checksum"
}
```

```json
{
  "error": "Company CNY-0001 not found"
}
```

## Dependencies

### Internal Dependencies

| Module | Purpose |
|--------|---------|
| `..bp.onboarding_bp` | Blueprint instance |
| `..services.CompanyOnboardingService` | Company business logic |
| `..services.VenueOnboardingService` | Venue business logic |
| `..services.EmployeeOnboardingService` | Employee business logic |
| `app.utils.auth.decorators` | Authentication decorators |
| `app.utils.validation.mongodb_sanitization` | Input sanitization |

### External Dependencies

| Library | Usage |
|---------|-------|
| `flask` | Web framework (request, jsonify, g) |
| `logging` | Error and event logging |
| `datetime` | Date handling |

## Testing

### Unit Test Example

```python
import unittest
from flask import Flask, g
from unittest.mock import patch, MagicMock
from app.routes.onboarding import company_routes

class TestCompanyRoutes(unittest.TestCase):

    def setUp(self):
        self.app = Flask(__name__)
        from app.api.v1.features.onboarding.bp import onboarding_bp
        self.app.register_blueprint(onboarding_bp)
        self.client = self.app.test_client()

    @patch('app.routes.onboarding.company_routes.CompanyOnboardingService')
    def test_register_company_success(self, mock_service):
        mock_service.onboard_company.return_value = {
            "company_id": "CNY-0001",
            "message": "Success"
        }

        response = self.client.post('/api/v1/onboarding/company',
                                    json={
                                        "company_name": "Test Co",
                                        "director_name": "John Doe",
                                        "acn": "123456789",
                                        "head_office": {
                                            "address": "123 St",
                                            "suburb": "Sydney",
                                            "state": "NSW",
                                            "post_code": "2000"
                                        },
                                        "admin_user": {
                                            "first_name": "Jane",
                                            "last_name": "Doe",
                                            "email": "jane@test.com",
                                            "phone": "+61412345678",
                                            "password": "SecurePass123!"
                                        }
                                    })

        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data['company_id'], 'CNY-0001')

    def test_register_company_missing_fields(self):
        response = self.client.post('/api/v1/onboarding/company',
                                    json={"company_name": "Test Co"})

        self.assertEqual(response.status_code, 400)
        data = response.get_json()
        self.assertIn('Missing required fields', data['error'])
```

### Integration Test Example

```python
import pytest
from app import create_app
from app.models.business_entities.companies_models import BusinessEntity

@pytest.fixture
def client():
    app = create_app('testing')
    with app.test_client() as client:
        yield client

def test_full_onboarding_workflow(client):
    # Step 1: Register company
    company_response = client.post('/api/v1/onboarding/company', json={
        # ... full company data
    })
    assert company_response.status_code == 200
    company_data = company_response.get_json()
    company_id = company_data['company_id']
    token = company_data['jwt_token']

    # Step 2: Add venue
    venue_response = client.post('/api/v1/onboarding/venue',
                                  headers={'Authorization': f'Bearer {token}'},
                                  json={
                                      # ... venue data
                                  })
    assert venue_response.status_code == 200

    # Step 3: Onboard employee
    employee_response = client.post('/api/v1/onboarding/employee',
                                    headers={'Authorization': f'Bearer {token}'},
                                    json={
                                        # ... employee data
                                    })
    assert employee_response.status_code == 200
```

## Configuration Requirements

### Flask Application Setup

```python
from flask import Flask
from app.api.v1.features.onboarding.bp import onboarding_bp, init_app

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'

# Register blueprint
init_app(app)
# Or manually:
# app.register_blueprint(onboarding_bp)
```

### Environment Variables

```bash
# .env
SECRET_KEY=your-secret-key
MONGODB_URI=mongodb://localhost:27017/
MONGODB_DB=mylocalfoodie
JWT_SECRET_KEY=your-jwt-secret
```

## Best Practices

### 1. Always Validate Input
```python
# Check required fields
if not data.get('company_id'):
    return jsonify({"error": "company_id is required"}), 400
```

### 2. Use Services for Business Logic
```python
# Good: Use service layer
result = CompanyOnboardingService.onboard_company(...)

# Bad: Direct database access in routes
db.companies.insert_one(company_data)
```

### 3. Log Important Events
```python
logger.info(f"Company registered: {company_id} by IP: {request_ip}")
```

### 4. Handle Exceptions Gracefully
```python
try:
    result = service.onboard_company(...)
    return jsonify(result), 200
except ValueError as e:
    logger.warning(f"Validation error: {e}")
    return jsonify({"error": str(e)}), 400
except Exception as e:
    logger.error(f"Unexpected error: {e}", exc_info=True)
    return jsonify({"error": "Internal server error"}), 500
```

## Frontend Integration Example

### JavaScript Client

```javascript
class OnboardingAPI {
  constructor(baseURL = '/api/v1/onboarding') {
    this.baseURL = baseURL;
  }

  async registerCompany(companyData) {
    const response = await fetch(`${this.baseURL}/company`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(companyData)
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error);
    }

    return await response.json();
  }

  async addVenue(venueData, token) {
    const response = await fetch(`${this.baseURL}/venue`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify(venueData)
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error);
    }

    return await response.json();
  }

  async getRoles() {
    const response = await fetch(`${this.baseURL}/roles`);
    return await response.json();
  }
}

// Usage
const api = new OnboardingAPI();

try {
  const result = await api.registerCompany({
    company_name: "My Restaurant",
    // ... other fields
  });
  console.log('Company registered:', result.company_id);
  console.log('JWT token:', result.jwt_token);
} catch (error) {
  console.error('Registration failed:', error.message);
}
```

## Troubleshooting

### Common Issues

1. **Missing Required Fields Error**:
   - Verify all required fields are present in request
   - Check field names match exactly (case-sensitive)
   - Validate nested object structure

2. **ACN Validation Fails**:
   - Ensure ACN is 9 digits
   - Check checksum calculation
   - Verify ACN doesn't already exist

3. **Authentication Failures**:
   - Check JWT token is included in Authorization header
   - Verify token is not expired
   - Ensure user has required role

4. **ID Generation Conflicts**:
   - IDs are atomic and collision-resistant
   - If errors persist, check database indexes
   - Review ID generator utilities

## Related Documentation

- `app/api/v1/features/onboarding/README.md`: Comprehensive API documentation
- `app/api/v1/features/onboarding/services/README.md`: Service layer documentation
- ACN Validation: Australian Securities and Investments Commission (ASIC) guidelines
- Fair Work Australia: Leave entitlements standards

## Version History

- **v1.0.0**: Initial implementation with company, venue, and employee onboarding

## Support

For issues or questions:
- Check application logs for detailed error messages
- Verify database connectivity
- Test services independently
- Review input data format and validation
