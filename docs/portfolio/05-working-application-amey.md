# 5. Working application: Amey’s contribution

*Draft contribution by Amey Malhotra, 2026-12-03. Konner compiles the complete section. Evidence: [test results](../test_results.md), [P-18](../prompts/P-18-identity-dispatch.md), [P-19](../prompts/P-19-original-clone-continuation.md), and [run instructions](../../README.md).*

My assigned implementation covers identity and security, dispatcher flight delays, and the reservation simulator. SkyConnect runs locally using Python 3.12, Flask, server-rendered Jinja templates and SQLite. All demonstration accounts and records are synthetic. The prototype retains the Assignment 3 capability boundaries within one application, as described by AD-09.

## Implemented behavior and evidence

| Capability | Behavior in the local implementation | Evidence and limits |
|---|---|---|
| Login and logout | Credentials are checked against Werkzeug password hashes; successful login creates a session and redirects to the role’s home page; logout clears the session | T1 exercises all three seeded roles. Reaching a passenger or scheduler home page does not establish completion of that role’s workflow |
| Account lockout | Five failed attempts lock an account for 15 minutes; unknown users, wrong passwords and locked accounts receive a generic error; failures create LoginFailed audit events | T2 checks lockout, expiry and hashing |
| Authorization and CSRF | Server-side role checks protect dispatcher actions; actor identity comes from the session; forms include CSRF tokens | T6 checks that passengers cannot record delays or toggle the outage and that missing CSRF is rejected |
| Dispatcher dashboard | Lists flights for the current UTC date; accepts a total delay in minutes and a reason; shows estimated departure and an at-risk label for delayed flights | Invalid inputs are rejected; a stale submitted version returns 409. Automatic refresh and crew-rest-based risk detection are not demonstrated |
| Audited delay | Records the flight change and FlightDelayed in one transaction and publishes after commit | A 180-minute SC101 delay persists with its full audit payload through a fresh app connection; injected audit failure rolls the flight change back and retry succeeds once |
| Reservation simulator | Dispatcher can enable or disable an in-memory outage; reservation_rebook returns unavailable during the outage and confirmed after recovery for the tested valid request | Adapter checks preserve every booking, seat count and flight version. It simulates the provider response and does not execute a passenger booking transaction. The switch resets when the app restarts |

The latest recorded full run was `.venv/bin/python -m pytest -q`: **85 passed in 4.24 seconds**, using Python **3.12.13** and all applicable pinned dependencies, on 2026-12-03. The 11 identity/dispatch cases are included in that total. This is separate from the earlier 83-test run that used copied dependencies. These are automated Flask test-client checks against disposable databases, not a completed browser rehearsal or proof that every acceptance requirement passes.

## Demonstrating this contribution

Follow the README setup and seed/reset instructions using a disposable demo database. Keep the development sign-in shortcut disabled. Sign in at `/login` as `dana.ops@example.test` with the synthetic password `SkyConnect-demo`, open the dispatcher dashboard, and record a total delay of 180 minutes for SC101 with a fictional weather reason. The dashboard should show the new estimate and at-risk status, and the audit view should show FlightDelayed. Submit a negative delay or omit the reason to demonstrate rejection without a saved update. A passenger login can demonstrate that dispatcher actions return 403.

The automated outage check toggles `/dispatch/reservation-outage` through the dispatcher session and calls `app.dispatch.api.reservation_rebook(1, 105, "req-1")` directly. It confirms unavailable during outage, confirmed after recovery, and unchanged bookings and seats. There is currently no verified passenger UI path for this demonstration.

## Pending passenger verification

Passenger notification, alternative selection, rebooking, confirmation and passenger-facing outage behavior remain **pending verification**. The available passenger module is a placeholder. Nicholas’s handler must subscribe to FlightDelayed in `app/passenger/__init__.py:init_app`; the committed event supplies the flight id, updated estimate, status and delay minutes. His rebooking route must enforce booking ownership, seat availability, request id and version, call the reservation adapter, and own the atomic booking and seat updates. Friendly outage messaging, failure audit, duplicate-request handling and successful confirmation must then be tested end to end. The 85 passing tests do not establish completion of Workflow A or the team’s minimum complete-workflow demonstration.
