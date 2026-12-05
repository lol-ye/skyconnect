# Test results (Part 6)

Fill in from real runs only. Keep failures together with how they were fixed.

## Required tests

| Test | Requirement | Expected | Actual | Pass/Fail |
|---|---|---|---|---|
| T1 Successful login | REQ-SC-005 | Correct credentials take each seeded user to their role's home page with a valid session | Not run yet | — |
| T2 Invalid login and lockout | NFR-SEC-002 | Generic error; 5 failures lock the account for 15 min; only a password hash stored | Not run yet | — |
| T3 Delay → notification → rebook | REQ-PP-001, REQ-PP-002, REQ-DM-001 | Every passenger on the delayed flight is notified; rebooking confirmed and shown | Partial: simulated SC101 delay delivered after commit. Pat can open SC105 from the notice with booking and seats preserved. Rebooking and confirmation verified using Amey’s published simulator. Dispatcher UI integration remains | — |
| T4 Invalid input | Validation | Each invalid input gets a clear error; database unchanged | Not run yet | — |
| T5 Database transaction | REQ-CM-006, REQ-PP-002, AD-08 | Injected failures roll back both writes; duplicates processed once; data survives restart | Partial: the original bus test rolls back an event. P-16 also injects failure between a real assignment insert and its audit, retries once and verifies persistence through a new connection. P-26 verifies passenger seat rollback, retry, full-flight rejection and duplicate submission. A full application restart remains to be exercised. | — |
| T6 Authorization restriction | REQ-SC-005 | Wrong role gets 403; another user's record gets 404 | Partial: wrong role gets a friendly 403 on every page; signed-out users are redirected to login; every route declares its roles. Record-ownership (404) cases not written yet | — |
| T7 Failure condition | REQ-FS-005, AD-03, AD-04 | Friendly message, nothing changed, failure logged; unknown Part 117 result keeps the assignment pending | Partial: server errors show a friendly page with no stack trace; a failing subscriber doesn't undo the change. P-26 also verifies a logged reservation outage with the booking and seats intact, followed by a successful retry. | — |
| T8 Performance | NFR-PER-001, NFR-PER-003 | Notice within 90 s; 95% of requests within 3 s | Latest run (P-28): both SC101 notices visible within 1.23 ms. All 200 sequential requests finished within 3 s, slowest 5.88 ms. Both dated runs appear below. | Pass (local workload) |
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
| 2026-12-03 | Nicholas (Codex) | `.venv/bin/python -m pytest -q` on `nick-passenger-inbox` | 77 passed on both runs | Added three passenger tests for T3 delivery and T6 privacy. Refined the negative control so Ari has no SC101 booking. Disposable manual check returned Pat 1, Ari 0. |
| 2026-12-04 | Nicholas (Codex) | `.venv/bin/python -m pytest -q` on `nick-passenger-inbox` | 85 passed on both runs | Simulated SC101 delay, real SQLite lookup and passenger page. SC105 at 14:00 UTC had 40 seats. Complete database dumps matched before and after viewing. Six empty-result cases and booking access checks passed. |
| 2026-12-04 | Nicholas (Codex) | `.venv/bin/python -m pytest -q` on `nick-passenger-inbox` | 89 passed | P-26 used Amey’s published reservation simulator and a simulated initial SC101 delay. Pat moved to SC105 with 39 seats on each flight. Replay preserved both counts. A fresh outage left Pat on SC101 with 38 and 40 seats respectively. Injecting a booking write failure rolled back the seat transfer. |
| 2026-12-05 | Nicholas (Codex) | P-28, `.venv/bin/python -m pytest -q` | 89 passed in 18.02 s | Rechecked the passenger branch at `631871e`. |
| 2026-12-05 | Nicholas (Codex) | P-29, `.venv/bin/python -m pytest -q` | 89 passed in 5.93 s | Pre-push regression suite. T8 timings below come from the separate benchmark runs. |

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
