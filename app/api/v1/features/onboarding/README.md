# Onboarding API Feature Module

## Overview

The Onboarding API Feature Module is a comprehensive, production-ready system for onboarding companies, venues, and employees into the MyLocalFoodie platform. This module provides complete onboarding functionality with security, validation, ID generation, and Australian compliance standards.

## Purpose

This feature module provides:
- **Company Onboarding**: Register new companies with admin users and head office venues
- **Venue Onboarding**: Add new venues to existing companies with work area configuration
- **Employee Onboarding**: Complete employee registration with employment details and leave entitlements
- **Utility Services**: Reference data, ID generation, and validation helpers
- **Security**: Authentication, authorization, input sanitization, and audit logging
- **Australian Compliance**: ACN validation, leave entitlements, phone number validation

## Directory Structure

```
app/api/v1/features/onboarding/
├── __init__.py                      # Package initialization and exports
├── bp.py                            # Blueprint definition and registration
├── routes/                          # API route handlers
│   ├── __init__.py
│   ├── company_routes.py            # Company registration endpoints
│   ├── venue_routes.py              # Venue creation endpoints
│   ├── employee_routes.py           # Employee onboarding endpoints
│   └── utility_routes.py            # Utility and reference data endpoints
├── services/                        # Business logic layer
│   ├── __init__.py
│   ├── company_onboarding_service.py    # Company onboarding business logic
│   ├── venue_onboarding_service.py      # Venue onboarding business logic
│   └── employee_onboarding_service.py   # Employee onboarding business logic
└── README.md                        # This file
```

## Architecture

### Layered Architecture

```
┌─────────────────────────────────────┐
│     Routes Layer (API Handlers)     │
│  - Input validation                 │
│  - Authentication/Authorization     │
│  - Request/Response formatting      │
└─────────────┬───────────────────────┘
              │
┌─────────────▼───────────────────────┐
│    Services Layer (Business Logic)  │
│  - Domain operations                │
│  - Data validation                  │
│  - ID generation                    │
│  - Leave calculations               │
└─────────────┬───────────────────────┘
              │
┌─────────────▼───────────────────────┐
│      Models Layer (Data Access)     │
│  - MongoDB ODM (MongoEngine)        │
│  - Data persistence                 │
│  - Query operations                 │
└─────────────────────────────────────┘
```

### Separation of Concerns

- **Routes**: HTTP concerns (request parsing, response formatting, auth)
- **Services**: Business logic (validation, calculations, workflows)
- **Models**: Data persistence (database operations, schema)

## Blueprint Configuration

### Blueprint Definition (`bp.py`)

```python
from flask import Blueprint

onboarding_bp = Blueprint(
    "onboarding",
    __name__,
    url_prefix="/api/v1/onboarding",
)
```

**URL Prefix**: `/api/v1/onboarding`

**Blueprint Name**: `onboarding`

### Registration Function

```python
def init_app(app):
    """
    Initialize the onboarding blueprint with the Flask app.

    Args:
        app: Flask application instance
    """
    app.register_blueprint(onboarding_bp)
```

### Usage

```python
from flask import Flask
from app.api.v1.features.onboarding import init_app

app = Flask(__name__)
init_app(app)
```

## API Endpoints

### Company Onboarding

#### POST `/api/v1/onboarding/company`

Register a new company with admin user and head office.

**Authentication**: None (public registration)

**Input Sanitization**: `@sanitize_request_json`

**Request Schema**:
```json
{
  "company_name": "My Restaurant Group",
  "director_name": "John Smith",
  "acn": "123 456 789",
  "head_office": {
    "address": "123 Main Street",
    "suburb": "Sydney",
    "state": "NSW",
    "post_code": "2000"
  },
  "admin_user": {
    "first_name": "Jane",
    "last_name": "Doe",
    "email": "jane.doe@example.com",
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
  "admin_email": "jane.doe@example.com",
  "jwt_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "venue_id": "VEN-0001-01",
  "message": "Company My Restaurant Group onboarded successfully with admin user CNY-0001-0001"
}
```

**Workflow**:
1. Validate ACN format and checksum
2. Check for duplicate ACN
3. Generate unique company ID (atomic)
4. Create admin user with Executive permissions
5. Create head office venue
6. Hash admin password with BCrypt
7. Generate JWT token for immediate login
8. Audit log all operations

#### POST `/api/v1/onboarding/company/validate-acn`

Validate an Australian Company Number.

**Authentication**: None

**Request Schema**:
```json
{
  "acn": "123456789"
}
```

**Response (200 OK - Valid)**:
```json
{
  "valid": true,
  "normalized": "123 456 789",
  "message": "ACN is valid"
}
```

**Response (200 OK - Invalid)**:
```json
{
  "valid": false,
  "message": "Invalid ACN checksum"
}
```

### Venue Onboarding

#### POST `/api/v1/onboarding/venue`

Add a new venue to an existing company.

**Authentication**: Required (`@require_auth`)

**Authorization**: Senior Management or Executive

**Input Sanitization**: `@sanitize_request_json`

**Request Schema**:
```json
{
  "company_id": "CNY-0001",
  "venue_name": "Downtown Location",
  "location": {
    "address": "456 King Street",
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
  "message": "Venue Downtown Location onboarded successfully to company CNY-0001"
}
```

**Workflow**:
1. Validate company exists
2. Validate venue manager exists and has appropriate role
3. Check entity type constraints
4. Validate work areas against taxonomy
5. Generate venue ID and work area IDs (atomic)
6. Create venue with work areas
7. Add venue to company
8. Audit log operation

### Employee Onboarding

#### POST `/api/v1/onboarding/employee`

Onboard a new employee with complete employment details.

**Authentication**: Required (`@require_auth`)

**Authorization**: Senior Management or Executive

**Input Sanitization**: `@sanitize_request_json`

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
    "address": "789 Oak Avenue",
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
  "message": "Employee Michael Johnson onboarded successfully with payroll ID KIT-0001"
}
```

**Workflow**:
1. Validate company, venue, and work area exist
2. Validate Australian phone numbers
3. Generate employee IDs (linking_id, payroll_id) atomically
4. Generate work email
5. Hash temporary password
6. Initialize leave entitlements (Australian standards)
7. Assign permissions based on role classification
8. Create employment and security records
9. Save employee to database
10. Audit log operation

### Utility Endpoints

#### GET `/api/v1/onboarding/roles`

Get all role mappings for employee forms.

**Authentication**: None (public)

**Response (200 OK)**:
```json
{
  "BOH": {
    "EXE": [
      {
        "role": "Executive Chef",
        "role_id": "BOH-EXE-202",
        "description": "Head of kitchen operations"
      }
    ],
    "EMP": [
      {
        "role": "Line Cook",
        "role_id": "BOH-EMP-001",
        "description": "Prepares food items"
      }
    ]
  },
  "FOH": { /* ... */ },
  "GSH": { /* ... */ },
  "ADM": { /* ... */ }
}
```

#### GET `/api/v1/onboarding/companies`

Get companies for authenticated user.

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

#### GET `/api/v1/onboarding/venues?company_id=CNY-0001`

Get venues for a company.

**Authentication**: Required

**Response (200 OK)**:
```json
[
  {
    "venue_id": "VEN-0001-01",
    "venue_name": "Head Office"
  },
  {
    "venue_id": "VEN-0001-02",
    "venue_name": "Downtown Location"
  }
]
```

#### GET `/api/v1/onboarding/work-areas?venue_id=VEN-0001-01`

Get work areas for a venue.

**Authentication**: Required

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

#### POST `/api/v1/onboarding/generate-employee-ids`

Generate employee IDs for form preview.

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

## Service Layer

### CompanyOnboardingService

**Location**: `services/company_onboarding_service.py`

#### Key Methods

##### `onboard_company()`

Complete company registration workflow.

**Features**:
- ACN validation with checksum algorithm
- Duplicate ACN detection
- Atomic company ID generation
- Admin user creation with Executive permissions
- Head office venue setup
- Password hashing (BCrypt)
- JWT token generation
- Audit logging

**Example**:
```python
from app.api.v1.features.onboarding.services import CompanyOnboardingService

result = CompanyOnboardingService.onboard_company(
    company_name="My Restaurant",
    director_name="John Smith",
    acn="123 456 789",
    head_office_address={
        "address": "123 Main St",
        "suburb": "Sydney",
        "state": "NSW",
        "post_code": "2000"
    },
    admin_user={
        "first_name": "Jane",
        "last_name": "Doe",
        "email": "jane@example.com",
        "phone": "+61412345678",
        "password": "SecurePass123!"
    },
    request_ip="192.168.1.1"
)

print(f"Company ID: {result['company_id']}")
print(f"JWT Token: {result['jwt_token']}")
```

### VenueOnboardingService

**Location**: `services/venue_onboarding_service.py`

#### Key Methods

##### `onboard_venue()`

Add venue to existing company with work areas.

**Features**:
- Company existence validation
- Manager authorization checks
- Entity type constraint enforcement
- Work area taxonomy validation
- Atomic venue and work area ID generation
- Audit logging

**Example**:
```python
from app.api.v1.features.onboarding.services import VenueOnboardingService

result = VenueOnboardingService.onboard_venue(
    company_id="CNY-0001",
    venue_name="Downtown Location",
    location_address={
        "address": "456 King St",
        "suburb": "Melbourne",
        "state": "VIC",
        "post_code": "3000"
    },
    work_areas=[
        {"name": "Kitchen"},
        {"name": "Bar"}
    ],
    venue_manager_id="CNY-0001-0001-000001",
    request_by="CNY-0001-0001",
    request_ip="192.168.1.1"
)

print(f"Venue ID: {result['venue_id']}")
print(f"Work Areas: {result['work_area_ids']}")
```

### EmployeeOnboardingService

**Location**: `services/employee_onboarding_service.py`

#### Key Methods

##### `onboard_employee()`

Complete employee registration with employment details.

**Features**:
- Entity validation (company, venue, work area)
- Australian phone number validation
- Atomic ID generation (linking_id, payroll_id)
- Work email generation
- Leave entitlements initialization (AU standards)
- Permission assignment by role
- Password hashing and security setup
- Audit logging

**Example**:
```python
from app.api.v1.features.onboarding.services import EmployeeOnboardingService
from datetime import datetime

result = EmployeeOnboardingService.onboard_employee(
    company_id="CNY-0001",
    venue_id="VEN-0001-01",
    work_area_id="WAI-0001-0001",
    work_area_name="Kitchen",
    role_id="BOH-EMP-001",
    role_name="Line Cook",
    personal_details={
        "first_name": "Michael",
        "last_name": "Johnson",
        "date_of_birth": datetime(1990, 5, 15),
        "address": "789 Oak Ave",
        "suburb": "Brisbane",
        "state": "QLD",
        "post_code": "4000",
        "personal_contact": "+61487654321"
    },
    employment_details={
        "hired_date": datetime(2023, 1, 15),
        "employment_type": "full time",
        "pay_type": "hourly",
        "hourly_rate": 28.50,
        "currency": "AUD"
    },
    next_of_kin={
        "name": "Sarah Johnson",
        "relationship": "Spouse",
        "contact": "+61412345678"
    },
    temporary_password="TempPass123!",
    request_by="CNY-0001-0001",
    request_ip="192.168.1.1"
)

print(f"Employee ID: {result['payroll_id']}")
print(f"Work Email: {result['work_email']}")
```

##### `initialize_leave_entitlements()`

Initialize leave based on Australian Fair Work standards.

**Leave Entitlements**:

**Full Time**:
- Annual leave: 152 hours (4 weeks)
- Sick leave: 76 hours (2 weeks)
- Carers leave: 38 hours (1 week)
- Bereavement: 15.2 hours (2 days)
- Maternity: 1976 hours (52 weeks unpaid)

**Part Time** (50% pro-rata):
- Annual leave: 76 hours
- Sick leave: 38 hours
- Carers leave: 19 hours
- Bereavement: 7.6 hours
- Maternity: 988 hours

**Casual**:
- No leave entitlements (casual loading instead)

##### `get_permissions_for_role()`

Get permissions based on role classification.

**Permission Matrix**:

| Classification | Permissions |
|----------------|-------------|
| EXE | manage_company, create_locations, onboard_new_hire, manage_payroll, view_all_data, edit_all_data, delete_records, manage_permissions, view_reports, edit_team_members |
| SRM | create_locations, onboard_new_hire, manage_payroll, view_department_data, edit_department_data, view_reports, edit_team_members |
| MGT | view_department_data, edit_team_members, view_reports, manage_work_area |
| EMP | view_own_data, edit_own_profile |

## Security Features

### Authentication

**JWT Token Based Authentication**:
```python
from app.utils.auth.decorators import require_auth

@onboarding_bp.route("/venue", methods=["POST"])
@require_auth
def add_venue():
    current_user = g.current_user
    # ... implementation
```

### Authorization

**Role-Based Access Control**:
- Company registration: Public
- Venue creation: Senior Management or Executive
- Employee onboarding: Senior Management or Executive

**Manager Validation**:
```python
# Manager must have appropriate role
if not (
    manager.role_id.startswith("FOH-SRM")
    or manager.role_id.startswith("FOH-EXE")
    or manager.role_id.startswith("ADM-SRM")
    or manager.role_id.startswith("ADM-EXE")
):
    raise ValueError("Manager does not have appropriate role")
```

### Input Sanitization

**MongoDB Injection Prevention**:
```python
from app.utils.validation.mongodb_sanitization import sanitize_request_json

@onboarding_bp.route("/company", methods=["POST"])
@sanitize_request_json(required=True)
def register_company():
    # Request data is automatically sanitized
    data = request.get_json()
```

### Password Security

**BCrypt Hashing**:
```python
from app.utils.auth.auth_utils import hash_password

hashed_password = hash_password(user_password)
```

**Password Policy**:
- Minimum 12 characters
- Strong password requirements
- Password history tracking
- Force reset on first login (temporary passwords)

### Audit Logging

**Comprehensive Logging**:
```python
logger.info(
    f"Company onboarded successfully: {company_id} | "
    f"Admin: {admin_user_id} | IP: {request_ip or 'unknown'}"
)

logger.info(
    f"Venue onboarded successfully: {venue_id} | "
    f"Company: {company_id} | Manager: {venue_manager_id} | "
    f"Requested by: {request_by or 'unknown'} | IP: {request_ip or 'unknown'}"
)

logger.info(
    f"Employee onboarded successfully: {linking_id} | "
    f"Payroll ID: {payroll_id} | Email: {work_email} | "
    f"Company: {company_id} | Venue: {venue_id} | "
    f"Requested by: {request_by or 'unknown'} | IP: {request_ip or 'unknown'}"
)
```

## ID Generation

### Atomic ID Generation

All IDs are generated atomically to prevent race conditions and collisions:

```python
from app.utils.business_entities.id_generators import (
    generate_company_id,
    generate_venue_id,
    generate_work_area_id,
    generate_linking_id,
    generate_payroll_id
)
```

### ID Formats

| ID Type | Format | Example | Generator |
|---------|--------|---------|-----------|
| Company ID | CNY-XXXX | CNY-0001 | generate_company_id(db) |
| Venue ID | VEN-XXXX-YY | VEN-0001-01 | generate_venue_id(db, company_id) |
| Work Area ID | WAI-XXXX-YYYY | WAI-0001-0001 | generate_work_area_id(db, venue_id) |
| Linking ID | CNY-XXXX-YYYY | CNY-0001-0001 | generate_linking_id(db, company_id, work_area_id) |
| Payroll ID | {CODE}-XXXX | KIT-0001 | generate_payroll_id(db, area_code) |
| Role ID | {DEPT}-{CLASS}-XXX | BOH-EXE-202 | generate_role_id(db, dept, classification) |

### Area Codes

Payroll IDs use area codes based on work area:

| Work Area | Area Code |
|-----------|-----------|
| Kitchen | KIT |
| Bar | BAR |
| Dining Room | FOH |
| Management | MGT |
| Administration | ADM |

## Australian Compliance

### ACN Validation

**Algorithm**: ASIC checksum validation

**Implementation**:
```python
from app.api.v1.features.onboarding.services import validate_acn, normalize_acn

# Normalize ACN
normalized = normalize_acn("123456789")  # Returns "123 456 789"

# Validate checksum
is_valid = validate_acn(normalized)  # Returns True/False
```

**Checksum Algorithm**:
1. Multiply each digit by weights [8,7,6,5,4,3,2,1]
2. Sum all products
3. Subtract from next multiple of 10
4. Result must equal last digit

### Phone Number Validation

**Australian Standards**:
- Domestic: (02) 1234 5678, (03) 1234 5678
- Mobile: 04XX XXX XXX
- Toll-free: 1300 XXX XXX, 1800 XXX XXX
- International: +61 X XXXX XXXX

**Implementation**:
```python
from app.utils.onboarding.phoneNumber_validator_utils import validate_aus_phone_number

is_valid = validate_aus_phone_number("+61412345678")  # Returns True
is_valid = validate_aus_phone_number("0412345678")     # Returns True
is_valid = validate_aus_phone_number("invalid")       # Returns False
```

### Leave Entitlements

Based on Fair Work Australia National Employment Standards:

**Annual Leave**:
- Full-time: 4 weeks (152 hours)
- Part-time: Pro-rata
- Casual: None

**Personal/Carer's Leave**:
- Full-time: 10 days (76 hours sick + 38 hours carers)
- Part-time: Pro-rata
- Casual: None (unpaid)

**Parental Leave**:
- 52 weeks unpaid (1976 hours for full-time)

**Compassionate Leave**:
- 2 days per occasion (15.2 hours)

## Error Handling

### HTTP Status Codes

| Code | Meaning | Usage |
|------|---------|-------|
| 200 | OK | Successful operation |
| 400 | Bad Request | Validation error, missing fields |
| 401 | Unauthorized | Missing or invalid authentication |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource doesn't exist |
| 409 | Conflict | Duplicate resource (e.g., ACN exists) |
| 500 | Server Error | Unexpected exception |

### Error Response Format

```json
{
  "error": "Error message describing the problem"
}
```

### Exception Handling

**Validation Errors**:
```python
except ValueError as e:
    logger.warning(f"Validation error in company registration: {e}")
    return jsonify({"error": str(e)}), 400
```

**Server Errors**:
```python
except Exception as e:
    logger.error(f"Error in company registration: {e}", exc_info=True)
    return jsonify({"error": "Internal server error"}), 500
```

## Dependencies

### Internal Dependencies

| Module | Purpose |
|--------|---------|
| `app.models.business_entities.companies_models` | Company data models |
| `app.models.business_entities.venues_models` | Venue data models |
| `app.models.business_entities.employees_models` | Employee data models |
| `app.models.business_entities.locations_models` | Location data models |
| `app.models.business_entities.workAreas_models` | Work area utilities |
| `app.models.business_entities.employment_models` | Employment data models |
| `app.models.business_entities.base_models` | Base embedded documents |
| `app.models.users.business_users_models` | Business user models |
| `app.utils.business_entities.id_generators` | ID generation utilities |
| `app.utils.auth.auth_utils` | Authentication utilities |
| `app.utils.auth.decorators` | Auth decorators |
| `app.utils.validation.input_validators` | Input validation |
| `app.utils.validation.mongodb_sanitization` | MongoDB sanitization |
| `app.utils.onboarding.phoneNumber_validator_utils` | Phone validation |
| `app.utils.onboarding.acn_validator_helper_utils` | ACN validation |
| `app.utils.onboarding.onboarding_helper_utils` | Role mappings |
| `app.utils.onboarding.role_aliases_utils` | Role aliases |
| `app.utils.payroll.accrualRates_utils` | Leave accrual rates |

### External Dependencies

| Library | Usage |
|---------|-------|
| `flask` | Web framework |
| `mongoengine` | MongoDB ODM |
| `bcrypt` | Password hashing |
| `PyJWT` | JWT token generation |
| `python-dateutil` | Date parsing |

## Testing

### Unit Tests

```python
import unittest
from unittest.mock import patch, MagicMock
from app.api.v1.features.onboarding.services import CompanyOnboardingService

class TestCompanyOnboardingService(unittest.TestCase):

    @patch('app.api.v1.features.onboarding.services.company_onboarding_service.BusinessEntity')
    @patch('app.api.v1.features.onboarding.services.company_onboarding_service.generate_company_id')
    def test_onboard_company(self, mock_gen_id, mock_business_entity):
        mock_gen_id.return_value = "CNY-0001"
        mock_business_entity.objects.return_value.first.return_value = None

        result = CompanyOnboardingService.onboard_company(
            company_name="Test Company",
            director_name="John Doe",
            acn="123 456 789",
            head_office_address={
                "address": "123 St",
                "suburb": "Sydney",
                "state": "NSW",
                "post_code": "2000"
            },
            admin_user={
                "first_name": "Jane",
                "last_name": "Doe",
                "email": "jane@test.com",
                "phone": "+61412345678",
                "password": "SecurePass123!"
            }
        )

        self.assertEqual(result['company_id'], 'CNY-0001')
        self.assertIn('jwt_token', result)
```

### Integration Tests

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
    # Company registration
    company_response = client.post('/api/v1/onboarding/company', json={
        "company_name": "Test Restaurant",
        "director_name": "John Smith",
        "acn": "123456789",
        "head_office": {
            "address": "123 Main St",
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

    assert company_response.status_code == 200
    company_data = company_response.get_json()
    token = company_data['jwt_token']

    # Venue creation
    venue_response = client.post('/api/v1/onboarding/venue',
                                  headers={'Authorization': f'Bearer {token}'},
                                  json={
                                      "company_id": company_data['company_id'],
                                      "venue_name": "Downtown",
                                      "location": {...},
                                      "work_areas": [{"name": "Kitchen"}],
                                      "venue_manager_id": company_data['admin_user_id']
                                  })

    assert venue_response.status_code == 200

    # Employee onboarding
    employee_response = client.post('/api/v1/onboarding/employee',
                                    headers={'Authorization': f'Bearer {token}'},
                                    json={...})

    assert employee_response.status_code == 200
```

## Best Practices

### 1. Use Service Layer for Business Logic

```python
# Good: Use service
result = CompanyOnboardingService.onboard_company(...)

# Bad: Business logic in routes
db.companies.insert_one({...})
```

### 2. Validate All Input

```python
# Check required fields
required_fields = ["company_name", "acn"]
missing = [f for f in required_fields if f not in data]
if missing:
    return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400
```

### 3. Log Important Events

```python
logger.info(f"Company {company_id} registered by IP {request_ip}")
logger.warning(f"Validation error: {error}")
logger.error(f"Unexpected error: {error}", exc_info=True)
```

### 4. Handle Exceptions Gracefully

```python
try:
    result = service.onboard_company(...)
    return jsonify(result), 200
except ValueError as e:
    return jsonify({"error": str(e)}), 400
except Exception as e:
    logger.error(f"Error: {e}", exc_info=True)
    return jsonify({"error": "Internal server error"}), 500
```

### 5. Use Atomic Operations

```python
# Generate IDs atomically to prevent collisions
company_id = generate_company_id(db)  # Thread-safe
```

## Configuration

### Flask App Setup

```python
from flask import Flask
from app.api.v1.features.onboarding import init_app

app = Flask(__name__)
app.config.from_object('config.Config')

init_app(app)
```

### Environment Variables

```bash
# .env
SECRET_KEY=your-secret-key
JWT_SECRET_KEY=your-jwt-secret
MONGODB_URI=mongodb://localhost:27017/
MONGODB_DB=mylocalfoodie
PASSWORD_MIN_LENGTH=12
```

## Troubleshooting

### Common Issues

1. **ACN Validation Fails**:
   - Verify ACN is 9 digits
   - Check checksum calculation
   - Ensure no duplicate ACN exists

2. **Authentication Errors**:
   - Verify JWT token in Authorization header
   - Check token expiration
   - Ensure user has required role

3. **ID Generation Conflicts**:
   - IDs are atomic, conflicts shouldn't occur
   - Check database connection
   - Verify counter collections exist

4. **Leave Entitlements Incorrect**:
   - Verify employment_type ("full time", "part time", "casual")
   - Check AU_LEAVE_STANDARDS constants
   - Review calculate_leave_accrual() function

## Related Documentation

- MongoDB MongoEngine: https://docs.mongoengine.org/
- Flask Documentation: https://flask.palletsprojects.com/
- Fair Work Australia: https://www.fairwork.gov.au/
- ASIC ACN: https://asic.gov.au/

## Version History

- **v1.0.0**: Initial production-ready implementation
  - Company, venue, and employee onboarding
  - Australian compliance (ACN, leave, phone)
  - Security (auth, sanitization, hashing)
  - Audit logging

## Support

For issues or questions:
- Check application logs for detailed errors
- Verify database connectivity
- Test services independently
- Review validation requirements
- Check Australian compliance standards

## Module Exports

```python
# From __init__.py
from .bp import onboarding_bp, init_app
from .services import (
    CompanyOnboardingService,
    VenueOnboardingService,
    EmployeeOnboardingService,
)

__all__ = [
    "onboarding_bp",
    "init_app",
    "CompanyOnboardingService",
    "VenueOnboardingService",
    "EmployeeOnboardingService",
]
```
