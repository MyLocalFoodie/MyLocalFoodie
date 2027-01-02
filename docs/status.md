# MyLocalFoodie verification register

The [route inventory](routes.md) lists the 248 method and path combinations registered in testing. The registry check builds the app twice and compares routes, blueprints, models, services and configuration keys. Its baseline is 42 blueprints, 2 registered models, 29 service modules and 16 configuration entries. Model registration covers Event and Tag. Other documents are imported directly.

## Local results

The Python 3.12.14 run against local MongoDB 8.0.12 passed 1,227 tests in 148 seconds. No tests were skipped. The two deprecation warnings came from python-dateutil and the payroll package import. Backend statement coverage reached 52.77%. The nine individually checked modules ranged from 93.18% to 100%.

The production-only dependency set passed the Gunicorn smoke test. One warm local check measured 13.8 ms for liveness, 6.8 ms for readiness and 46.2 ms for the sign-in page. These single requests provide a functional check only. The hosted CI workflow and Render rollout remain unverified.

## How to interpret the results

Verified applies only to the checks in the evidence column. Incomplete means some paths remain untested. Blocked means the check needs an external service, a decision or approved test data. The inventory proves registration only. Treat any operation without a named test as unverified.

| Workflow | Status | Evidence and next check |
| --- | --- | --- |
| Startup and health | Verified locally | Production-only install, factory import, HSTS, healthy and unavailable database probes. Run the same checks in staging. |
| Sign-in and lockout | Verified locally | Authentication, inactive staff, rolling lockout and password policy tests. Browser checks at 1280×900 and 390×844 exercise form validation and password visibility. A mobile session opens Settings → Security, changes its password and recovers with the single-use code. |
| Roles and tenant boundaries | Incomplete | Auth decorators, calendar, payroll, role aggregation and Maestro tests. Extend the two-company matrix to every protected endpoint. |
| Company and employee onboarding | Verified locally | Registration, first sign-in, duplicate and invalid input, retry and initial balance tests. |
| Profiles, staff and jobs | Incomplete | Profile and job service tests, staff sign-in and navigation checks. Exercise directory edits and visibility in two authenticated browsers. |
| Payroll, rostering and timesheets | Verified locally | Tax samples, exact amounts, leave, payslips and their format, cancellation, permissions, shift and timesheet tests. Confirm new policy years with approved payroll examples. |
| Calendar and invitations | Verified locally | Calendar types, ownership, event edits, soft deletion, company boundaries and invitation transitions. Test DST boundaries and simultaneous edits next. |
| Products, tags and allergens | Verified locally | Imports, reference data, query validation, case folding, result limits, API and page tests. |
| Recipes and costing | Incomplete | Save, search, costing, detail and generator contracts. Exercise a complete authenticated create, reprice and reload journey in a browser. |
| Notes and resources | Incomplete | Notes tests, static asset checks, resource navigation and search. Review fallback pages for missing business content. |
| Maestro and ChatKit | Incomplete | Offline streaming, provider adapter, chat ownership, library and access tests. Real provider responses and quotas remain unverified. |
| Legacy chatbot | Blocked | The optional OpenAI core references flask_limiter and responses_secure references app.utils.chatbot.security. Neither is available. Check consumers and authorisation requirements before restoring or retiring those paths. Never substitute a pass-through sanitiser. |
| Google OAuth, Redis, LangCache, storage, embeddings and AI providers | Blocked | Run controlled staging checks with scoped credentials, approved synthetic data and cost limits. Verify timeouts, degraded operation and retries for each enabled integration. |
| Administrative scripts | Incomplete | Product and reference loaders have local tests. Validate role import, index creation, PDF output and ingestion on disposable data. No recurring application worker was identified in the checkout. Check the hosting configuration for scheduled jobs. |
| Hosted deployment | Blocked | Render reported build_failed on main and still used app:app at the last check. Follow the README deployment section after publishing the reviewed commit. |
| Operational recovery | Incomplete | Local probes and sign-in timing are smoke checks. Measure p95 latency, worker memory and errors under representative staging load. Restore a sanitised backup to a disposable database and rehearse rollback before production sign-off. |

## Release checklist

1. Rotate any secrets that were ever stored in tracked .env versions. Check dependent integrations and invalidate affected sessions. Untracking the file leaves earlier revisions in Git history.
2. Review the [configuration inventory](configuration.md). Confirm the deployment branch, managed database, database name and signing keys. Keep all production credentials in the hosting environment.
3. Run the quality workflow on the exact candidate commit. Require passing registry, test, build and browser checks. The initial coverage floor is 50% overall and 90% for each of nine critical modules. Raise the overall floor towards 80% as untested modules gain meaningful tests.
4. Verify the Render build, start command and readiness path. Record the healthy commit, test account journeys and rollback result before marking the release verified.
5. Keep the register current. For each defect, add a failing regression case first, then record its passing result. Record skipped checks separately.

## Remaining engineering work

Prioritise authenticated end-to-end tests, untested business rules and production configuration before adding features. Review direct dependency versions in small groups. Keep the existing Python release until a clean install, suite and production smoke test pass on a newer release. The registry deliberately discovers modules ending in _service.py and _services.py. Ingestion scripts must be invoked explicitly.
