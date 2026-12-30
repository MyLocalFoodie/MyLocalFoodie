# MyLocalFoodie development

Use the existing checkout in each isolated cloud task. Keep changes focused on a single business behaviour. Preserve public endpoints and data formats unless a change is explicitly requested.

- Read README.md for setup and docs/status.md for verification gaps.
- Keep secrets and business data outside Git. Use a dedicated local MongoDB on port 27017 for tests. Never load production credentials into fixtures.
- Reuse tests/support for auth, database, Maestro and payroll fixtures. Start a defect fix with a regression case. Include unrelated-company access checks for scoped records.
- Keep request handling in blueprints and business rules in services. Prefer one implementation and small compatibility imports over copies.
- Run targeted tests, then the documented quality checks. Update docs/routes.md with the registry command when routes intentionally change. Check the diff for removed routes.
- Compile CSS into a temporary file unless changing the shipped stylesheet. Report skipped checks, live dependencies and remaining deployment steps.
