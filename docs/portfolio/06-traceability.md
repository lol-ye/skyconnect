# 6. Requirements traceability

*Draft by Konner. **Status as of 2026-11-21**: update the Status and Test / evidence columns as features land, and set final statuses at code freeze. Statuses are reported honestly: Implemented, Partially Implemented or Not Implemented.*

Requirement IDs are from Assignment 1. Architecture components are from Assignment 3, mapped to prototype modules in section 4.

| Requirement ID | Requirement | Feature implemented | Architecture component | Test / evidence | Status |
|---|---|---|---|---|---|
| REQ-CM-002, NFR-COM-001 | Track Part 117 rest compliance and alert before violations occur | Three simplified rules (no overlapping duty; at least 10 h rest before and after; duty period at most 13 h) in one central check. Not yet called from the scheduler's assignment page | Part 117 Compliance Service → `app/compliance/api.py` | T9: 30 boundary tests in `tests/test_compliance.py` (all pass); mutation-tested | Partially Implemented |
| REQ-CM-006, NFR-SAF-001 | Manual override of crew scheduling; override records user, time and reason in the audit log | Audit foundation: every change and its event are committed together; `event_history` is insert-only (database triggers). Override itself not built yet | Override and Audit Service → `app/events.py`, `app/audit/` | `tests/test_events.py`: rollback, insert-only and subscriber tests (all pass). T10 not written yet | Partially Implemented |
| REQ-SC-005, NFR-SEC-002 | Protect passenger and crew personal data; role-based access | Role check on every route; identity from the session only; CSRF on forms. Login, password hashing and lockout not built yet | Identity Service and API gateway → `app/identity/` | `tests/test_app.py`: signed out → login, wrong role → 403, every route declares roles (all pass). T1, T2 not written yet | Partially Implemented |
| REQ-CM-001 | Automated crew scheduling | — | Crew Scheduling Service → `app/crew/` | — | Not Implemented yet |
| REQ-FS-001 | Real-time flight status dashboard | — | Flight Status and Disruption Service → `app/dispatch/` | — | Not Implemented yet |
| REQ-FS-002 | Flag flights affected by an upstream delay or crew rest violation | Delayed flights show "At risk" on the dispatcher dashboard. A FlightDelayed subscriber in the crew module re-checks the flight's approved pilots against the simplified rules; a failed check blocks the assignment and an inconclusive one makes it pending, and the scheduler's flight list marks "Conflict" or "Needs re-check" (P-45) | `app/dispatch/`, event bus, `app/crew/recheck.py` | `tests/test_crew_recheck.py` (6 tests: pass, fail, unknown, untouched, no crew, rollback) | Partially Implemented: re-checks only the delayed flight's own crew, not knock-on flights |
| REQ-PP-001, REQ-DM-001, NFR-PER-001 | Delay notice to passengers within 90 s | — | Notification Service → `app/passenger/` | — | Not Implemented yet |
| REQ-PP-002 | Self-service rebooking | — | Rebooking Service → `app/passenger/` | — | Not Implemented yet |
| REQ-FS-005, NFR-INT-001 | Sabre/Amadeus integration | — | Reservation adapter (AD-04) → simulator in `app/dispatch/` | — | Not Implemented yet |
| NFR-PER-003 | Standard requests answered within 3 s | — | Whole app | — | Not measured yet |
| REQ-PP-004, NFR-USA-002 | Four launch languages | A language switch for the passenger pages (inbox, delay notices, alternatives, confirmation, rebooking errors) with `POST /passenger/language` (P-45). Only English is offered by default: the Spanish translations are kept in `app/passenger/i18n.py` and are switched on with the `PASSENGER_LANGUAGES` setting. Portuguese and Haitian Creole were removed (P-48), and Spanish was switched off (P-49), because nobody had reviewed the machine translations | `app/passenger/i18n.py`, `app/passenger/routes.py` | `tests/test_passenger_i18n.py` (19 tests, with Spanish switched on); `tests/test_passenger_language_default.py` (4 tests: English only by default, Spanish rejected) | Partially Implemented: the mechanism and a tested Spanish translation exist, but the running app offers English only |
| NFR-PER-002 | Dashboard data updates within 5 s | The dispatcher dashboard refreshes its flight table every 4 s without a reload, pausing while the dispatcher types (P-45) | `app/static/dispatch-refresh.js` | `tests/test_dispatch_refresh.py` (6 tests); browser: a delay appeared 3.9 s after it was posted | Partially Implemented: polling, measured once on one machine, not the 95th percentile |
| REQ-CM-005, NFR-REL-003 | Offline crew updates sync later | Out of scope: no mobile crew app in the prototype | Crew app cache and queue (AD-05) | — | Not Implemented |
| REQ-FS-007, NFR-REL-001 | Failover without data loss | Out of scope: runs locally; no cloud deployment | Multi-zone deployment (AD-07) | — | Not Implemented |
| REQ-SC-001, NFR-SEC-001 | PCI DSS compliance for payments | Out of scope: no payments in the prototype | Payment adapter | — | Not Implemented |

## Example trace

**REQ-CM-002** (Assignment 1: "track FAA Part 117 crew rest compliance and generate alerts for rest violations before they occur") → **Part 117 Compliance Service** (Assignment 3, AD-03: a single central check) → **`app/compliance/api.py`**, `check()` and `evaluate()` → **T9**, `tests/test_compliance.py`. For example, `test_rest_before_duty_boundary[9h59]` fails the assignment and `[10h00]` passes it.
