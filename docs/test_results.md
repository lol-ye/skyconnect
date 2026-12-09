# Test results (Part 6)

Fill in from real runs only. Keep failures together with how they were fixed.

## Required tests

| Test | Requirement | Expected | Actual | Pass/Fail |
|---|---|---|---|---|
| T1 Successful login | REQ-SC-005 | Correct credentials take each seeded user to their role's home page with a valid session | Real login and logout succeed for all three seeded roles. | Pass |
| T2 Invalid login and lockout | NFR-SEC-002 | Generic error; 5 failures lock the account for 15 min; only a password hash stored | Generic response for unknown users, wrong passwords and locked accounts. Five failures lock the account for 15 minutes, failures are audited, and expiry restores access. | Pass |
| T3 Delay → notification → rebook | REQ-PP-001, REQ-PP-002, REQ-DM-001 | Every passenger on the delayed flight is notified; rebooking confirmed and shown | On combined revision 9554476, Dana submitted the 180-minute SC101 delay in Chrome. Ari and Pat each saw the notice. Pat selected SC105, used Amey’s simulator and saw the booking 1 confirmation. SC101 and SC105 ended at 39 available seats each. The earlier P-26 run used a simulated initial delay. | Pass |
| T4 Invalid input | Validation | Each invalid input gets a clear error; database unchanged | Dispatch rejects negative, fractional or overflowing minutes, a blank reason, a past flight date and unknown flight IDs. The schedule and audit remain unchanged. P-33 covered invalid crew IDs and empty override reasons with unchanged state. | Pass |
| T5 Database transaction | REQ-CM-006, REQ-PP-002, AD-08 | Injected failures roll back both writes; duplicates processed once; data survives restart | Assignment/audit failure rolled back and retry committed once. Seat/booking failure rolled back, a full flight was rejected and a repeated request consumed one seat. A second app process reopened the same database and recovered the approved SC205 assignment, both bookings, 39/39 seats, one confirmed request and identical audit rows. | Pass |
| T6 Authorization restriction | REQ-SC-005 | Wrong role gets 403; another user's record gets 404 | Role checks, redirects, dispatch CSRF checks and 404 for another passenger’s booking passed. P-33 verified 403 and unchanged state on a dispatcher override attempt. | Pass |
| T7 Failure condition | REQ-FS-005, AD-03, AD-04 | Friendly message, nothing changed, failure logged; unknown Part 117 result keeps the assignment pending | The reservation outage preserved Pat’s booking and seats and logged the failure. After the P-40 fix, missing crew history returns 503 with a retry message and saves the proposal as **pending** (not approved, no duty added), with an `unknown` check row; approved crew is untouched and a Retry check button re-checks the same row. An error raised inside the check is treated as `unknown` (503, pending), no longer a 500. A history-read error during override returns 503, keeps the approved assignment and logs OverrideBlocked. | Pass (P-40) |
| T8 Performance | NFR-PER-001, NFR-PER-003 | Notice within 90 s; 95% of requests within 3 s | Latest run (P-28): both SC101 notices visible within 1.23 ms. All 200 sequential requests finished within 3 s, slowest 5.88 ms. Both dated runs appear below. | Pass (local workload) |
| T9 Part 117 boundaries | REQ-CM-002, NFR-COM-001 | Below / at / above each limit | Rule level: every boundary in the plan's T9 table behaves as expected (9 h 59 min rest fails, 10 h 00 passes; 13 h 00 duty passes, 13 h 01 fails; 1-minute overlap fails, touching doesn't; midnight crossing and UTC−5 input correct; missing history is "unknown"). P-33 also verified the scheduler alert, blocked assignment and violation audit on SC205. | Pass |
| T10 Illegal override blocked | REQ-CM-006, NFR-SAF-001 | No-reason override refused; illegal one blocked and logged; legal one approved and logged | P-33 verified refusal for an empty reason, audited blocking and approval, and stale form rejection. | Pass |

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
| 2026-12-03 | Nicholas (Codex) | `.venv/bin/python -m pytest -q` on `nick-passenger-inbox` | 77 passed on both runs | Added three passenger tests for T3 delivery and T6 privacy. Refined the negative control so Ari has no SC101 booking. Disposable manual check returned Pat 1, Ari 0. |
| 2026-12-04 | Nicholas (Codex) | `.venv/bin/python -m pytest -q` on `nick-passenger-inbox` | 85 passed on both runs | Simulated SC101 delay, real SQLite lookup and passenger page. SC105 at 14:00 UTC had 40 seats. Complete database dumps matched before and after viewing. Six empty-result cases and booking access checks passed. |
| 2026-12-04 | Nicholas (Codex) | `.venv/bin/python -m pytest -q` on `nick-passenger-inbox` | 89 passed | P-26 used Amey’s published reservation simulator and a simulated initial SC101 delay. Pat moved to SC105 with 39 seats on each flight. Replay preserved both counts. A fresh outage left Pat on SC101 with 38 and 40 seats respectively. Injecting a booking write failure rolled back the seat transfer. |
| 2026-12-05 | Nicholas (Codex) | P-28, `.venv/bin/python -m pytest -q` | 89 passed in 18.02 s | Rechecked the passenger branch at `631871e`. |
| 2026-12-05 | Nicholas (Codex) | P-29, `.venv/bin/python -m pytest -q` | 89 passed in 5.93 s | Pre-push regression suite. T8 timings below come from the separate benchmark runs. |
| 2026-12-03 | Konner (Claude Code) | `.venv\Scripts\python.exe -m pytest -q` | 74 passed | After pulling P-16 onto `main` on Windows; confirms Nicholas's database changes pass on Windows too. |
| 2026-12-03 | Amey (Codex) | `python3.12 -m pytest -q` | 83 passed | Nine new identity and dispatch test cases. Python 3.12 used local dependency copies because direct package installation was unavailable. Several supporting dependency versions differ from the lock file. |
| 2026-12-03 | Konner (Claude Code) | `.venv\Scripts\python.exe -m pytest -q` | 85 passed | After pulling Amey's identity and dispatch work (`369c79a`) onto `main` on Windows, using the pinned `.venv`. |

### T8 workload and recipients

Both runs used branch `nick-passenger-inbox` at `631871e`. Run from the repository root with `.venv/bin/python -m scripts.t8_performance`. The script creates a temporary seeded SQLite database and an ephemeral loopback HTTP server, then closes both.

The T8 row for NFR-PER-001 and NFR-PER-003 reads “A notice is created within 90 s of the delay being recorded. 95% of 200 scripted requests are answered within 3 s.” [Project plan](../PROJECT_PLAN.md)

The T8 script starts with the standard seed. Pat Rivera (booking 1) and Ari Vale (booking 2) both had confirmed bookings on SC101. After the simulated SC101 delay committed, the subscriber selected each distinct passenger with a confirmed or rebooked booking on that flight. The benchmark read exactly two committed notices, for Pat (9001) and Ari (9004). The separate P-18 privacy test moved Ari to SC105 before publishing the delay. [Seed](../app/seed.py) · [Subscriber](../app/passenger/notifications.py) · [Privacy test](../tests/test_passenger.py)

#### 2026-12-04 · P-27

| Measurement | Method | Result | Verdict |
|---|---|---|---|
| Notice creation | Simulated a 180-minute SC101 delay and published its event in one transaction. Used a monotonic timer from before the delay write until a separate SQLite connection read the committed notices for both Pat and Ari. This bounds the creation time for both notices. | 2/2 recipients, both within 0.001287 s | Pass |
| Standard request response | One signed-in passenger, 100 alternating pairs of inbox and alternatives GETs. Sequential, fresh loopback HTTP connections. Timed through receipt of the full body, checking HTTP 200 and expected content. Seed and session setup excluded. | 200/200 (100%) within 3 s. Nearest-rank p95 0.001554 s. Maximum 0.006476 s. | Pass |

The team specified the thresholds and total request count. The endpoint mix, concurrency of one, and local server are choices for this run.

#### 2026-12-05 · P-28

P-28 repeated the same workload on 2026-12-05. The sandbox blocked the first run when the HTTP server tried to bind. The full rerun with loopback permission passed both targets. Both notices were visible within **1.23 ms** (0.001228 s). **200/200 sequential requests** returned the expected content within 3 seconds. The slowest request took **5.88 ms** (0.005875 s), and the nearest-rank p95 was 0.001128 s.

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

## P-30 combined acceptance and restart · 2026-12-05

Nicholas combined passenger commit `b31390f` with team main `fd8cbd3` in an isolated worktree and retained the local section 8 draft. The Chrome run used [9554476](https://github.com/lol-ye/skyconnect/commit/9554476b888f685f2368f9c7c483e9c986e7215d). The repeatable test is at [0bf9d9e](https://github.com/lol-ye/skyconnect/commit/0bf9d9ef996e951be1a85f0f64b48631c9fcc326). The application code is identical in those revisions. Each run seeded a separate disposable database. The Chrome harness first timed out during startup. Relaunching with a longer startup allowance completed the walkthrough.

| Check | Expected | Actual | Status |
|---|---|---|---|
| T3 dispatcher to passengers | The submitted 180-minute SC101 delay appears on the dashboard and in both booked passengers’ inboxes. | In headless Chrome, Dana signed in through the login form and submitted SC101’s rendered delay form. The dashboard showed “At risk”. Ari and Pat each signed in and saw the 180-minute notice. The repeatable forms test checked the recipient IDs 9001 and 9004 on flight 101. | Pass |
| T3 rebooking | Pat sees the SC105 confirmation. Available seats change from 38/40 to 39/39 on SC101/SC105. | Pat followed booking 1’s alternatives link, chose SC105 and submitted the form to Amey’s available reservation simulator. Chrome displayed “Booking 1 was rebooked onto SC105.” SQLite returned SC101 = 39 and SC105 = 39. | Pass |
| T5 process restart | Assignment, booking, seat counts, confirmed request and audit survive shutdown and restart together. | The writer seeded once, inserted crew 2’s approved first-officer assignment on SC205 and published its audit in one transaction, then exercised the dispatcher and passenger forms. After the writer exited, a new Python process started the Flask app on the same file without reset. It read assignment 1, Pat’s booking 1 on SC105 (rebooked, v2), Ari’s booking 2 on SC101 (confirmed, v1), 39/39 seats and one confirmed 101→105 request. Every column of every audit row matched the pre-shutdown snapshot, including the assignment approval, delay, two notifications and rebooking confirmation. | Pass |

The assignment write uses the T5 transaction fixture because the scheduler route is still a placeholder. The earlier assignment failure/retry, seat rollback, full-flight rejection and duplicate request tests also ran in the combined suite. To repeat, run `python -m pytest -q tests/test_passenger_handoff.py` and `python -m pytest -q` in the project environment.

Full-suite runs on December 5: 101 passed in 37.16 s during integration. After simplifying the test’s subprocess launcher, the committed test revision `0bf9d9e` passed all 101 in 15.88 s. Both used Python 3.12 and the project virtual environment.

## P-31 PR #3 merge check (Windows) · 2026-12-05

Konner ran `python -m pytest -q` in the pinned `.venv` on Windows 11 three times: on the PR branch `nick-passenger-inbox` at `34051fc` (**101 passed in 23.97 s**), on a local merge of that branch into main `fd8cbd3` (**101 passed in 25.26 s**), and on main after merging PR #3 as `c0b0865` (**101 passed in 23.41 s**). There were no failures, so no fixes were needed.

## P-33 Crew workflow (Windows) · 2026-12-05

Konner ran `python -m pytest -q` in the pinned `.venv` on Windows 11. The first run after adding the crew routes stopped with 2 collection errors from a circular import (AI-14). After the fix, the existing suite passed (**101 passed**), the new `tests/test_crew.py` passed (**24 passed**), and the full suite passed (**125 passed in 42.43 s**).

| Test | What `tests/test_crew.py` checks | Status |
|---|---|---|
| T9 | Jordan Lee on SC205 (8 h rest) is saved as blocked, the page names rule 2 and the rest shortfall, a `ComplianceViolationDetected` row is written, and no duty period is added | Pass |
| T10 | An empty reason gets 400 and changes nothing. An illegal override gets 409 and an `OverrideBlocked` row with user, UTC time and reason. After a 2-hour delay gives exactly 10 h rest, the same override is approved with an `OverrideApplied` row. A stale form gets 409 and changes nothing | Pass |
| T7 (crew) | Missing duty history: 503 with a retry message, nothing saved, and the approved captain is untouched. A check error during an override: 503, assignment unchanged, `OverrideBlocked` logged, no stack trace | Both crew tests passed. See P-38 for the unmet pending-state requirement. |
| T4 (crew) | Unknown, non-numeric, negative and oversized crew IDs get 400 with no change; unknown flight or assignment gets 404; a captain can't replace a first officer | Pass |
| T6 (crew) | A dispatcher's override attempt gets 403 and changes nothing; a passenger gets 403 on crew pages; crew forms need a CSRF token | Pass |

Mutation check: changing the override so an `unknown` result counts as a pass made `test_t7_check_error_blocks_override_and_logs_it` fail (1 failed, 23 passed). The code was restored afterwards.

## P-34 Suggested replacement (Windows) · 2026-12-05

`tests/test_crew.py` gained 5 tests: **29 passed**; full suite **130 passed in 46.87 s** (Windows 11, pinned `.venv`). With Jordan Lee blocked on SC205, the page suggests only Casey Vale (same role, passes the check), not Morgan Lane (captain) or Jordan; viewing the page writes nothing. A pilot who fails the check, or whose check is unknown, is not suggested, and nothing is suggested once another first officer is approved. Demo step 6 runs end to end: blocked assignment, override without a reason refused (400), override with a reason blocked (409), suggested pilot approved, and the audit log shows `ComplianceViolationDetected`, `OverrideBlocked` and `OverrideApplied` in order.

Mutation check: suggesting pilots whose check is `unknown` made `test_unknown_check_is_never_suggested` fail (1 failed, 28 passed). The code was restored afterwards.

## P-35 Audit filters, crew restart, run.sh and CI (Windows) · 2026-12-05

Konner's machine, Windows 11, pinned `.venv`, pytest's default temp directory: **154 passed in 67.20 s** (130 before, plus 23 in `tests/test_audit.py` and 1 in `tests/test_crew_restart.py`).

- The first full run after review had 9 failures in `tests/test_audit.py`. Cause: Claude added the shared `form-error` style to the audit page's error message, and the agent's tests matched the exact old markup `<p role="alert">`. Updating the expected markup fixed all 9; the application behaviour was unchanged.
- `tests/test_crew_restart.py` (T5, demo step 7) runs the blocked assignment, the blocked override and the approved replacement through the real routes, then a separate Python process reopens the same SQLite file. All rows of `crew_assignments`, `duty_periods`, `compliance_checks` and `event_history` match, the flight page shows Casey Vale approved, and the audit page lists the three crew events.
- `run.sh` in Git Bash on Windows: `bash -n` passed, `--help`, an unknown option and `--port abc` gave the expected messages, and `bash run.sh --port 5099` served `/login` with status 200. Not yet run on a Mac.
- `.github/workflows/tests.yml` first ran on the push of `04be97e` (run [47588897395](https://github.com/lol-ye/skyconnect/actions/runs/47588897395)): **passed** on ubuntu-latest (49 s) and windows-latest (1 min 37 s). GitHub warned that `actions/checkout@v4` and `actions/setup-python@v5` target the deprecated Node.js 20.

## P-36 Demo data always dated today (Windows) · 2026-12-05

Problem found by Konner while viewing the app: no flights on any page. The local database was seeded on 2026-12-04, and at 00:48 UTC on 2026-12-06 the pages, which list only today's UTC flights, had nothing to show. Reseeding fixed it.

`tests/test_demo.py` (**4 passed**): with no database file the command seeds today's flights; with today's data plus a recorded change it changes nothing; with flights moved to an earlier date it reseeds today's flights and the earlier change is gone; an empty schema is seeded. On the real database, `bash run.sh --port 5098` printed "Demo data is already dated today (UTC); nothing was changed." and served `/login` with status 200. `run.ps1` parses cleanly. Full suite: **158 passed in 69.34 s**.

## P-38 · Scheduler failure handling

Nicholas tested main revision `f496d903a2b8ec153b1e26305df52851b134623e` on disposable seeded SQLite databases. Running `.venv/bin/python -m pytest -q tests/test_crew.py tests/test_passenger.py -k t7` gave **3 passed, 41 deselected in 20.98 s**. The cases covered the following outcomes.

| Failure | Scheduler or passenger response | Stored state |
|---|---|---|
| Missing history while proposing Jordan on SC205 | 503 with retry guidance | Morgan remained the sole approved captain. Assignment, duty, check and audit snapshots matched their pre-request values. |
| History lookup raised during an override for Casey | 503 with an unchanged-assignment message, without a traceback | Casey’s approved assignment and version stayed intact. The audit recorded OverrideBlocked with outcome “blocked: check could not run”. |
| Reservation provider unavailable | Friendly 503 followed by successful retry after recovery | Pat remained on SC101 during the outage, seats stayed at 38/40, and RebookingRejected recorded the failure. |

A separate signed scheduler session approved Morgan on SC205, then proposed Casey. Injecting RuntimeError into `app.crew.api.duty_history` returned 503. Injecting it directly into `app.compliance.api.check` returned the generic 500 page. Both pages offered retry, neither exposed a traceback, and the complete before/after snapshots of crew assignments, duty periods, compliance checks and audit rows matched.

**T7 requirement status remains partial.** The three passing tests verify the observed failure handling. The plan also requires a pending assignment when the check cannot run. The failed proposal left no assignment row for the scheduler to resume. This criterion remains unmet unless the implementation changes or the team revises the plan.

P-39 documentation pre-push check, 2026-12-05: `.venv/bin/python -m pytest -q` passed all 158 tests in 51.11 s. T7 retains the partial requirement status above.

## P-40 · T7 pending state implemented

Konner's machine, Windows 11, pinned `.venv`. The crew code now matches `PROJECT_PLAN.md` (lines 232, 320 and 361): when the check result is `unknown`, the proposal is saved as `pending` instead of nothing, and any error raised inside `compliance.check` is caught and treated as `unknown`. This closes both gaps found in P-38. The old test `test_t7_unknown_check_saves_nothing_and_keeps_approved_crew` checked the wrong behaviour and was replaced.

| Test (`tests/test_crew.py`) | Checks | Result |
|---|---|---|
| `test_t7_missing_history_leaves_the_assignment_pending_and_keeps_approved_crew` | 503 with "try again", "pending", "not approved" and a Retry check button; Jordan saved as `pending` with no approver; Morgan's approved row unchanged; no duty period added; an `unknown` check row; one `ComplianceViolationDetected` row with outcome `pending: check could not run` | Pass |
| `test_t7_retry_after_recovery_rechecks_the_pending_row` | After recovery, retrying approves the same row (version + 1) | Pass |
| `test_t7_error_inside_the_check_is_unknown_not_a_500` | `compliance.check` raising gives 503 with no traceback and a pending row; approved crew kept | Pass |

Full suite: **160 passed in 44.63 s**.

## P-41 departure eligibility

2026-12-05, Nicholas (Codex), PR #3. Amey found that Pat could select and rebook onto SC105 after its estimated departure. The fixed-clock tests exercise the alternatives page and submit Pat’s signed form.

| Run | Command | Actual result |
|---|---|---|
| Before fix, application at `34051fc` | `python -m pytest -q tests/test_passenger.py -k estimated_departure` | 3 failed, 1 passed, 15 deselected in 22.25 s. Yesterday’s flight and a flight departing exactly at the fixed UTC time both appeared. A form opened at 13:00 and submitted at 14:01 for a 14:00 departure returned 200. |
| After fix | Same focused command | 4 passed, 15 deselected in 1.74 s. The past and equality cases were excluded. A scheduled-status flight whose scheduled time had passed remained visible with a future estimate. The stale form returned 409 with the availability message. Pat’s booking remained confirmed on SC101 at version 1 and available seats stayed at 38/40. |
| Full regression | `python -m pytest -q` | 105 passed in 17.44 s. |
| T8 after fixture update | `python -m scripts.t8_performance` | The disposable schedule used the following UTC day so SC105 stayed eligible throughout the benchmark. Both notices were visible within 1.328 ms. All 200 sequential requests succeeded within 3 s, p95 1.414 ms and slowest 14.251 ms. |

## P-42 · PR #4 merge and demo timing

Konner's machine, Windows 11, pinned `.venv`. `main` was merged into PR #4's branch (conflicts only in the prompt and test logs; Nicholas's IDs renumbered to P-41 and AI-17). Before any code change, the merged branch passed **164**.

Demo timing: with departed alternatives hidden (P-41), the seed's fixed 14:00 UTC SC105 left Pat nothing to rebook onto after 9 am Eastern. The demo now seeds relative to the current time and the dispatcher and crew pages list today plus the next 24 hours. `tests/test_demo.py` was rewritten with a fixed 22:30 UTC clock (5:30 pm Eastern, so the flights run past UTC midnight):

| Test | Checks | Result |
|---|---|---|
| `test_demo_anchor_puts_sc101_one_to_two_hours_ahead` | At :00, :30 and :59 past the hour, SC101 departs more than 1 h and at most 2 h later | Pass |
| `test_seeds_when_there_is_no_database` | SC101 at 00:00 UTC the next day, SC105 2 h later | Pass |
| `test_untouched_demo_is_reseeded_ahead_of_now` | A database seeded 6 h earlier with nothing done is reseeded ahead of now | Pass |
| `test_keeps_a_demo_in_progress` | With an event recorded and flights still listed, nothing changes | Pass |
| `test_reseeds_a_demo_whose_flights_are_no_longer_listed` | Flights moved to 2026-01-01 are replaced; all new departures are after now | Pass |
| `test_seeds_an_empty_schema` | Tables without flights are seeded | Pass |
| `test_demo_plays_after_utc_midnight` | Dispatcher page lists SC101, SC105 and SC205; after a 180-minute delay Pat's alternatives show SC105; the crew page lists SC205; Jordan still fails rule 2 and Casey passes | Pass |

Red check: with the dispatcher and crew pages switched back to `todays_flights()` (a pytest plugin, no code edit), `test_demo_plays_after_utc_midnight` **failed**. Full suite after the change: **167 passed in 48.91 s**.

## P-43 · Browser walkthrough of the demo

2026-12-06 about 02:55 UTC, Konner's machine, the Claude desktop app's built-in browser. The app ran from `main` at `897d335` on a throwaway SQLite file (not `instance/skyconnect.sqlite`), seeded with `demo_anchor()`. SC101 was at 04:00 UTC, SC105 at 06:00 and SC205 at 08:00, all ahead of the current time.

| Step | What was done | Actual result | Status |
|---|---|---|---|
| Demo 2, T3 | Dana signed in and recorded a 180-minute delay on SC101 | Dashboard heading "Today's and upcoming flights"; SC101 estimated 07:00, Delayed, At risk | Pass |
| Demo 3, T3 | Pat signed in, opened the alternatives and rebooked | Inbox showed the 180-minute notice; SC105 offered with 40 seats; "Booking 1 was rebooked onto SC105." | Pass |
| Demo 6, T9 | Sam assigned Jordan to SC205 | 409 "Not approved", rule 2, 8 h 00 min rest; Casey suggested | Pass |
| T10 | Override of Jordan with reason "Crew shortage" | 409 "Override blocked ... A reason can't override a legal limit" | Pass |
| Demo 6, T10 | Replace with the suggested Casey | Casey approved; check Pass | Pass |
| Audit | Audit log as Sam | 7 events in order: FlightDelayed, 2 PassengerNotified, RebookingConfirmed, ComplianceViolationDetected, OverrideBlocked, OverrideApplied, with actor, reason and outcome | Pass |
| T6 | Scheduler requests `/dispatch/`, `/passenger/` and Pat's alternatives | 403 for all three | Pass |

Not covered in the browser: the T7 pending state (it needs duty history to be missing, which only the tests can arrange) and restart persistence (the launcher reseeds on start); both are covered by pytest. Display issues seen, not fixed: the notice says "reference 101" rather than SC101 (passenger, Nicholas); the crew home orders by scheduled time while showing the estimated time, so delayed SC101 (07:00) is listed above SC105 (06:00); the audit log shows actor IDs (9003) rather than names.

## P-44 · Fixes for the P-43 display issues

Konner's machine, Windows 11, pinned `.venv`.

| Issue from P-43 | Fix | Test | Result |
|---|---|---|---|
| Notice said "reference 101" | `notify_passengers` uses the event's `flight_number`; the id is only a fallback | `test_sc101_delay_reaches_only_booked_passengers` now expects "Your flight SC101 has been delayed by 180 minutes." and no "reference"; `test_delay_fanout_and_rollback` checks the fallback | Pass |
| Crew home listed delayed SC101 above SC105 | `upcoming_flights()` orders by estimated departure | `test_demo_plays_after_utc_midnight` checks SC105, then SC101, then SC205 after the delay | Pass |
| Audit log showed actor ids only | New read-only `identity.api.display_names()`; the page shows "Sam Sched (9003)" and an unknown id as just the id | New `test_audit_log_names_the_actor` | Pass |

Full suite: **168 passed in 76.01 s**. Not rechecked in the browser; the tests assert the same text and order seen in P-43.

## P-45 · Stretch items (three Codex agents)

Each Codex agent ran pytest inside its own worktree and sandbox; Claude reran everything outside the sandbox on Konner's machine (Windows 11, pinned `.venv`).

| Agent and item | Agent's own run | Claude's rerun | Result |
|---|---|---|---|
| A · delay re-checks crew (`tests/test_crew_recheck.py`) | 6 new passed; suite 174 | After the AI-19 fix, crew tests 37 passed | Pass |
| B · four languages (`tests/test_passenger_i18n.py`) | 21 new passed; suite 189 | Included in the merged run | Pass |
| C · dashboard auto-refresh (`tests/test_dispatch_refresh.py`) | 5 passed, 1 skipped (Node could not start in the sandbox) | 6 passed, including `node --check` | Pass |
| All three merged on `main` | — | **201 passed in 90.58 s** | Pass |

Browser check (built-in browser, throwaway database seeded with `demo_anchor()`):

| Check | Actual result | Status |
|---|---|---|
| Auto-refresh (NFR-PER-002) | Status line "Updated HH:MM:SS UTC" every 4 s. A 60-minute SC205 delay posted in the background appeared in the table 3,868 ms later without a reload | Pass (one measurement, not a 95th percentile) |
| Pause while editing | After 6 s with 180 typed in the SC101 form: "Paused while you edit" and the typed value kept; the form then submitted normally | Pass |
| Delay re-checks crew | Casey approved on SC205; the SC205 delay added a CrewAssignmentApproved row with no actor, reason "Automatic re-check after a flight delay", outcome "approved: re-checked after delay" | Pass |
| Languages (REQ-PP-004) | Pat switched to Español: inbox heading and the stored notice ("Tu vuelo SC101 se ha retrasado 180 minutos.") translated. Switched to Kreyòl ayisyen on the alternatives page: same page returned, `<html lang="ht">`, header and table translated | Pass |

Not covered in the browser: a failing or unknown re-check (it needs duty data the demo seed doesn't create; covered by pytest) and the outage message in each language (covered by pytest).

## P-46 · UI refresh (three Codex agents)

| Run | Agent's own run | After review / merge | Status |
|---|---|---|---|
| A · design system, top bar, login/error/audit | 201 passed | Included in the merged run | Pass |
| B · dispatcher and crew pages | 201 passed | Included in the merged run | Pass |
| C · passenger pages | 195 passed, 5 failed, 1 skipped: the card layout removed the `<th>`/`<td>` cells the passenger tests check (AI-20) | Table restored inside a card: 201 passed | Pass after fix |
| All three merged, plus the AI-21 CSS fix | — | **201 passed in 87.25 s** | Pass |

Visual check: `node scripts/take_screenshots.mjs` walked the whole demo (login, wrong password, invalid and valid delay, inbox, alternatives, confirmation, 403, 404, Spanish, outage, crew blocked, override without and with reason, compliant replacement, audit log) on a throwaway database before and after the change. Every step still worked, so no form or field was broken. The after screenshots showed mid-word line breaks in badges and the audit log (AI-21), which were fixed and retaken.

## P-47 · "On Time" label on the dispatcher dashboard

| Run | Result | Status |
|---|---|---|
| `tests/test_dispatch_refresh.py` with the new `test_on_time_flights_show_a_green_on_time_badge` | 7 passed | Pass |
| Full suite | **202 passed in 90.81 s** | Pass |

Screenshots in `docs/screenshots/ui-after/` retaken: SC105 and SC205 show a green "On Time" badge, and SC101 shows "Delayed" and "At risk" after the delay.

## P-48 · Passenger languages cut to English and Spanish

| Run | Result | Status |
|---|---|---|
| `tests/test_passenger_i18n.py` (pt/ht cases removed; new `test_t4_removed_languages_are_rejected` for pt and ht) | 19 passed | Pass |
| Full suite | **200 passed in 84.30 s** (202 before, minus 4 pt/ht cases, plus 2 new) | Pass |

Screenshots in `docs/screenshots/ui-after/` retaken; the switcher lists English and Español only.

## P-49 · Spanish kept in the code but not offered

| Run | Result | Status |
|---|---|---|
| `tests/test_passenger_i18n.py` (Spanish switched on by a fixture) plus new `tests/test_passenger_language_default.py` (4 tests) | 23 passed | Pass |
| Full suite | **204 passed in 82.62 s** | Pass |

Screenshots in `docs/screenshots/ui-after/` retaken: the passenger top bar has no language switcher, and the Spanish screenshot (11) is skipped and removed.

## P-50 · "On Time" label on the crew pages

| Run | Result | Status |
|---|---|---|
| `tests/test_crew.py` with the new `test_crew_pages_show_on_time_flights_as_a_green_on_time_badge` | 32 passed | Pass |
| Full suite | **205 passed in 84.90 s** | Pass |


## P-60 Actual Mac startup verification (2026-12-08)

Machine: Darwin 27.2.0 arm64 (Apple Silicon); Python 3.12.13. Started from a clean original clone, then fast-forwarded main to b8a5bcc. The local instance directory was empty before startup. No existing database was reset. No source implementation change was needed.

| Check | Command / action | Actual result |
|---|---|---|
| Script syntax/help | `bash -n run.sh`; `./run.sh --help` | Both succeeded; script is executable |
| Environment | `.venv/bin/python --version`; `.venv/bin/python -m pip check` | Python 3.12.13; no broken requirements |
| Current complete suite | `.venv/bin/python -m pytest -q` | **205 passed in 29.48s** |
| Port availability | `lsof -nP -iTCP:5000 -sTCP:LISTEN` | macOS Control Center owns port 5000; use 5050 on this machine |
| Actual script startup | `./run.sh --port 5050` | Pinned-dependency installation step succeeded, synthetic database seeded and Flask started with debug off at 127.0.0.1:5050 |
| Live login page | HTTP GET `/login` | 200; expected login heading and CSRF token present |
| Live authenticated dashboard | Cookie-aware HTTP client posts synthetic dispatcher credentials and CSRF token | Login redirects to dispatcher dashboard; final response 200 includes SC101 and SC105 |
| Seed readback | Read-only SQLite query against instance/skyconnect.sqlite | 3 seeded flights |

The startup/HTTP checks used the actual run.sh server, not only the Flask test client. They did not exercise every browser interaction or repeat the full reservation workflow manually; those are distinct from startup verification. App left running on port 5050 for Amey. README and the stale Mac-test reminder in AGENTS.md were updated locally; no commit or push was requested for this check.


## P-61 Final submission review and Mac performance rerun (2026-12-08)

The application/test tree is unchanged from P-60’s **205 passed in 29.48s** on Python 3.12.13. The same full suite was not repeated for documentation-only changes. Main at b8a5bcc also has successful Windows and Ubuntu CI jobs (Actions 48010861696).

`.venv/bin/python -m scripts.t8_performance` used a disposable SQLite database and loopback server on this Mac: recipients [(9001,), (9004,)] committed and visible within **0.001125 s**; **200/200** valid HTTP responses, all within three seconds; nearest-rank p95 **0.000610 s**, maximum **0.007286 s**. Both notice and request checks returned PASS. This new local sequential run is separate from the three historical T8 runs in the PDF and does not measure concurrent load.

All 34 final PDF pages were text-reviewed and rendered for a layout check; section starts and assigned-section claims were checked against the source/evidence. Documentation links/artifacts, backlog/staffing/budget arithmetic and `git diff --check` were checked. The final PDF and application code were left unchanged. See docs/submission_review_amey.md for the recommendation and external submission actions.
