# Test results (Part 6)

Fill in from real runs only. Keep failures together with how they were fixed.

## Required tests

| Test | Requirement | Expected | Actual | Pass/Fail |
|---|---|---|---|---|
| T1 Successful login | REQ-SC-005 | Correct credentials take each seeded user to their role's home page with a valid session | Not run yet | — |
| T2 Invalid login and lockout | NFR-SEC-002 | Generic error; 5 failures lock the account for 15 min; only a password hash stored | Not run yet | — |
| T3 Delay → notification → rebook | REQ-PP-001, REQ-PP-002, REQ-DM-001 | Every passenger on the delayed flight is notified; rebooking confirmed and shown | Not run yet | — |
| T4 Invalid input | Validation | Each invalid input gets a clear error; database unchanged | Not run yet | — |
| T5 Database transaction | REQ-CM-006, REQ-PP-002, AD-08 | Injected failures roll back both writes; duplicates processed once; data survives restart | Partial: the event bus rolls back a change and its event together (`test_failure_rolls_back_change_and_event_together`). Workflow-level cases not written yet | — |
| T6 Authorization restriction | REQ-SC-005 | Wrong role gets 403; another user's record gets 404 | Partial: wrong role gets a friendly 403 on every page; signed-out users are redirected to login; every route declares its roles. Record-ownership (404) cases not written yet | — |
| T7 Failure condition | REQ-FS-005, AD-03, AD-04 | Friendly message, nothing changed, failure logged; unknown Part 117 result keeps the assignment pending | Partial: server errors show a friendly page with no stack trace; a failing subscriber doesn't undo the change | — |
| T8 Performance | NFR-PER-001, NFR-PER-003 | Notice within 90 s; 95% of requests within 3 s | Not run yet | — |
| T9 Part 117 boundaries | REQ-CM-002, NFR-COM-001 | Below / at / above each limit | Not run yet | — |
| T10 Illegal override blocked | REQ-CM-006, NFR-SAF-001 | No-reason override refused; illegal one blocked and logged; legal one approved and logged | Not run yet | — |

## Run log

| Date | Who | Command | Result | Notes |
|---|---|---|---|---|
| 2026-11-21 | Konner (Claude Code) | `pytest` | 28 passed, 5 failed | Failures were a bug in the test, not the app: it searched for "don't", which the page shows HTML-escaped (AI-06) |
| 2026-11-21 | Konner (Claude Code) | `pytest` | 33 passed | After fixing the test |
| 2026-11-21 | Konner (Claude Code) | `flask --app app reset-db`, `flask --app app run`, requested each page | `/` and module pages redirect to `/login` when signed out; `/login` 200; unknown page 404 | Manual check of the running app |
