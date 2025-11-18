````markdown
# Business Entities Model Package

## Overview

The **Business Entities** package defines a complete suite of **MongoEngine models** for representing and validating the hierarchical organizational structure of hospitality businesses — from holding companies down to individual employees and work areas.

All models are designed for **production use** within the **registry-driven Flask application**, featuring:
- MongoEngine document and embedded document structures
- Automated schema registration via `models_registry.py`
- Strict ID and relationship validation enforcing business integrity
- Backward-compatible serialization (`to_dict()` / `from_dict()`)
- Compliance with Australian business, payroll, and employment standards

---

## Directory Structure

```text
models/business_entities/
          ├── __init__.py
          ├── base_models.py             # Core embedded types (ContactInfo, NextOfKin, PayRate, SecurityStatus, etc.)
          ├── companies_models.py        # BusinessEntity & BusinessEntityType definitions
          ├── employees_models.py        # Employee & EmployeeCreate with password/security logic
          ├── employment_models.py       # EmploymentDetails, LeaveEntitlements, AccruedEmployment
          ├── locations_models.py        # Address, HeadOffice, VenueLocation embedded documents
          ├── venues_models.py           # Venue model (with location + embedded WorkAreas)
          └── workAreas_models.py        # WorkArea taxonomy and helper utilities
````

Each `_models.py` file registers its exports automatically with
`app/registries/models/models_registry.py` via the `get_registry_exports()` interface.

---

## Core Design Principles

* **Registry Compatibility:**
  Every module exposes `REGISTRY_NAMESPACE` and `get_registry_exports()` to support dynamic model discovery.

* **Embedded Composition:**
  Higher-order models (like `BusinessEntity` or `Employee`) embed logical components (e.g., `HeadOffice`, `PayRate`, `NextOfKin`) for structural consistency.

* **Validation Parity:**
  All original Pydantic field and cross-field constraints have been migrated to MongoEngine’s validation system via `clean()` methods.

* **Index Verification:**
  Each primary model includes an optional `verify_*_indexes()` helper to confirm declared indexes exist in MongoDB (read-only).

---

## Model Hierarchy

```text
BusinessEntity
      ├── HeadOffice
      ├── Venue (List)
            ├── VenueLocation
            ├── WorkArea (List)
            └── Employee (linked via company_id, venue_id, work_area_id)
```

### High-Level Entities

| Layer      | Model                                                                 | Type               | Description                                             |
| ---------- | --------------------------------------------------------------------- | ------------------ | ------------------------------------------------------- |
| Company    | `BusinessEntity`                                                      | `Document`         | Represents an overarching business or hospitality group |
| Venue      | `Venue`                                                               | `Document`         | Represents a physical business location                 |
| Work Area  | `WorkArea`                                                            | `EmbeddedDocument` | Functional sub-area (e.g., Bar, Kitchen, Front Office)  |
| Employee   | `Employee`                                                            | `Document`         | Individual staff member assigned to a work area         |
| Employment | `EmploymentDetails`, `LeaveEntitlements`, `AccruedEmployment`         | `EmbeddedDocument` | Employment contract and leave tracking                  |
| Support    | `HeadOffice`, `ContactInfo`, `PayRate`, `NextOfKin`, `SecurityStatus` | `EmbeddedDocument` | Shared embedded types across entities                   |

---

## Entity Type Classification

`BusinessEntity` automatically determines and validates its **entity type** (`single-venue`, `multi-outlet`, or `multi-venue`) based on venue and location counts.

| Type           | Description                           | Constraints           |
| -------------- | ------------------------------------- | --------------------- |
| `single-venue` | One venue, one location               | Exactly one of each   |
| `multi-outlet` | Multiple venues at one location       | >1 venue, 1 location  |
| `multi-venue`  | Multiple venues at multiple locations | >1 venue, >1 location |

The logic resides in `BusinessEntity._derive_or_update_entity_type()`.

---

## ID Format Conventions

| ID Type      | Format                   | Example                | Description                   |
| ------------ | ------------------------ | ---------------------- | ----------------------------- |
| Company ID   | `CNY-XXXX`               | `CNY-2976`             | Company identifier            |
| Venue ID     | `VEN-XXXX-YY`            | `VEN-2976-30`          | Venue linked to a company     |
| Work Area ID | `WAI-XXXX-YYYY`          | `WAI-2976-3088`        | Functional sub-area           |
| Location ID  | `LOC-XXXX-YY`            | `LOC-2976-01`          | Address/Location reference    |
| Linking ID   | `EMP-XXXX-YYYY-ZZZZZZ`   | `EMP-2976-3088-520242` | Employee unique key           |
| Payroll ID   | `D[A-Z]-ZZZZZZ`          | `DB-520242`            | Work-area prefixed payroll ID |
| Role ID      | `[FOH/BOH]-[A-Z]{3}-XXX` | `FOH-MGT-304`          | Role classification           |

All cross-references are enforced in validation (e.g., payroll prefix vs work area).

---

## Key Models Summary

### `BusinessEntity` (`companies_models.py`)

* Defines company-level data (name, ACN, head office, admin user)
* Manages venue relationships via normalized `ReferenceField(Venue)`
* Auto-derives entity type from venue and location counts
* Exposes `add_venue()`, `to_dict()`, and `from_dict()` helpers

### `Venue` (`venues_models.py`)

* Stores venue identity and manager info
* Embeds `VenueLocation` and a list of `WorkArea` entries
* Validates unique work areas via taxonomy
* Supports `verify_venue_indexes()` for consistency

### `WorkArea` (`workAreas_models.py`)

* Defines embedded structure for venue sub-areas
* Validates against canonical `WORK_AREA_TAXONOMY`
* Provides `resolve_work_area_key()` and `get_area_code()` helpers

### `Employee` (`employees_models.py`)

* Full employee profile with personal, employment, and security data
* Password hashing, history, and rotation policy (`bcrypt`)
* Links via company_id / venue_id / work_area_id
* Derived helper `EmployeeCreate` for onboarding workflows

### `EmploymentDetails`, `LeaveEntitlements`, `AccruedEmployment`

* Embedded components managing pay, leave, and accrual tracking
* Mirror Australian employment data structures

### `HeadOffice`, `VenueLocation`, `Address`

* Structured address blocks with full validation
* `HeadOffice` includes embedded `ContactInfo`

---

## Validation & Compliance Features

* **Cross-Field Validation:** Ensures IDs, names, and prefixes match expected hierarchies.
* **Australian Address Validation:** State and postcode enforcement (4-digit format).
* **ACN Normalization:** Auto-formats to `XXX XXX XXX` and validates digit count.
* **Password Security:** Enforced via policy and history tracking (90-day rotation).
* **Taxonomy Enforcement:** Prevents invalid or duplicate work areas.
* **Index Validation:** Optional read-only index verification against MongoDB.

---

## Registry Integration

Each model module provides:

```python
REGISTRY_NAMESPACE = "models.business_entities"

def get_registry_exports() -> dict:
    return {
        "ModelName": ModelClass,
        ...
    }
```

The `app/registries/models/models_registry.py` file automatically:

* Discovers `_models.py` modules under `models/business_entities/`
* Loads `get_registry_exports()` definitions dynamically
* Registers them with the Flask app context for use throughout the project

---

## Usage Example

```python
from models.business_entities import BusinessEntity, Venue, WorkArea, HeadOffice, ContactInfo, VenueLocation

# Create a company
entity = BusinessEntity(
    company_id="CNY-2976",
    company_name="Melbourne Venue Co",
    director_name="Bruce Wayne",
    ACN="345 352 452",
    admin_user_id="CNY-2976-2492",
    head_office=HeadOffice(
        address="56 City Road",
        suburb="Southbank",
        state="Victoria",
        post_code="3006",
        contact=ContactInfo(
            phone="+61396839999",
            email="info@melbournevenueco.com.au"
        ),
    ),
    venues=[]
)
entity.save()

# Add a venue
venue = Venue.from_dict({
    "venue_id": "VEN-2976-30",
    "venue_name": "Black Jacks Smokehouse",
    "venue_manager_id": "EMP-2976-3087-308720",
    "venue_manager_name": "Norville Rogers",
    "location": {
        "address": "550 Bourke St",
        "suburb": "Melbourne",
        "state": "Victoria",
        "post_code": "3000",
        "location_id": "LOC-2976-01",
        "location_name": "CBD"
    },
    "workareas": [
        {"work_area_name": "Bar", "work_area_id": "WAI-2976-3088"},
        {"work_area_name": "Kitchen", "work_area_id": "WAI-2976-3089"},
    ]
})
entity.add_venue(venue)
entity.save()
```

---

## Backward Compatibility

Legacy compatibility layers (previously handled via Pydantic) have been refactored into:

* `.from_dict()` and `.to_dict()` methods on every model
* Migration-friendly normalization inside model constructors
* Taxonomy and validation layers for data imported from old systems

---

## Dependencies

| Library              | Purpose                                    |
| -------------------- | ------------------------------------------ |
| **mongoengine**      | ODM for MongoDB integration                |
| **bson**             | ObjectId support and BSON serialization    |
| **bcrypt**           | Password hashing and policy enforcement    |
| **datetime**         | Timestamps and temporal validation         |
| **Flask**            | Integration via registries and app factory |
| **Redis (optional)** | For caching or async task integration      |

---

## Notes

* All modules are **auto-registered** via the `models_registry` loader.
* Each class is **individually importable** under `models.business_entities`.
* Validation errors raise **`mongoengine.ValidationError`**, ensuring predictable behavior for API responses.
* Once stable, `meta.strict=True` can be applied across all embedded documents.

---

**Maintainer:** TechCorp Systems
**Last Updated:** October 2025
**Status:** ✅ Production Ready

```
```
