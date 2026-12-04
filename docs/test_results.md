# Test results (Part 6)

Fill in from real runs only. Keep failures together with how they were fixed.

## Required tests

| Test | Requirement | Expected | Actual | Pass/Fail |
|---|---|---|---|---|
| T1 Successful login | REQ-SC-005 | Correct credentials take each seeded user to their role's home page with a valid session | Real login and logout succeed for all three seeded roles. | Pass |
| T2 Invalid login and lockout | NFR-SEC-002 | Generic error; 5 failures lock the account for 15 min; only a password hash stored | Generic response for unknown users, wrong passwords and locked accounts. Five failures lock the account for 15 minutes, failures are audited, and expiry restores access. | Pass |
| T3 Delay → notification → rebook | REQ-PP-001, REQ-PP-002, REQ-DM-001 | Every passenger on the delayed flight is notified; rebooking confirmed and shown | Dispatcher update and published event verified. Passenger notification and rebooking await integration. | Partial |
| T4 Invalid input | Validation | Each invalid input gets a clear error; database unchanged | Dispatch rejects negative, fractional or overflowing minutes, a blank reason, a past flight date and unknown flight IDs. The schedule and audit remain unchanged. Crew cases remain open. | Partial |
| T5 Database transaction | REQ-CM-006, REQ-PP-002, AD-08 | Injected failures roll back both writes; duplicates processed once; data survives restart | Partial: the original bus test rolls back an event. P-16 also injects failure between a real assignment insert and its audit, retries once and verifies persistence through a new connection. End-to-end rebooking and application restart cases remain. | — |
| T6 Authorization restriction | REQ-SC-005 | Wrong role gets 403; another user's record gets 404 | Role checks and signed-out redirects pass. A real passenger session cannot record a delay or toggle the outage. Invalid CSRF requests fail. Booking ownership and crew override cases await integration. | Partial |
| T7 Failure condition | REQ-FS-005, AD-03, AD-04 | Friendly message, nothing changed, failure logged; unknown Part 117 result keeps the assignment pending | The simulator returns unavailable during the outage and confirmed after recovery. It leaves the booking unchanged. Passenger-facing failure handling and crew integration remain open. | Partial |
| T8 Performance | NFR-PER-001, NFR-PER-003 | Notice within 90 s; 95% of requests within 3 s | Not run yet | — |
| T9 Part 117 boundaries | REQ-CM-002, NFR-COM-001 | Below / at / above each limit | Rule level: every boundary in the plan's T9 table behaves as expected (9 h 59 min rest fails, 10 h 00 passes; 13 h 00 duty passes, 13 h 01 fails; 1-minute overlap fails, touching doesn't; midnight crossing and UTC−5 input correct; missing history is "unknown"). Not yet wired to the scheduler's assignment page | Pass (rule level) |
| T10 Illegal override blocked | REQ-CM-006, NFR-SAF-001 | No-reason override refused; illegal one blocked and logged; legal one approved and logged | Not run yet | — |

## Run log

| Date | Who | Command | Result | Notes |
|---|---|---|---|---|
| 2026-11-21 | Konner (Claude Code) | `pytest` | 28 passed, 5 failed | Failures were a bug in the test, not the app: it searched for "don't", which the page shows HTML-escaped (AI-06) |
| 2026-11-21 | Konner (Claude Code) | `pytest` | 33 passed | After fixing the test |
| 2026-11-21 | Konner (Claude Code) | `flask --app app reset-db`, `flask --app app run`, requested each page | `/` and module pages redirect to `/login` when signed out; `/login` 200; unknown page 404 | Manual check of the running app |
| 2026-11-21 | Konner (Codex agents + Claude Code) | `pytest` on `konner/part117-check` | 63 passed | 30 new compliance tests, written by a separate agent from the spec without seeing the implementation |
| 2026-11-21 | Konner (Claude Code) | Mutation check: loosened each boundary on purpose, ran `pytest`, restored | Rest-before `<=`: 4 failed. Rest-after `<=`: 1 failed. 13 h `>=`: 1 failed. Restored: 63 passed | Shows the tests catch off-by-one mistakes at each limit (see AI-08 for a mistake made while running this) |
| 2026-12-03 | Nicholas (Codex) | P-16 targeted double-reset test below | 1 failed, then 1 passed | Missing Flask application context fixed (AI-10). Compared full dumps with password hashes normalized after verifying each password. |
| 2026-12-03 | Nicholas (Codex) | P-16 disposable CLI verification below | Both resets succeeded | Both queries returned Pat Rivera, confirmed booking 1, SC101 MIA–ATL, alternative SC105 with 40 seats. |
| 2026-12-03 | Nicholas (Codex) | `.venv/bin/python -m pytest -q` | 74 passed | Includes three new database tests. |
| 2026-12-03 | Konner (Claude Code) | `.venv\Scripts\python.exe -m pytest -q` | 74 passed | After pulling P-16 onto `main` on Windows; confirms Nicholas's database changes pass on Windows too. |
| 2026-12-03 | Amey (Codex) | `python3.12 -m pytest -q` | 83 passed | Nine new identity and dispatch test cases. Python 3.12 used local dependency copies because direct package installation was unavailable. Several supporting dependency versions differ from the lock file. |
| 2026-12-03 | Konner (Claude Code) | `.venv\Scripts\python.exe -m pytest -q` | 85 passed | After pulling Amey's identity and dispatch work (`369c79a`) onto `main` on Windows, using the pinned `.venv`. |

### P-16 verification commands

From the repository root on macOS:

```sh
demo_dir=$(mktemp -d)
demo_app="app:create_app({'DATABASE':'$demo_dir/demo.sqlite'})"
for run in 1 2
do
  .venv/bin/python -m flask --app "$demo_app" reset-db || exit 1
  sqlite3 "$demo_dir/demo.sqlite" "SELECT u.display_name,b.id,b.status,f.flight_number,f.origin,f.destination,a.flight_number,a.seats_available FROM bookings b JOIN users u ON u.id=b.user_id JOIN flights f ON f.id=b.flight_id JOIN flights a ON a.origin=f.origin AND a.destination=f.destination AND a.sched_dep>f.sched_dep AND a.seats_available>0 WHERE u.email='pat.rivera@example.test';"
done
.venv/bin/python -m pytest -q -s tests/test_database.py::test_two_resets_restore_demo
.venv/bin/python -m pytest -q
```


## P-19 Original-clone verification (2026-12-03)

These are new runs in `/Users/ameymalhotra/skyconnect`, separate from P-18's 83-test run with copied dependencies. Python **3.12.13**, a fresh `.venv`, and all applicable versions in `requirements.txt` were used. Windows-only colorama was correctly skipped on macOS. No real data or existing demo database was reset: pytest used disposable SQLite databases.

| Check | Command | Actual result |
|---|---|---|
| Environment | `python3.12 -m venv .venv`; `.venv/bin/python -m pip install -r requirements.txt`; `.venv/bin/python --version`; `.venv/bin/python -m pip check` | All applicable pins installed; Python 3.12.13; no broken requirements |
| Transferred suite | `.venv/bin/python -m pytest -q` | **83 passed in 3.69s** |
| Strengthened identity/dispatch checks | `.venv/bin/python -m pytest -q tests/test_identity_dispatch.py` | **11 passed in 3.05s** |
| Final complete suite | `.venv/bin/python -m pytest -q` | **85 passed in 4.24s** |
| Whitespace | `git diff --check` | Passed |

### Dispatcher demo and persistence

The Flask test client signs in through `/login` as synthetic dispatcher `dana.ops@example.test` with real credentials and CSRF tokens. Posting 180 minutes and a synthetic weather reason to `/dispatch/flights/101/delay` saves SC101 as delayed, advances its version from 1 to 2, and changes estimated departure by exactly three hours. A newly created app using a new connection to the same test database sees both the flight update and exactly one `FlightDelayed` audit row. The persisted payload includes flight_number=SC101, est_dep, status=delayed, delay_minutes=180, entity_id=101, actor_user_id=9002, reason and UTC occurred_at; old_value preserves the previous estimate and status. Existing subscriber coverage checks delivery and stale-form rejection.

### Transaction failure

The added T5 test raises an SQLite error where the dispatcher publishes its audit event, after the flight UPDATE. The transaction rolls back the estimate, status and version; no audit row or subscriber delivery remains. Restoring the publisher and retrying succeeds once. This is deliberate failure injection; the test run itself passed.

### Reservation outage

A dispatcher enables the outage through the CSRF-protected switch. `app.dispatch.api.reservation_rebook(1, 105, "req-1")` returns unavailable; disabling the switch restores confirmed. Complete snapshots prove every booking row, flight seat count and flight version stays unchanged during both adapter calls. The adapter does not perform passenger-owned writes.

### Remaining T3/T7 integration

Both available passenger modules are placeholders; no end-to-end notification, passenger rebooking or passenger-facing outage result is claimed. Nicholas must register his real handler in `app/passenger/__init__.py:init_app` using `events.subscribe("FlightDelayed", notify_passengers, app=app)`. The handler receives `event.entity_id` (101), `event.new_value` (the payload above), `event.event_id` and the audit context after commit; it owns notification writes in a new `events.transaction()` and `PassengerNotified` events.

His rebooking route `POST /passenger/bookings/<booking_id>/rebook` must validate session ownership, target seats, request_id and version, then call `app.dispatch.api.reservation_rebook(booking_id, to_flight_id, request_id)`. On unavailable it must show a friendly 503, preserve the booking and seats, and record the failure using the agreed event contract. On confirmed it owns atomic seat/booking/idempotency writes and RebookingConfirmed. Passenger confirmation, full-flight rejection and repeat-request handling still need end-to-end tests. This is a handoff for Amey to share with Nicholas; no message was sent.


## P-20 Portfolio documentation checks (2026-12-03)

This session changed documentation only. **Pytest was not rerun.** The latest recorded application result remains P-19’s **85 passed in 4.24s** using Python 3.12.13 and applicable pinned dependencies; the 11 focused identity/dispatch cases are part of that total. Passenger notification, rebooking and passenger-facing outage behavior remain pending verification.

| Documentation check | Method | Actual result |
|---|---|---|
| Assignment coverage and evidence claims | Read the nine-page final brief, P-19 test evidence, prompt/AI logs and current source boundaries; compare all eight drafts | Drafts retain verification limits and mark missing screenshots, feedback and approvals |
| Local links | Resolve Markdown links in all eight new section files and the portfolio index | All referenced local files exist |
| Prompt selection | Count P-NN entries in section 7 | Ten significant recorded prompts; screenshot evidence still needed |
| Planning consistency | Parse all 15 backlog rows and compare sprint allocations with staffing and budget | 230 + 300 + 320 + 280 = 1,130 h; 840 developer + 290 tester h; $113,000 labor + $33,900 overhead + $480 tools = $147,380 |
| Whitespace | `git diff --check` | Passed |

These checks validate the draft documentation and arithmetic; they do not add application tests, instructor feedback, full workflow acceptance or personal/team sign-off.


## P-21 Pre-push checks (2026-12-03)

User explicitly authorized publication: “push our work”. In the original clone, `.venv/bin/python --version` reported Python 3.12.13, `.venv/bin/python -m pip check` reported no broken requirements, and `.venv/bin/python -m pytest -q` completed with **85 passed in 4.02s**. This is a fresh run, separate from P-19’s 85 passed in 4.24s. No application code changed between those runs. `git diff --check` passed.

After `git fetch origin`, origin/main is ce9675e (merge of Nicholas’s database branch). Its tree matches our prior 449203b base, so fast-forwarding the work branch adds the merge ancestry without changing tested files. Passenger notification, rebooking and passenger-facing outage behavior remain pending verification. Publication targets amey/identity-dispatch, without modifying remote main.


P-21 publication outcome: GitHub rejected the branch push because the active account ameymalhotra has READ permission on lol-ye/skyconnect. This is a repository-permission blocker, not a test failure; the pre-push result remains 85 passed in 4.02s. The reviewed code and evidence are committed locally pending Write access.


## P-23 Main integration check (2026-12-03)

Before merging into main, refreshed origin and ran `.venv/bin/python -m pytest -q` in the original clone using the existing Python 3.12.13 environment and pinned dependencies: **85 passed in 4.02s**. Remote main was ce9675e, already an ancestor of the tested branch, so the integration was a conflict-free fast-forward with no application changes. Only merge authorization/evidence notes were added afterward. Passenger notification, rebooking and passenger-facing outage behavior remain pending verification.
