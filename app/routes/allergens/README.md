# Allergens Routes

## Overview

The Allergens Routes module provides API endpoints for searching and retrieving allergen information from the MyLocalFoodie database. This module enables users to search for allergens by ingredient name, severity level, and symptoms.

## Purpose

This route module handles:
- Allergen data retrieval from MongoDB
- Advanced search and filtering capabilities
- RESTful API responses for allergen information
- Support for frontend allergen management interfaces

## Directory Structure

```
app/routes/allergens/
├── allergen_routes.py       # Allergen API route definitions
└── README.md               # This file
```

## API Endpoints

### GET `/api/allergens`

Fetch allergens from the database with optional search and filter parameters.

**Authentication**: None (Public endpoint)

**Query Parameters**:
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `search_query` | string | No | Search string to match allergen ingredient names (case-insensitive) |
| `severity` | string | No | Filter by exact severity level |
| `symptom` | string | No | Filter by symptom description (case-insensitive) |

**Response Format**: `application/json`

**Response Schema**:
```json
[
  {
    "_id": "507f1f77bcf86cd799439011",
    "ingredient": "Peanuts",
    "severity": "severe",
    "symptoms": "Anaphylaxis, swelling, difficulty breathing",
    "img_url": "https://example.com/peanuts.jpg"
  }
]
```

**Success Response**:
- **Code**: 200 OK
- **Content**: Array of allergen objects

**Response Fields**:
| Field | Type | Description |
|-------|------|-------------|
| `_id` | string | MongoDB ObjectId converted to string |
| `ingredient` | string | Name of the allergenic ingredient |
| `severity` | string | Severity level (e.g., "mild", "moderate", "severe") |
| `symptoms` | string | Description of allergic symptoms |
| `img_url` | string | URL to allergen image (defaults to placeholder if missing) |

### Example Requests

#### 1. Get All Allergens
```bash
GET /api/allergens
```

**Response**:
```json
[
  {
    "_id": "507f1f77bcf86cd799439011",
    "ingredient": "Peanuts",
    "severity": "severe",
    "symptoms": "Anaphylaxis, swelling",
    "img_url": "https://via.placeholder.com/100"
  },
  {
    "_id": "507f1f77bcf86cd799439012",
    "ingredient": "Shellfish",
    "severity": "severe",
    "symptoms": "Hives, difficulty breathing",
    "img_url": "https://via.placeholder.com/100"
  }
]
```

#### 2. Search by Ingredient Name
```bash
GET /api/allergens?search_query=peanut
```

**Response**:
```json
[
  {
    "_id": "507f1f77bcf86cd799439011",
    "ingredient": "Peanuts",
    "severity": "severe",
    "symptoms": "Anaphylaxis, swelling",
    "img_url": "https://via.placeholder.com/100"
  }
]
```

#### 3. Filter by Severity
```bash
GET /api/allergens?severity=severe
```

**Response**:
```json
[
  {
    "_id": "507f1f77bcf86cd799439011",
    "ingredient": "Peanuts",
    "severity": "severe",
    "symptoms": "Anaphylaxis, swelling",
    "img_url": "https://via.placeholder.com/100"
  },
  {
    "_id": "507f1f77bcf86cd799439012",
    "ingredient": "Shellfish",
    "severity": "severe",
    "symptoms": "Hives, difficulty breathing",
    "img_url": "https://via.placeholder.com/100"
  }
]
```

#### 4. Filter by Symptom
```bash
GET /api/allergens?symptom=breathing
```

**Response**:
```json
[
  {
    "_id": "507f1f77bcf86cd799439012",
    "ingredient": "Shellfish",
    "severity": "severe",
    "symptoms": "Hives, difficulty breathing",
    "img_url": "https://via.placeholder.com/100"
  }
]
```

#### 5. Combined Filters
```bash
GET /api/allergens?search_query=nut&severity=severe&symptom=swelling
```

**Response**:
```json
[
  {
    "_id": "507f1f77bcf86cd799439011",
    "ingredient": "Peanuts",
    "severity": "severe",
    "symptoms": "Anaphylaxis, swelling",
    "img_url": "https://via.placeholder.com/100"
  }
]
```

## Blueprint Configuration

**Blueprint Name**: `allergens`

**Module**: `allergen_routes`

**Registration**:
```python
from flask import Blueprint

allergens = Blueprint('allergens', __name__)
```

## Key Components

### Route Handler: `get_allergens()`

**Location**: `allergen_routes.py`

**Functionality**:
1. Extracts query parameters from request
2. Builds MongoDB query filters based on parameters
3. Executes database query
4. Formats and returns JSON response

**Query Building Logic**:
```python
query_filters = []

# Search by ingredient (case-insensitive regex)
if search_query:
    query_filters.append({
        "ingredient": {"$regex": ".*" + search_query + ".*", "$options": "i"}
    })

# Filter by exact severity
if severity_filter:
    query_filters.append({
        "severity": severity_filter
    })

# Filter by symptoms (case-insensitive regex)
if symptom_filter:
    query_filters.append({
        "symptoms": {"$regex": ".*" + symptom_filter + ".*", "$options": "i"}
    })

# Combine filters with AND logic
if query_filters:
    allergens = allergens_collection.find({"$and": query_filters})
else:
    allergens = allergens_collection.find()
```

## Database Integration

### Collection: `allergens`

**Database Access**:
```python
db = get_db()
allergens_collection = db.allergens
```

**Expected Schema**:
```javascript
{
  "_id": ObjectId,
  "ingredient": String,       // Required: Name of allergen
  "severity": String,          // Optional: Severity level
  "symptoms": String,          // Optional: Symptom description
  "img_url": String           // Optional: Image URL (defaults to placeholder)
}
```

### Database Query Operators Used

| Operator | Purpose |
|----------|---------|
| `$regex` | Pattern matching for ingredient and symptom searches |
| `$options: "i"` | Case-insensitive regex matching |
| `$and` | Combines multiple filter conditions |

## Dependencies

### Internal Dependencies
- `models.get_db`: Database connection provider
- `bson.objectid.ObjectId`: MongoDB ObjectId handling

### External Dependencies
- **Flask**: Web framework
  - `Blueprint`: Route organization
  - `request`: Query parameter access
  - `jsonify`: JSON response formatting

## Usage Examples

### Frontend Integration (JavaScript)

```javascript
// Fetch all allergens
async function getAllAllergens() {
  const response = await fetch('/api/allergens');
  const allergens = await response.json();
  return allergens;
}

// Search for specific allergen
async function searchAllergen(searchTerm) {
  const response = await fetch(`/api/allergens?search_query=${encodeURIComponent(searchTerm)}`);
  const allergens = await response.json();
  return allergens;
}

// Filter by severity
async function getSevereAllergens() {
  const response = await fetch('/api/allergens?severity=severe');
  const allergens = await response.json();
  return allergens;
}

// Combined search
async function advancedSearch(ingredient, severity, symptom) {
  const params = new URLSearchParams();
  if (ingredient) params.append('search_query', ingredient);
  if (severity) params.append('severity', severity);
  if (symptom) params.append('symptom', symptom);

  const response = await fetch(`/api/allergens?${params}`);
  const allergens = await response.json();
  return allergens;
}
```

### Python Client Example

```python
import requests

# Get all allergens
response = requests.get('http://localhost:5000/api/allergens')
allergens = response.json()

# Search for peanuts
response = requests.get('http://localhost:5000/api/allergens',
                       params={'search_query': 'peanut'})
peanut_allergens = response.json()

# Filter by severity
response = requests.get('http://localhost:5000/api/allergens',
                       params={'severity': 'severe'})
severe_allergens = response.json()

# Combined filters
response = requests.get('http://localhost:5000/api/allergens',
                       params={
                           'search_query': 'nut',
                           'severity': 'severe',
                           'symptom': 'breathing'
                       })
filtered_allergens = response.json()
```

## Response Processing

### ObjectId to String Conversion

MongoDB `ObjectId` values are automatically converted to strings for JSON compatibility:

```python
allergen['_id'] = str(allergen['_id'])
```

### Default Image Handling

If an allergen doesn't have an `img_url` field, a placeholder is provided:

```python
allergen['img_url'] = allergen.get('img_url', 'https://via.placeholder.com/100')
```

## Performance Considerations

### Indexing Recommendations

For optimal query performance, create these MongoDB indexes:

```javascript
// Ingredient search index
db.allergens.createIndex({ "ingredient": 1 })

// Severity filter index
db.allergens.createIndex({ "severity": 1 })

// Symptoms search index (text index for better performance)
db.allergens.createIndex({ "symptoms": "text" })

// Compound index for common query patterns
db.allergens.createIndex({ "severity": 1, "ingredient": 1 })
```

### Query Optimization

1. **Regex Performance**: Consider using MongoDB text indexes for large datasets
2. **Limit Results**: For production, consider adding pagination
3. **Caching**: Cache frequently accessed allergen lists

### Suggested Pagination Implementation

```python
@allergens.route('/api/allergens', methods=['GET'])
def get_allergens():
    # ... existing parameter extraction ...

    # Add pagination parameters
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 50))
    skip = (page - 1) * per_page

    # Execute query with pagination
    allergens = allergens_collection.find(query).skip(skip).limit(per_page)

    # ... rest of implementation ...
```

## Error Handling

### Current Implementation

The current implementation does not include explicit error handling. Recommended additions:

```python
@allergens.route('/api/allergens', methods=['GET'])
def get_allergens():
    try:
        # ... existing implementation ...
        return jsonify(allergens_list)

    except Exception as e:
        logger.error(f"Error fetching allergens: {e}")
        return jsonify({
            "error": "Failed to fetch allergens",
            "message": str(e)
        }), 500
```

## Security Considerations

### Input Validation

**Current State**: No input sanitization is implemented.

**Recommendations**:
1. Sanitize query parameters to prevent NoSQL injection
2. Limit query string length
3. Validate severity values against whitelist

**Example Implementation**:
```python
# Whitelist for severity values
ALLOWED_SEVERITIES = ['mild', 'moderate', 'severe']

@allergens.route('/api/allergens', methods=['GET'])
def get_allergens():
    severity_filter = request.args.get('severity', '')

    # Validate severity
    if severity_filter and severity_filter not in ALLOWED_SEVERITIES:
        return jsonify({"error": "Invalid severity value"}), 400

    # Sanitize search query (limit length, remove special chars)
    search_query = request.args.get('search_query', '')
    if len(search_query) > 100:
        return jsonify({"error": "Search query too long"}), 400
```

### NoSQL Injection Prevention

Consider using parameterized queries and input validation:

```python
import re

def sanitize_regex_input(user_input):
    # Escape special regex characters
    return re.escape(user_input)

# In route handler
search_query = sanitize_regex_input(request.args.get('search_query', ''))
```

## Testing

### Unit Test Example

```python
import unittest
from flask import Flask
from app.routes.allergens.allergen_routes import allergens

class TestAllergenRoutes(unittest.TestCase):

    def setUp(self):
        self.app = Flask(__name__)
        self.app.register_blueprint(allergens)
        self.client = self.app.test_client()

    def test_get_all_allergens(self):
        response = self.client.get('/api/allergens')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(isinstance(response.json, list))

    def test_search_by_ingredient(self):
        response = self.client.get('/api/allergens?search_query=peanut')
        self.assertEqual(response.status_code, 200)
        data = response.json
        # Verify all results contain 'peanut'
        for allergen in data:
            self.assertIn('peanut', allergen['ingredient'].lower())

    def test_filter_by_severity(self):
        response = self.client.get('/api/allergens?severity=severe')
        self.assertEqual(response.status_code, 200)
        data = response.json
        # Verify all results have severity 'severe'
        for allergen in data:
            self.assertEqual(allergen['severity'], 'severe')
```

### Integration Test Example

```python
import pytest
from unittest.mock import patch, MagicMock

def test_get_allergens_with_filters():
    with patch('app.routes.allergens.allergen_routes.get_db') as mock_db:
        # Mock database response
        mock_collection = MagicMock()
        mock_collection.find.return_value = [
            {
                '_id': '123',
                'ingredient': 'Peanuts',
                'severity': 'severe',
                'symptoms': 'Anaphylaxis'
            }
        ]
        mock_db.return_value.allergens = mock_collection

        # Test route
        response = client.get('/api/allergens?severity=severe')
        assert response.status_code == 200
        assert len(response.json) > 0
```

## Configuration Requirements

### Flask Application Setup

```python
from flask import Flask
from app.routes.allergens.allergen_routes import allergens

app = Flask(__name__)
app.register_blueprint(allergens)
```

### Database Configuration

Ensure MongoDB is configured in your application:

```python
# config.py
MONGODB_URI = "mongodb://localhost:27017/"
MONGODB_DB = "mylocalfoodie"
```

## Best Practices

### 1. Use Query Parameters Properly
```python
# Good: Check for parameter existence
search_query = request.args.get('search_query', '')

# Bad: Assume parameter exists
search_query = request.args['search_query']  # KeyError if missing
```

### 2. Convert ObjectId for JSON
```python
# Always convert ObjectId to string
allergen['_id'] = str(allergen['_id'])
```

### 3. Provide Default Values
```python
# Ensure img_url always has a value
allergen['img_url'] = allergen.get('img_url', 'https://via.placeholder.com/100')
```

### 4. Validate Input
```python
# Sanitize and validate user input
if search_query and len(search_query) > 100:
    return jsonify({"error": "Query too long"}), 400
```

## Future Enhancements

### Recommended Improvements

1. **Pagination Support**:
   ```python
   ?page=1&per_page=20
   ```

2. **Sorting Options**:
   ```python
   ?sort_by=ingredient&order=asc
   ```

3. **Advanced Filtering**:
   - Multiple severity levels
   - Exclude certain allergens
   - Date-based filtering (if tracking when allergen was added)

4. **Response Metadata**:
   ```json
   {
     "data": [...],
     "total": 150,
     "page": 1,
     "per_page": 20
   }
   ```

5. **Error Handling**:
   - Comprehensive try-catch blocks
   - Detailed error responses
   - Logging for debugging

6. **Caching**:
   - Implement Redis caching for frequently accessed allergens
   - Cache invalidation on data updates

7. **Rate Limiting**:
   - Prevent API abuse
   - Implement per-IP rate limits

8. **Documentation**:
   - OpenAPI/Swagger documentation
   - Interactive API explorer

## Troubleshooting

### Common Issues

1. **Empty Results**:
   - Check database connection
   - Verify collection name matches (`allergens`)
   - Ensure data exists in collection

2. **ObjectId Serialization Errors**:
   - Ensure `_id` is converted to string before JSON response

3. **Case Sensitivity Issues**:
   - Verify `$options: "i"` is used for regex queries

4. **Filter Not Working**:
   - Check parameter names match exactly
   - Verify MongoDB field names match query

## Related Documentation

- MongoDB Query Operators: https://docs.mongodb.com/manual/reference/operator/query/
- Flask Request Documentation: https://flask.palletsprojects.com/en/2.0.x/api/#flask.Request
- Flask Blueprint Documentation: https://flask.palletsprojects.com/en/2.0.x/blueprints/

## Version History

- **v1.0**: Initial implementation with search and filter capabilities

## Support

For issues or questions:
- Check database connection and collection schema
- Verify MongoDB indexes are created
- Review application logs for error messages
- Test queries directly in MongoDB shell to isolate issues
