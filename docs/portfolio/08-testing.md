# 8. Testing

*Draft by Nicholas. Evidence reviewed through 2026-12-05.*

The assignment requires T1–T8. T9 and T10 cover the crew workflow. The team used synthetic users and disposable SQLite databases. Amey’s identity and dispatch suite passed on the integrated main branch (85 tests on Windows). Nicholas’s passenger branch passed 89 tests before the T8 push. These totals describe separate checkouts. T8 ran separately over loopback HTTP. [Project test plan](../../PROJECT_PLAN.md#draft-test-plan-part-6) · [Main-branch test log](https://github.com/lol-ye/skyconnect/blob/fd8cbd32070d73cd5ec3ce4b715841339452ad9b/docs/test_results.md) · [Passenger-branch test log](../test_results.md)

## Required tests

| Test | Requirement | Expected result | Actual result | Status |
|---|---|---|---|---|
| T1 Successful login | REQ-SC-005 | Valid credentials take each seeded role to its home page with a valid session. | Passenger, dispatcher and scheduler signed in through the login form and reached their respective home pages. Logout cleared access to each protected page. | Pass |
| T2 Invalid login and lockout | NFR-SEC-002 | A wrong password gets a generic error. Five failures lock the account for 15 minutes. Only a password hash is stored. | Unknown users and wrong passwords received the same error. After five failures the correct password was denied. The failures were audited, expiry restored access, and the seed verification checked the stored hashes. | Pass |
| T3 Delay, notice and rebooking | REQ-PP-001, REQ-PP-002, REQ-DM-001 | A dispatcher records a delay, every booked passenger gets a notice, and the passenger sees confirmation after rebooking. | Amey’s dispatcher test recorded a 180-minute SC101 delay and one committed FlightDelayed event. In a separate run, a **simulated initial delay** triggered passenger notices. Pat opened the alternatives, used **Amey’s reservation simulator** to rebook onto SC105 and saw the confirmation. Replaying the request preserved both seat counts. | Partial. One walkthrough from the dispatcher UI through passenger confirmation is pending. |
| T4 Invalid input | Validation across modules | Reject a negative delay, past date, unknown flight, unknown crew ID and empty override reason with clear errors and an unchanged database. | Dispatch rejected negative minutes, a past flight date and unknown flight IDs. Schedule and audit data stayed unchanged. The crew ID and override-reason cases await evidence. | Partial |
| T5 Database transaction | REQ-CM-006, REQ-PP-002, AD-08 | Assignment and audit roll back together, retry succeeds once, seat and booking writes roll back together, full flights are rejected, duplicate requests run once and committed rows survive restart. | Injected assignment and booking failures rolled back the corresponding writes. Assignment retry succeeded once. Rebooking rejected a full flight and replayed a duplicate without moving seats twice. A new app read the saved dispatcher delay and audit. Assignment persistence was checked through a new connection. Restart evidence for assignment and rebooking rows remains open. | Partial |
| T6 Authorization | REQ-SC-005 | A passenger gets 403 on scheduler pages and 404 for another passenger’s booking. A dispatcher’s override attempt gets 403 and changes nothing. | Role checks denied scheduler-page access. Accessing another passenger’s alternatives or submitting their rebooking returned 404. The dispatcher-to-override case still needs a response and database comparison. | Partial |
| T7 Failure condition | REQ-FS-005, AD-03, AD-04 | An outage gives a friendly error, preserves the booking and logs the failure. Missing duty history or a check error leaves the assignment pending, offers retry and preserves approved crew. | The reservation outage returned a friendly 503 and recorded RebookingRejected. Pat stayed on SC101 with seats unchanged. Retry succeeded after recovery. Missing history returned unknown at rule level. The scheduler outcomes for both failure cases await evidence. | Partial |
| T8 Performance | NFR-PER-001, NFR-PER-003 | Create a notice within 90 seconds of recording a delay. Answer at least 95% of 200 scripted requests within 3 seconds. | Both dated runs met both targets. Each timed two committed notices and 200 sequential passenger requests. Measurements appear below. | Pass for the measured workload |

### T8 measurements

Pat (booking 1) and Ari (booking 2) both held confirmed bookings on SC101 in the standard seed. When the delay committed, the subscriber created one notice for each booked passenger. The notice time includes reading both committed rows from a separate connection. Pat’s session then made 100 alternating pairs of inbox and alternatives requests. Each response was timed through the complete body and checked for status 200 and expected content. [Benchmark](../../scripts/t8_performance.py)

| Run | Both notices visible within | Sequential requests within 3 s | 95th percentile | Slowest request |
|---|---:|---:|---:|---:|
| P-27 · Dec 4 | 1.287 ms | 200/200 | 1.554 ms | 6.476 ms |
| P-28 · Dec 5 | 1.23 ms | 200/200 | 1.128 ms | 5.88 ms |

## Additional crew tests

| Test | Requirement | Expected result | Actual result | Status |
|---|---|---|---|---|
| T9 Part 117 boundaries | REQ-CM-002, NFR-COM-001 | Evaluate UTC boundary fixtures correctly, block approval on a violation and alert the scheduler. | A one-minute overlap failed and touching duties passed the overlap check. Rest of 9 h 59 min failed and 10 h passed. Duty of 13 h passed and 13 h 01 min failed. Midnight and offset cases passed. Scheduler blocking and alert evidence is pending. | Partial. Rule-level tests passed. |
| T10 Override | REQ-CM-006, NFR-SAF-001 | Refuse a missing reason, block and audit an illegal override, approve and audit a legal override with user, time and reason, and return 409 for a stale version. | No override acceptance run appears in the reviewed logs. | Pending |

## Evidence needed to finish

- **Amey and Nicholas (T3)** — Record one run on a shared revision from the signed-in dispatcher’s SC101 delay form through both passenger notices and Pat’s SC105 confirmation. Capture the revision, booking and resulting seat counts.
- **Konner and Amey (T4, T6)** — Record invalid crew ID and empty-reason responses, plus a dispatcher’s attempted override. Include the response and before/after database checks for each.
- **Konner (T7, T9, T10)** — Record the scheduler’s pending state, retry message and preserved approved crew for missing history and a check error. Capture a blocked assignment and alert, then the missing-reason, illegal, legal and stale override outcomes with their applicable audit rows.
- **Nicholas (T5)** — Reopen the same disposable database after restarting the app and verify committed assignment, booking, seat and audit state. Amey’s dispatch restart evidence is already recorded.
