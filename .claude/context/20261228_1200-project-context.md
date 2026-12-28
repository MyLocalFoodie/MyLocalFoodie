# Project context, 28 December 2026

- **Status:** feature build largely complete on `main` at `9c38292`; not ready for production.
- **Tests:** 1,137 pass. Run them by file in parallel, without `.env`.
- **Done since session 013:** PRs #56 to #85: onboarding saves, rosters, payslips, notes, job descriptions, profiles, Google panels, Maestro rebuild with access and budgets, dark mode, password rules.
- **Decisions in force:** Anthropic first and OpenAI as backup for Maestro; MongoDB Atlas search with Voyage for the library; Bedrock is not to be extended.
- **Blocking production:** keys in git, no CI, no rate limiting, no deployment.
- **Findings and next steps:** `.claude/assessments/2026-12-28_12-00-assessment.md`
- **Past gotcha (Empirical memory):** a unique index on `allergen_name` failed on null values. Check for nulls and duplicates before adding unique indexes.
- **Recipe lists (owner's decision, 28 Dec):** rules are in `app/services/recipes/recipes_services.py`.
