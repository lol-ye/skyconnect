You are Agent B on the SkyConnect project. Read AGENTS.md, then the "Demo script" step 7 (Persistence) and test T5 in PROJECT_PLAN.md.

Task: write a test proving that the crew workflow's data survives a full application restart, exercised through the real HTTP routes.

Create ONLY tests/test_crew_restart.py. Do not modify any other file, including app code. Do not run git commands. Another agent is editing the audit module and writing tests/test_audit.py at the same time; do not touch those.

Read first: app/crew/routes.py and app/crew/assignments.py (the crew workflow), tests/test_crew.py (helpers and seed facts; copy helpers you need, don't import from other test files), and tests/test_passenger_handoff.py (how the team already restarts the app in a separate Python process against the same SQLite file; follow that pattern).

The test must:
1. Seed a fresh database file under pytest's tmp_path (`app.seed.seed_data` inside `app.events.transaction()`).
2. Sign in as scheduler sam.sched@example.test through the real login form with its CSRF token (password SkyConnect-demo).
3. Through the real routes on flight 205 (SC205): assign Jordan Lee (crew 1), which is blocked under rule 2 (409); override with a reason, still blocked (409); then replace him with Casey Vale (crew 2) through the override route, approved (302).
4. Snapshot every row of crew_assignments, duty_periods, compliance_checks and event_history.
5. Start a separate Python process (as tests/test_passenger_handoff.py does) that creates the app on the SAME database file without resetting it, and reads those four tables back. Assert they are identical to the snapshot, every column of every row.
6. In that restarted process (or a fresh app on the same file), sign in again and check that the scheduler's flight page for 205 shows Casey Vale approved, and the audit page lists ComplianceViolationDetected, OverrideBlocked and OverrideApplied.

Name it for T5 and demo step 7. Keep it deterministic and reasonably fast. If you find what looks like an application bug, do not fix it: make the test show it and describe it in your summary.

When done, run `.venv/Scripts/python -m pytest -q` (the whole suite must pass; it currently has 130 tests) and finish with a short summary: what the test covers, the test count, and any ambiguity you resolved.
