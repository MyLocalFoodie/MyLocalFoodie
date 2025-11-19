# Project Context - MyLocalFoodie Calendar Feature

**Version:** 2.0.0-alpha
**Last Updated:** 2025-11-19 06:59
**Branch:** claude/calendar-feature-assessment-0128hDadEKKEXeWui2zzSUJw
**Production Readiness:** ❌ NOT READY (40% complete)

---

## Project Overview

**Project Name:** MyLocalFoodie
**Feature:** Calendar Management System with Multi-Tenant RBAC
**Technology Stack:**
- Backend: Python 3.x, Flask, MongoEngine
- Frontend: Vanilla JavaScript, Tailwind CSS
- Database: MongoDB
- Testing: pytest, mongomock

**Purpose:** Enterprise calendar system supporting company, venue, work area, and user calendars with comprehensive permission system preventing cross-company data leakage.

---

## Current Development Position

### Feature Completion: 40%

**Completed Components:**
- ✅ Data models (Calendar, CalendarEvent, Invitation)
- ✅ RBAC authorization policy
- ✅ Service layer partial implementation
- ✅ API blueprint structure
- ✅ Frontend UI components
- ✅ Documentation (excellent quality)
- ✅ Services registry integration

**In Progress:**
- ⚠️ Service method implementations (60% missing)
- ⚠️ Frontend API integration (0% implemented)
- ⚠️ Test suite (15-20% coverage)

**Not Started:**
- ❌ CSRF protection
- ❌ Input validation
- ❌ Performance optimization
- ❌ Error handling standardization

---

## Critical Issues Identified

### BLOCKERS (Prevent Application Start):
1. **Broken Import Paths** - `app.services.calendar_services` doesn't exist
2. **Missing Classes** - `CalendarEventService` never defined
3. **Missing Exceptions** - 4 custom exceptions imported but not defined
4. **Service Method Gaps** - 11 methods called but not implemented

### CRITICAL (Security & Data):
5. **NoSQL Injection** - User context not sanitized (CVSS 9.1)
6. **Missing CSRF** - All state-changing endpoints vulnerable
7. **No Unique Constraints** - Calendar/Invitation duplicates possible
8. **No Temporal Validation** - Events can end before they start

### HIGH (Functionality):
9. **No Frontend Integration** - Events not saved (console.log only)
10. **Broken Test Imports** - Test suite cannot run
11. **Empty Test Files** - 2 of 4 test files are empty

---

## Architecture & Design Decisions

### Multi-Tenant RBAC System (Production-Grade)

**Calendar Types:**
- `company`: Visible to all employees, writable by executives/senior managers
- `venue`: Visible to venue employees, writable by venue executives/managers
- `work_area`: Visible to work area employees, writable by area executives/managers
- `user`: Personal calendars with invitation system

**Role Prefix System:**
```
ADM-EXE-* → Company-level executives (read/write all)
ADM-SRM-* → Senior managers (read/write company)
LOC-XXX-EXE-* → Venue executives (read/write venue)
LOC-XXX-MGT-* → Venue managers (read/write work area)
All others → Read-only (except own user calendars)
```

**Cross-Company Isolation:**
- Zero data leakage between companies (enforced in every query)
- All authorization checks verify `company_id` match
- Comprehensive test coverage for isolation

### Soft Delete Implementation

**Design Decision:** Soft deletes with audit trail
- `deleted` boolean flag
- `deleted_at` timestamp
- `deleted_by_payroll_id` audit field
- Events remain queryable for audit purposes
- **Issue:** Not filtered by default (requires manual filtering)

### Invitation State Machine

**States:** NEW → SENT → ACCEPTED/DECLINED/CANCELLED

**Validation:**
- Only valid transitions allowed
- Terminal state (CANCELLED) prevents further changes
- Timestamps recorded for each state
- Audit logging on all transitions

**Issue:** Guest validation commented out (line 421 in calendar_services.py)

### Services Registry Pattern

**Compliance:** Feature follows services registry specification
- `SERVICE_NAMESPACE = "calendar"`
- `SERVICE_EXPORTS` defined for auto-discovery
- Naming convention: `*_services.py`

---

## Technical Debt

### Immediate (P0):
- Import path corrections
- Missing service method implementations
- Exception class definitions
- Test import fixes

### Short-Term (P1):
- CSRF protection implementation
- NoSQL injection prevention
- Frontend API integration
- Database constraints (unique indexes)
- Test coverage (need 175+ tests)

### Long-Term (P2):
- Code duplication reduction (18% → <5%)
- Type hints (15% → 90%+)
- Method refactoring (complexity 8 → <5)
- Performance optimization

---

## Known Issues & Limitations

### Data Model Limitations:
1. String-based references (no referential integrity)
2. Conflicting boolean flags (`is_public` AND `is_private`)
3. Optional owner_payroll_id (should be required for user calendars)
4. Strict mode disabled (allows arbitrary fields)

### Service Layer Limitations:
1. Calendar CRUD not implemented
2. Event get_by_id not implemented
3. Invitation workflow incomplete
4. Authorization checks duplicated 3 times

### Frontend Limitations:
1. No API integration (all TODOs)
2. Logic error in date picker (line 179)
3. Modal API mismatch
4. Poor accessibility (no ARIA, no keyboard nav)
5. Hardcoded calendar days (1-28, not actual dates)

### Test Limitations:
1. Only 15-20% coverage
2. No integration tests
3. No error handling tests
4. 2 empty test files
5. Broken import in test_calendar_permissions.py

---

## Security Posture

### Strengths:
- ✅ Comprehensive RBAC with role prefixes
- ✅ Cross-company isolation enforced
- ✅ Audit trails on all changes
- ✅ MongoDB sanitization decorator
- ✅ Server-side authorization

### Vulnerabilities:
- 🔴 NoSQL injection via user context (CVSS 9.1)
- 🔴 Missing CSRF protection (CVSS 8.1)
- 🟠 JWT tokens in query strings (CVSS 6.5)
- 🟡 No rate limiting
- 🟡 Information disclosure via error messages

### Compliance Status:
- OWASP A01 (Access Control): ⚠️ Partial (RBAC good, CSRF missing)
- OWASP A03 (Injection): 🔴 Vulnerable (NoSQL injection)
- OWASP A07 (Auth Failures): 🟡 Issues (token in query strings)

---

## Performance Considerations

### Database Indexing:
- ✅ Comprehensive indexes defined
- ⚠️ Redundant indexes present (calendar_type)
- ❌ Deleted field not in compound indexes
- ⚠️ Multi-key index on guests array (expensive)

### Query Optimization Needed:
1. Add `deleted` to all time-based indexes
2. Remove redundant single-field indexes
3. Implement custom QuerySet for soft delete filtering
4. Consider separate EventGuest collection for large guest lists

### Potential Bottlenecks:
- No date range limits (can query years of data)
- No pagination on list endpoints
- Guests array can grow unbounded
- No query result caching

---

## Development Dependencies

### Python Packages (Inferred):
```
Flask>=2.0
mongoengine>=0.24
pytest>=7.0
mongomock>=4.0
```

### Frontend Dependencies:
- Tailwind CSS (via CDN or build)
- No JavaScript frameworks (vanilla JS)

### Development Tools:
- pytest for testing
- mongomock for test isolation

---

## Next Session Priorities

### Must Complete Before Deployment:
1. **Fix import errors** (2 hours) - BLOCKER
2. **Implement missing service methods** (8 hours) - BLOCKER
3. **Add exception classes** (1 hour) - BLOCKER
4. **Fix frontend API integration** (8 hours) - BLOCKER
5. **Fix test imports** (0.5 hours) - BLOCKER

### Security Fixes (Week 1):
6. Implement CSRF protection (4 hours)
7. Sanitize user context for NoSQL injection (4 hours)
8. Remove query string token support (2 hours)
9. Add date range validation (2 hours)

### Data Integrity (Week 1):
10. Add unique constraints (3 hours)
11. Implement temporal validation (2 hours)
12. Fix soft delete filtering (4 hours)

---

## Testing Strategy

### Current Coverage: 15-20%

### Required Tests (~175 total):
- **test_services.py**: ~60 tests (create, update, delete, list operations)
- **test_access_policy.py**: ~25 tests (direct RBAC tests)
- **test_models.py expansion**: ~30 tests (validation, edge cases)
- **Integration tests**: ~20 tests (end-to-end workflows)
- **Error handling tests**: ~25 tests (all exception paths)
- **Edge case tests**: ~15 tests (boundaries, nulls, concurrent)

### Test Execution Status:
- ✅ test_models.py: Can run
- ❌ test_calendar_permissions.py: Broken import
- ❌ test_services.py: Empty
- ❌ test_access_policy.py: Empty

---

## Documentation Quality

### Excellent:
- ✅ README.md in calendar feature directory
- ✅ CALENDAR_ARCHITECTURE.md with detailed design
- ✅ Service-level README files
- ✅ Inline code documentation (docstrings)
- ✅ Usage examples

### Gaps:
- ❌ No API documentation (OpenAPI/Swagger)
- ❌ No deployment guide
- ❌ No troubleshooting for production
- ⚠️ Migration strategy not documented

---

## Production Readiness Checklist

### Functional:
- [ ] Application starts without errors
- [ ] All API endpoints functional
- [ ] Frontend saves events successfully
- [ ] Events persist across sessions

### Secure:
- [ ] CSRF protection implemented
- [ ] NoSQL injection prevented
- [ ] No HIGH or CRITICAL vulnerabilities
- [ ] Rate limiting active

### Reliable:
- [ ] 90%+ test coverage
- [ ] All critical paths tested
- [ ] Integration tests pass
- [ ] No data integrity issues

### Maintainable:
- [ ] <5% code duplication
- [ ] 90%+ type hint coverage
- [ ] Complexity under control
- [ ] Documentation complete

### Performant:
- [ ] All queries optimized
- [ ] Response times <500ms p95
- [ ] Date range limits enforced
- [ ] Pagination implemented

**Current Status:** 0/20 criteria met

---

## Deployment Requirements

### Before Staging:
1. Complete Phase 1 (P0 fixes) - 18 hours
2. Complete Phase 2 (Security) - 16 hours
3. Complete Phase 3 (Frontend) - 16 hours
4. Minimum 60% test coverage

### Before Production:
1. Complete Phase 4 (Testing) - 48 hours
2. Complete Phase 5 (Code Quality) - 24 hours
3. 90%+ test coverage
4. Security audit passed
5. Performance testing completed

**Estimated Time to Production:** 5 weeks (162 hours)

---

## Git Status

**Current Branch:** `claude/calendar-feature-assessment-0128hDadEKKEXeWui2zzSUJw`

**Recent Commits:**
```
0fdc302 fix: add proper CSP integration to modal_overlay_base.html
6fe5e38 # ADD services registry feature, refactored calendar services for compliance
b3d5e54 fix: add proper CSP integration to modal_overlay_base.html
38c3a7f Add files via upload
9a1223d docs: update all calendar README files to production-grade standards
```

**Working Tree:** Clean

---

## Contact & Resources

**Assessment Completed:** 2025-11-19
**Assessment Report:** `.claude/assessments/2025-11-19_calendar-feature-comprehensive-assessment.md`
**Session Context:** `.claude/context/sessions/in-progress/2025-11-19_06-59_session-001-session-context.md`

---

**Status:** ✅ Assessment Complete | ❌ NOT PRODUCTION READY | 📊 40% Complete
