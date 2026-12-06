You are Agent A on the SkyConnect project. Read AGENTS.md and the `GET /audit` row of the route table in PROJECT_PLAN.md first.

Task: add filters to the read-only audit log page (`GET /audit/`, roles scheduler and dispatcher, already exists).

Edit ONLY these files: app/audit/api.py, app/audit/routes.py, app/templates/audit.html, and create tests/test_audit.py. Do not create or modify any other file. Do not run git commands. Another agent is writing tests/test_crew_restart.py at the same time; do not touch it. Konner (the owner) is editing run.sh and .github/ at the same time.

Requirements:
- Filters come from the query string: `type` (an event type), `entity` (e.g. `crew_assignment`, `flight`, `booking`, `user`) and `entity_id` (a positive whole number). Any combination; none means "all".
- `type` must be one of `app.events.EVENT_TYPES`. `entity` must be one of the entity names that already appear in event_history (look them up; don't hard-code a list). `entity_id` must be a positive integer no larger than SQLite's maximum (2**63 - 1). Any invalid value returns 400 with the page showing a friendly message and no results. Never a stack trace.
- Every SQL query is parameterized. Do NOT build SQL with f-strings, `%` or string concatenation, including for optional filters: use one fixed query with `(? IS NULL OR type = ?)`-style conditions.
- Keep newest first and a limit (default 50). Show how many events matched the filters, and say when the results are limited to the newest 50.
- audit.html: add a GET form above the table with a select for event type (all types, sorted), a select for entity (from event_history), a number input for entity ID, a Filter button and a "Clear filters" link. Keep the existing columns and the note that rows are never changed or deleted. The form keeps the current filter values selected. It's a GET form, so no CSRF token is needed.
- `recent_events()` must keep working for any existing callers with no arguments.
- Keep `@require_role("scheduler", "dispatcher")`. event_history is insert-only: add no writes.

Tests (tests/test_audit.py, pytest): build events through the app's real paths where practical (e.g. seed with `app.seed.seed_data` inside `events.transaction()`, then use `app.crew.assignments.propose` / `override` and `app.dispatch.api.record_delay` inside an app context, or publish events with `events.publish` inside `events.transaction()`). Sign in through the real login form with its CSRF token (see the helpers at the top of tests/test_crew.py; copy them, don't import from other test files). Cover: each filter alone, filters combined, no filters (newest first), the limit message, invalid type / entity / entity_id each giving 400 with no results, a passenger getting 403, a signed-out user redirected to /login, and that POST to /audit/ is not allowed (405). Map test names to T-IDs where they apply (T6 for authorization, T4 for invalid input).

When done, run `.venv/Scripts/python -m pytest -q` (the whole suite must pass; it currently has 130 tests) and finish with a short summary: what you changed, the test count, and any ambiguity you resolved.
