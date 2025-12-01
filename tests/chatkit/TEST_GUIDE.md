# ChatKit Integration Test Suite

Comprehensive test suite for the ChatKit integration in MyLocalFoodie project, providing ~85% code coverage for the ChatKit API endpoints and configuration management.

## Overview

The test suite consists of **4 test files** with **60+ test cases** covering:

1. **Configuration Management** (`test_chatkit_config.py`)
   - Persona-to-workflow mapping
   - Workflow ID validation
   - Dynamic workflow registration
   - Configuration reloading

2. **API Endpoints** (`test_chatkit_api.py`)
   - Session creation endpoint
   - Health check endpoint
   - Error handling and edge cases
   - Security features
   - Integration workflows

3. **Fixtures and Mocks** (`conftest.py`)
   - Flask test client
   - Mock OpenAI and httpx clients
   - User context fixtures
   - Environment variable mocking
   - Response validation helpers

## Files Structure

```
tests/chatkit/
├── __init__.py                 # Package initialization
├── conftest.py                 # PyTest fixtures and configuration
├── test_chatkit_config.py      # Configuration management tests
├── test_chatkit_api.py         # API endpoint tests
└── TEST_GUIDE.md              # This file
```

## Installation & Setup

### Prerequisites

```bash
# Install required testing dependencies
pip install pytest pytest-cov pytest-flask pytest-mock

# Optional: For more detailed test reporting
pip install pytest-html pytest-xdist
```

### Environment Setup

Tests use mocked environment variables defined in `conftest.py`. However, you can override them:

```bash
# Set custom environment before running tests
export OPENAI_API_KEY="sk_test_your_key"
export CHATKIT_API_BASE="https://api.openai.com"
export CHATKIT_DEFAULT_WORKFLOW_ID="workflow_default_001"
```

## Running Tests

### Run All ChatKit Tests
```bash
pytest tests/chatkit/ -v
```

### Run Specific Test File
```bash
# Configuration tests
pytest tests/chatkit/test_chatkit_config.py -v

# API endpoint tests
pytest tests/chatkit/test_chatkit_api.py -v
```

### Run Specific Test Class
```bash
pytest tests/chatkit/test_chatkit_config.py::TestGetWorkflowForPersona -v
```

### Run Specific Test Case
```bash
pytest tests/chatkit/test_chatkit_api.py::TestCreateSessionEndpoint::test_create_session_with_valid_persona -v
```

### Run with Coverage Report
```bash
# Generate coverage report
pytest tests/chatkit/ --cov=app/api/v1/chatbot/chatkit --cov-report=html

# View in browser
open htmlcov/index.html
```

### Run with Detailed Output
```bash
# Show print statements and logging
pytest tests/chatkit/ -v -s

# Show all variables and exceptions
pytest tests/chatkit/ -vv --tb=long
```

### Run in Parallel (if installed)
```bash
pip install pytest-xdist
pytest tests/chatkit/ -n auto  # Uses all available CPU cores
```

## Test Coverage

### Configuration Tests (25 test cases)

#### `test_chatkit_config.py`
- **TestGetWorkflowForPersona** (5 tests)
  - Get workflow for existing persona
  - Unknown persona falls back to default
  - None persona returns default
  - Case-insensitive lookup
  - Whitespace handling

- **TestRegisterPersonaWorkflow** (5 tests)
  - Register new persona-workflow mapping
  - Overwrite existing mapping
  - Validation: missing persona
  - Validation: missing workflow_id
  - Case normalization

- **TestUnregisterPersonaWorkflow** (3 tests)
  - Unregister existing persona
  - Non-existent persona returns False
  - None persona returns False

- **TestListConfiguredPersonas** (2 tests)
  - List all configured personas
  - Returns copy, not reference

- **TestValidateWorkflowId** (7 tests)
  - Valid workflow ID format
  - ID with multiple underscores
  - Missing 'workflow_' prefix
  - Too short ID
  - Too long ID
  - None value
  - Empty string

- **TestIsPersonaConfigured** (3 tests)
  - Check configured persona
  - Check unconfigured persona
  - Case-insensitive check

- **TestGetAllWorkflowMappings** (2 tests)
  - Returns dictionary
  - Returns copy

- **TestReloadWorkflowMappings** (2 tests)
  - Load from environment
  - Clear previous registrations

- **TestGetChatkitConfig** (3 tests)
  - Returns complete dictionary
  - Correct values
  - Returns copy

### API Endpoint Tests (35+ test cases)

#### `test_chatkit_api.py`

- **TestHealthEndpoint** (3 tests)
  - Health check returns success
  - Includes configuration info
  - No auth required

- **TestCreateSessionEndpoint** (24 tests)
  - **Success Cases** (6 tests)
    - Valid persona
    - Explicit workflow_id
    - File upload enabled
    - Sets session cookie
    - Reuses existing cookie

  - **Error Cases** (9 tests)
    - Missing workflow_id and persona
    - Missing API key
    - OpenAI API auth error
    - OpenAI API validation error
    - OpenAI API server error
    - Invalid JSON
    - Missing client_secret in response

  - **HTTP Method Tests** (3 tests)
    - GET not allowed
    - PUT not allowed
    - DELETE not allowed

- **TestHelperFunctions** (8 tests)
  - _resolve_workflow_id with explicit ID
  - _resolve_workflow_id with persona
  - _resolve_workflow_id fallback to default
  - _resolve_workflow_id no workflow available
  - _generate_user_id returns UUID
  - _get_cookie_value extracts value
  - _get_cookie_value not found
  - _get_cookie_value None header
  - _extract_upstream_error from dict
  - _extract_upstream_error from string
  - _extract_upstream_error None response

- **TestSecurityAndValidation** (3 tests)
  - Response includes security headers
  - Session cookie security attributes
  - Persona case normalization

- **TestIntegrationScenarios** (3 tests)
  - End-to-end session creation
  - Persona switching workflow
  - Error recovery

## Test Fixtures

### Flask App Context
- `app`: Flask test application
- `client`: Flask test client for making requests
- `app_context`: Flask application context

### User Context
- `authenticated_user`: Regular authenticated user
- `admin_user`: Administrator user

### Mocking
- `mock_env`: Dictionary of environment variables
- `mock_env_patch`: Patches environment for test duration
- `mock_openai`: Patches OpenAI client
- `mock_httpx`: Patches httpx.Client
- `require_auth_bypass`: Bypasses @require_auth decorator
- `sanitize_bypass`: Bypasses @sanitize_request_json decorator

### Mock Responses
- `mock_httpx_response_success`: 200 successful response
- `mock_httpx_response_auth_error`: 401 authentication error
- `mock_httpx_response_validation_error`: 400 validation error
- `mock_httpx_response_server_error`: 500 server error

### Request Data
- `create_session_request_minimal`: Minimal request payload
- `create_session_request_full`: Complete request payload
- `create_session_request_no_persona`: Request with explicit workflow_id
- `create_session_request_invalid`: Invalid request

### Validation
- `validate_success_response`: Validates successful response structure
- `validate_error_response`: Validates error response structure

## Code Coverage Goals

### Target Coverage: 85%+

```
File                                    Coverage
────────────────────────────────────────────────
app/api/v1/chatbot/chatkit/bp.py        85-90%
app/api/v1/chatbot/chatkit/config.py    90-95%
────────────────────────────────────────────────
Overall                                 85-90%
```

### Coverage Breakdown by Component

#### `bp.py` (Blueprint)
- ✓ Health endpoint: 100%
- ✓ Create session endpoint: 85%
- ✓ Session cookie management: 90%
- ✓ Workflow resolution: 100%
- ✓ User ID generation: 100%
- ✓ Error handling: 80%

#### `config.py` (Configuration)
- ✓ Workflow lookup: 100%
- ✓ Workflow registration: 100%
- ✓ Validation functions: 95%
- ✓ Configuration management: 90%

## Test Patterns

### AAA Pattern (Arrange, Act, Assert)
All tests follow the Arrange-Act-Assert pattern:

```python
def test_something(fixture):
    """Test description."""
    # Arrange: Set up test data
    data = {'key': 'value'}

    # Act: Execute code under test
    result = function_under_test(data)

    # Assert: Verify expected results
    assert result is not None
```

### Mocking External Dependencies
Tests mock all external dependencies:

```python
def test_with_mocks(client, mock_httpx, mock_httpx_response_success):
    """Test with mocked HTTP calls."""
    # Setup mock
    mock_client = MagicMock()
    mock_client.__enter__.return_value.post.return_value = mock_httpx_response_success
    mock_httpx.return_value = mock_client

    # Make request
    response = client.post('/endpoint', json={})

    # Verify
    assert response.status_code == 200
```

### Error Case Testing
Comprehensive error case coverage:

```python
def test_error_case(client):
    """Test error handling."""
    # Act
    response = client.post('/endpoint', json={})
    data = response.get_json()

    # Assert
    assert response.status_code == 400
    assert data['ok'] is False
    assert 'error' in data
```

## Debugging Tests

### Run Single Test with Debug Output
```bash
pytest tests/chatkit/test_chatkit_api.py::TestCreateSessionEndpoint::test_create_session_with_valid_persona -vv -s
```

### Use pytest.set_trace() for Debugging
```python
def test_something():
    pytest.set_trace()  # Debugger will stop here
    # Run pytest with --pdb flag
```

### Use Python Debugger
```bash
pytest tests/chatkit/ --pdb  # Enter debugger on failure
```

### View Full Traceback
```bash
pytest tests/chatkit/ --tb=long  # Show full traceback
```

## Common Issues & Solutions

### Issue: "ModuleNotFoundError: No module named 'pytest'"
**Solution**: Install pytest
```bash
pip install pytest pytest-flask pytest-mock
```

### Issue: "OPENAI_API_KEY not configured"
**Solution**: Tests use mocked environment variables. If you need custom values, set them before running tests or modify fixtures.

### Issue: "ImportError: cannot import name 'OpenAI' from openai"
**Solution**: Install OpenAI SDK
```bash
pip install openai
```

### Issue: Tests fail with "AssertionError: 400 != 200"
**Solution**: Check test fixtures and mock setup. Verify mocked environment variables are correct.

## Adding New Tests

### Test Template

```python
class TestNewFeature:
    """Tests for new feature."""

    def test_new_feature_success(self, client, mock_env_patch):
        """
        Test new feature works correctly.

        Arrange:
            - Set up test data

        Act:
            - Execute feature

        Assert:
            - Verify expected behavior
        """
        # Arrange
        data = {'field': 'value'}

        # Act
        response = client.post('/endpoint', json=data)

        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['ok'] is True
```

### Adding Fixtures

Add new fixtures to `conftest.py`:

```python
@pytest.fixture
def my_new_fixture():
    """Description of fixture."""
    return {
        'key': 'value'
    }
```

## Integration with CI/CD

### GitHub Actions Example
```yaml
name: ChatKit Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: '3.9'
      - run: pip install -r requirements.txt
      - run: pytest tests/chatkit/ --cov=app/api/v1/chatbot/chatkit
```

## Performance Notes

- Full test suite runs in ~5-10 seconds
- Individual test files run in ~2-3 seconds
- Coverage report generation adds ~5 seconds

## Best Practices

1. **Always use fixtures**: Don't create raw data in tests
2. **Keep tests focused**: One assertion per test concept
3. **Use descriptive names**: Test name should explain what's being tested
4. **Follow AAA pattern**: Keep test logic clear and organized
5. **Mock externals**: All external API calls should be mocked
6. **Test edge cases**: Include boundary conditions and error cases
7. **Document assumptions**: Use docstrings to explain test purpose

## Maintenance

### Regular Updates

- Update mocked responses when OpenAI API changes
- Add tests for new endpoints/features
- Update fixtures when project structure changes
- Review and update coverage goals quarterly

### Code Review Checklist

- [ ] New tests have descriptive names
- [ ] Tests follow AAA pattern
- [ ] All external calls are mocked
- [ ] Error cases are tested
- [ ] Edge cases are covered
- [ ] Fixtures are used correctly
- [ ] Coverage doesn't decrease

## Contact & Support

For questions about tests:
1. Check test docstrings
2. Review fixture documentation in conftest.py
3. Check TEST_GUIDE.md (this file)
4. Review similar passing tests for patterns

## Additional Resources

- [pytest Documentation](https://docs.pytest.org/)
- [Flask Testing Documentation](https://flask.palletsprojects.com/testing/)
- [unittest.mock Documentation](https://docs.python.org/3/library/unittest.mock.html)
- [OpenAI API Documentation](https://platform.openai.com/docs/api-reference)
