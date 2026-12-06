You are Agent A on the SkyConnect project. Read AGENTS.md, then the "Scope tiers" stretch list and Workflow B in PROJECT_PLAN.md. Then read app/events.py, app/crew/assignments.py, app/crew/api.py, app/compliance/api.py and app/dispatch/api.py (`get_flight`) before writing code.

Task: the stretch item "a delay automatically re-checks the delayed flight's crew, which links Workflow A to Workflow B".

Edit ONLY these files: app/crew/__init__.py, app/crew/routes.py, app/templates/crew_home.html, app/templates/crew_flight.html, and create app/crew/recheck.py and tests/test_crew_recheck.py. Do not create or modify any other file. Do not edit docs/. Do not run git commands. Two other agents are working on other features in separate copies of the repo; ignore them.

Behaviour:
- In `app.crew.init_app`, subscribe a handler to "FlightDelayed" with `events.subscribe("FlightDelayed", handler, app=app)`. Use only agreed event names (`app.events.EVENT_TYPES`); do not add new ones.
- The handler runs after the delay has committed (see `events.transaction()` and `_dispatch`). It ignores events whose entity is not "flight". It loads the flight only through `app.dispatch.api.get_flight` (the crew module may not read the flights table). If the flight is missing or cancelled, it does nothing.
- In ONE `events.transaction()`, it re-checks every **approved** assignment on that flight against the new duty window (`assignments.duty_window(flight)`), using the same check path as the rest of the crew code (`assignments._run_check(..., exclude_assignment_id=assignment_id)`, so an error inside the check is "unknown", never a pass). Blocked and pending assignments are left alone (the scheduler re-proposes those).
  - **pass:** the assignment stays approved; update `assignment_start`/`assignment_end` to the new window, replace its duty period (source `crew_api.duty_source(id)`) with the new window, bump `version`, insert a compliance_checks row, and publish "CrewAssignmentApproved" with outcome "approved: re-checked after delay".
  - **fail:** set status "blocked", set `approved_by` and `approved_at` to NULL, delete its duty period, bump `version`, insert the check row, and publish "ComplianceViolationDetected" with outcome `f"blocked after delay: {rule}"`.
  - **unknown:** set status "pending", clear approver fields, delete its duty period, bump `version`, insert the check row, and publish "ComplianceViolationDetected" with outcome "pending after delay: check could not run".
  - Every published event: entity "crew_assignment", entity_id the assignment id, `actor_user_id=None` (the system acted), reason "Automatic re-check after a flight delay", old_value with the previous crew_id/status/window, new_value with the new window, check result, rule, details and the source event's `event_id`.
- If the handler raises, the delay must stay committed (the bus already logs and contains subscriber failures; do not weaken that).
- Alert the scheduler: on the crew home page (`GET /crew/`) mark each flight that has a blocked assignment ("Conflict") or a pending one ("Needs re-check"). Get those counts from the crew module's own tables, with a parameterized query in app/crew/ (a small helper in recheck.py or assignments.py is fine; prefer recheck.py). The flight page already shows blocked/pending rows, the latest check and replacement suggestions; on it, show a short line for an assignment whose latest audit event came from an automatic re-check is NOT required.
- Rules: every SQL query parameterized (no f-strings or concatenation in SQL); all times UTC; `unknown` is never a pass; friendly messages only; keep `@require_role("scheduler")` on crew routes.

Tests (tests/test_crew_recheck.py, pytest). Seed with `app.seed.seed_data` inside `events.transaction()` (fixed midnight layout: SC205 16:00–18:00 UTC; Jordan's duty ends 08:00, Casey's 04:00, Morgan's 03:00). Approve assignments through the real routes or `app.crew.assignments.propose`, and record delays with `app.dispatch.api.record_delay` inside an app context. Sign in through the real login form with its CSRF token (copy the helpers from tests/test_crew.py; don't import from other test files). Cover at least:
- pass: Casey approved on SC205, a 60-minute delay keeps her approved with the window and duty moved by 60 minutes and version + 1, plus the audit row with actor None;
- fail: build a case where the delay breaks a rule (for example give Morgan a later seeded duty period inserted by the test so that, after the delay, rest after SC205 is under 10 h), check status blocked, no duty period for the assignment, the ComplianceViolationDetected outcome and the crew home "Conflict" marker;
- unknown: monkeypatch `app.crew.api.duty_history` to return None before the delay, check status pending and "Needs re-check";
- blocked assignments untouched; a delay on a flight with no crew changes no crew rows; a handler that raises still leaves the delay committed;
- name tests with T-IDs where they apply (T9 for the rule outcome, T7 for unknown, T5 for the transaction).

Run tests with the project's Python, from this folder, keeping pytest's temp files inside this folder:
`C:\Users\Konne\Projects\SkyConnectProject\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp=.agent-tmp`
Run your new file first, then the whole suite (168 tests pass before your change; all must still pass). Do not point temp folders anywhere else.

Finish with a short summary: files changed, test counts (yours and the full suite), and any ambiguity you resolved.
