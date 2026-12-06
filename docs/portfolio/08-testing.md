# 8. Testing

*Draft by Nicholas. Evidence reviewed through 2026-12-05.*

The assignment requires T1–T8. T9 and T10 cover the crew workflow. The team used synthetic users and disposable SQLite databases. Amey’s identity and dispatch suite passed on the integrated main branch (85 tests on Windows). Nicholas’s passenger branch passed 89 tests before the T8 push. The combined suite subsequently passed 101 tests. P-35 verified crew restart persistence through the implemented scheduler routes. T8 ran separately over loopback HTTP. [Project test plan](../../PROJECT_PLAN.md#draft-test-plan-part-6) · [Main-branch test log](https://github.com/lol-ye/skyconnect/blob/fd8cbd32070d73cd5ec3ce4b715841339452ad9b/docs/test_results.md) · [Passenger-branch test log](../test_results.md)

## Required tests

| Test | Requirement | Expected result | Actual result | Status |
|---|---|---|---|---|
| T1 Successful login | REQ-SC-005 | Valid credentials take each seeded role to its home page with a valid session. | Passenger, dispatcher and scheduler signed in through the login form and reached their respective home pages. Logout cleared access to each protected page. | Pass |
| T2 Invalid login and lockout | NFR-SEC-002 | A wrong password gets a generic error. Five failures lock the account for 15 minutes. Only a password hash is stored. | Unknown users and wrong passwords received the same error. After five failures the correct password was denied. The failures were audited, expiry restored access, and the seed verification checked the stored hashes. | Pass |
| T3 Delay, notice and rebooking | REQ-PP-001, REQ-PP-002, REQ-DM-001 | A dispatcher records a delay, every booked passenger gets a notice, and the passenger sees confirmation after rebooking. | On combined revision 9554476, Dana submitted the 180-minute SC101 delay in Chrome. Ari and Pat each saw the notice. Pat selected SC105, used Amey’s simulator and saw the booking 1 confirmation. SC101 and SC105 ended at 39 available seats each. The earlier P-26 run used a simulated initial delay. | Pass |
| T4 Invalid input | Validation across modules | Reject a negative delay, past date, unknown flight, unknown crew ID and empty override reason with clear errors and an unchanged database. | Dispatch rejected negative minutes, a past flight date and unknown flight IDs. Schedule and audit data stayed unchanged. P-33 verified that an unknown crew ID and an empty override reason each returned 400 and preserved the database state. | Pass |
| T5 Database transaction | REQ-CM-006, REQ-PP-002, AD-08 | Assignment and audit roll back together, retry succeeds once, seat and booking writes roll back together, full flights are rejected, duplicate requests run once and committed rows survive restart. | Assignment/audit failure rolled back and retry committed once. Seat/booking failure rolled back, a full flight was rejected and a repeated request consumed one seat. A second app process reopened the same database and recovered the approved SC205 assignment, both bookings, 39/39 seats, one confirmed request and identical audit rows. | Pass |
| T6 Authorization | REQ-SC-005 | A passenger gets 403 on scheduler pages and 404 for another passenger’s booking. A dispatcher’s override attempt gets 403 and changes nothing. | Role checks denied scheduler-page access. Accessing another passenger’s alternatives or submitting their rebooking returned 404. P-33 verified that a dispatcher’s override attempt returned 403 with unchanged state. | Pass |
| T7 Failure condition | REQ-FS-005, AD-03, AD-04 | An outage gives a friendly error, preserves the booking and logs the failure. Missing duty history or a check error leaves the assignment pending, offers retry and preserves approved crew. | The reservation outage preserved Pat’s booking and seats and logged the failure. Nicholas’s P-38 check found that missing crew history saved no proposal and that an exception escaping the check returned a 500 page. After the P-40 fix, missing history returns 503 with retry guidance and saves the proposal as pending: not approved, no duty added, with an unknown check row and a Retry check button that re-checks the same row. An error inside the check is also treated as unknown (503, pending). The approved captain stays unchanged. A history-read error during override returns 503, keeps the approved assignment and logs OverrideBlocked. | Pass (P-40) |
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
| T9 Part 117 boundaries | REQ-CM-002, NFR-COM-001 | Evaluate UTC boundary fixtures correctly, block approval on a violation and alert the scheduler. | A one-minute overlap failed and touching duties passed the overlap check. Rest of 9 h 59 min failed and 10 h passed. Duty of 13 h passed and 13 h 01 min failed. Midnight and offset cases passed. On SC205, Jordan’s eight hours of rest produced a blocked assignment, a rule 2 alert and a ComplianceViolationDetected audit row. | Pass |
| T10 Override | REQ-CM-006, NFR-SAF-001 | Refuse a missing reason, block and audit an illegal override, approve and audit a legal override with user, time and reason, and return 409 for a stale version. | In P-33 an empty reason returned 400, an illegal override returned 409 with an OverrideBlocked audit row, a legal override at ten hours of rest produced OverrideApplied, and a stale version returned 409 with unchanged state. | Pass |

The T4–T6 and T9–T10 scheduler results above come from Konner’s P-33 to P-35 runs, and the crew half of T7 from P-40. Crew screenshots remain a demo deliverable. [Team test log](../test_results.md)
