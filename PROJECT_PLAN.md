# SkyConnect Final Project Plan

CSC431/ECE412 final group assignment · Konner Bowles, Nicholas Badilla, Amey Malhotra · Planning baseline 2026-11-21 · Submission status reviewed 2026-12-08 · Due **December 9, 2026**

We are building one local web app with two workflows. The first is a crew scheduler resolving an FAA Part 117 conflict, which is the core we guarantee. The second is passenger rebooking after a dispatcher records a delay. Each of us owns the subsystem we designed in Assignment 2, plus a share of the written deliverables.

**Submission reference:** [SkyConnect Final Portfolio.pdf](SkyConnect%20Final%20Portfolio.pdf) is the compiled final report. This plan retains the original planning baseline and historical checkpoints; final implementation status is in the PDF and the dated test evidence. See [Amey’s final review](docs/submission_review_amey.md).

## What we're building

The prototype has 3 roles and 2 complete workflows, which covers every Part 3 minimum. All data is synthetic, with fictional names and `@example.test` emails.

| Role | Subsystem (A2 owner) | What the role does in the demo |
|---|---|---|
| Dispatcher | Flight Scheduling and Dispatch (Amey) | Views today's flights; records a delay on one flight |
| Passenger | Passenger Portal (Nicholas) | Gets the delay notice, sees alternative flights, rebooks, sees the confirmation |
| Crew scheduler | Crew Management (Konner) | Assigns pilots, sees Part 117 conflicts, replaces crew or overrides with a reason |

**Workflow B, crew conflict (the core, built first).** The steps are:

1. The scheduler assigns a pilot.
2. The Part 117 check runs.
3. If there is a conflict, it is detected and the scheduler is alerted.
4. The scheduler picks a replacement, or overrides with a reason.
5. The change is checked again.
6. The event is recorded in the audit log.

Covers REQ-CM-001, REQ-CM-002, REQ-CM-006, NFR-COM-001 and NFR-SAF-001.

**Workflow A, passenger rebooking.** The steps are:

1. The dispatcher records a delay.
2. Passengers on that flight are notified in the app.
3. Alternative flights are listed.
4. The passenger rebooks.
5. The seat count and the booking update in one database transaction.
6. A confirmation appears.

Covers REQ-FS-001, REQ-PP-001, REQ-DM-001 and REQ-PP-002.

The Part 117 check uses three simplified rules. They are labelled "simplified" in the app and in the portfolio:

1. A pilot cannot have two duty periods that overlap.
2. A pilot needs at least 10 consecutive hours of rest before a duty period (14 CFR 117.25(e)).
3. A flight duty period is capped at 13 hours. The real cap is 9 to 14 hours, set by Table B according to start time and number of segments.

Part 117 covers pilots only, so the crew we seed are captains and first officers. Flight attendants fall under different rules. All times are stored and compared in UTC.

**Scope tiers**

- **Core (guaranteed, built first):**
  - login with hashed passwords
  - roles enforced on the server
  - Workflow B end to end
  - input validation
  - friendly error handling
  - an audit log stored in the database

  The dispatcher and scheduler roles alone meet the two-role minimum.
- **Planned (committed, but dropped at checkpoint 2 if we are behind):** Workflow A end to end, with the passenger role.
- **Stretch (only after checkpoint 3):**
  - a delay automatically re-checks the delayed flight's crew, which links Workflow A to Workflow B
  - a language switch for English and Spanish (REQ-PP-004; built with four languages in P-45, cut to two in P-48; Spanish kept in the code but switched off by default in P-49)
  - auto-refresh on the dispatcher dashboard (NFR-PER-002)
- **Out of scope** (marked Not Implemented in the traceability matrix, with reasons):
  - offline crew sync (REQ-CM-005)
  - real Sabre, Amadeus and ACARS connections, which are simulated instead
  - failover (REQ-FS-007)
  - payments (REQ-SC-001)
  - cloud deployment

**If Workflow A is dropped at checkpoint 2:**
- Nicholas moves to the database and to crew-side testing (T5, T7 and T8 on the crew path).
- The REQ-PP rows in the matrix become Not Implemented, with the reason.
- The demo skips its passenger steps (see the notes under the demo script).

## How it fits together

```mermaid
flowchart TB
  DU([Dispatcher]) --> ID
  PU([Passenger]) --> ID
  SU([Crew scheduler]) --> ID
  ID["Identity and security · Amey<br/>login, password hashing, lockout, role check on every route, CSRF"]
  ID --> DSP
  ID --> PAS
  ID --> CRW
  DSP["Dispatch · Amey<br/>flight list, record a delay, at-risk flag"]
  PAS["Passenger · Nicholas<br/>delay notices, alternatives, rebook and confirm"]
  RES["Reservation sim · Amey<br/>stands in for Sabre, outage switch for failure tests"]
  CRW["Crew and Part 117 · Konner<br/>pilot assignment, 3 simplified rules, override with reason"]
  PAS -- rebook --> RES
  DSP -- FlightDelayed --> BUS
  CRW -- check and override events --> BUS
  BUS -- notify passengers --> PAS
  BUS -.->|"re-check crew (stretch)"| CRW
  BUS["Event bus, in-process · Konner<br/>each change and its event row are saved in one transaction, then published"]
  BUS -- every event kept --> DB
  DB[("SQLite database · Nicholas<br/>each module owns its tables; event_history is insert-only")]
  classDef amey fill:#dcf3e8,stroke:#1a9e6a,color:#111
  classDef nic fill:#fde7dc,stroke:#e2622b,color:#111
  classDef kon fill:#dfeafb,stroke:#2f6fd6,color:#111
  class ID,DSP,RES amey
  class PAS,DB nic
  class CRW,BUS kon
```

Each box is one module from Assignment 3. Its colour and label show who builds it: green for Amey, orange for Nicholas, blue for Konner. Solid arrows are the planned path. The dashed arrow is the stretch item that links the two workflows.

## Stack and design changes

The recommended stack is **Python 3.12, Flask, SQLite and pytest**, with pages rendered on the server using Jinja templates. It runs on Windows and Mac with one virtual environment and no database server. A fresh clone should be running in under five minutes.

- Server-rendered pages keep every rule on the server. Assignment 3 calls for thin clients with rules enforced on the server, and the grader will test exactly that.
- The building blocks come with the stack:
  - `sqlite3` is part of Python
  - Werkzeug supplies password hashing
  - Flask-WTF supplies CSRF protection
  - the Flask test client lets pytest drive whole workflows
- AI tools generate Flask code reliably, so there is less to debug.
- If the team prefers JavaScript, the equivalent stack is Express, better-sqlite3, EJS and Jest with Supertest. We decide at kickoff and do not switch afterwards.

The prototype keeps the Assignment 3 boundaries but simplifies the infrastructure:

| Original design (A3) | Problem in a local prototype | Change | Reason |
|---|---|---|---|
| Six separately deployed microservices (AD-01) | Too much operational work for 3 people running locally | One Flask app with one module per A3 service. No module reads another module's tables. | Keeps the service boundaries and runs with one command. Modules could be split into services later. |
| Redundant event broker (AD-02) | No broker available locally | An in-process publish/subscribe bus. Each change and its event_history row are saved in one transaction, then published. | Keeps the fan-out design from A3 section 6.3 without extra infrastructure |
| Managed relational database, replicated across zones (AD-07, AD-08) | Cloud deployment is not required | One SQLite file. Each module owns its own tables. | Still ACID, which the transaction tests need |
| Real Sabre, Amadeus and ACARS adapters (AD-04) | No vendor access | A simulated reservation adapter with an "outage" switch | Lets us demo failure isolation and test T7 |
| Separate data warehouse | Out of scope for the prototype | Reports are queries on event_history | The prototype doesn't need historical analytics |

Only the first two rows change an architectural decision. We add one decision-log entry, **AD-09: the prototype runs as a modular monolith with an in-process event bus**. It replaces AD-01, AD-02, AD-06 and AD-07 for the prototype only.

## Who owns what

Each of us builds the subsystem we designed in Assignment 2, from screen to database to tests, plus one shared foundation piece. There are no required code reviews: anyone can commit and push to `main`. So that anyone can explain any part at the demo, each of us walks through a slice we didn't build at rehearsal.

**Application**

| Area | Owner | What it includes |
|---|---|---|
| Platform | Konner | Repo, app skeleton, module layout, event bus, event_history and audit |
| Identity and security | Amey | Login and logout, password hashing, sessions, lockout after 5 failures, role checks, CSRF |
| Database | Nicholas | Schema, synthetic seed data, a one-command reset script, the transaction tests |
| Dispatch module | Amey | Flight list, record a delay, at-risk flag, simulated reservation adapter with an outage switch |
| Passenger module | Nicholas | Notification inbox, alternative flights, rebooking, confirmation, language switch (stretch) |
| Crew, compliance and override modules | Konner | Pilot assignment, the three Part 117 rules, conflict alerts, replacement, override with a reason |

**Portfolio and deliverables**

| Portfolio section | Assignment part | Owner | Reviewer |
|---|---|---|---|
| 1. Executive summary (written last) | Part 12 | Konner | Amey |
| 2. SkyConnect problem | Part 12 | Konner | Amey |
| 3. Key requirements | Part 12 | Nicholas | Konner |
| 4. Final architecture and database (AD-09, ERD) | Part 4 | Konner (architecture), Nicholas (ERD) | Amey |
| 5. Working application, README and run instructions | Parts 2–3 | Konner compiles; each person writes their own slice | Amey |
| 6. Implementation traceability matrix | Part 4 | Konner | Amey |
| 7. AI development process: 8–12 prompts, 3–5 screenshots | Part 5 | Amey | Nicholas |
| 8. Testing | Part 6 | Nicholas | Konner |
| 9. AI problems found and corrected (at least 1 from each person) | Part 7 | Nicholas | Konner |
| 10. Product backlog | Part 8 | Amey | Nicholas |
| 11. Sprint plan and timeline | Parts 9–10 | Amey | Nicholas |
| 12. Staffing and budget | Part 11 | Amey | Nicholas |
| 13. Feedback and improvements (each person covers their own A1–A3 sections) | Part 1 | Nicholas | Konner |
| 14. Lessons learned (a paragraph from each person) | Part 12 | Amey | Nicholas |
| 15. AI development declaration | Required | Amey | Nicholas |
| Final edit, PDF, editable diagrams, Teams backup | Submission | Konner | Everyone |
| Peer evaluation | Individual | Each person, separately | — |

**Estimated hours (AI-assisted)**

| Person | Build | Writing | Demo prep | Total |
|---|---|---|---|---|
| Konner | 16 h (platform 4, crew 12) | 9 h (sections 1, 2, 4, 5, 6, final edit) | 2 h | 27 h |
| Nicholas | 16 h (database 5, passenger 11) | 8 h (sections 3, 8, 9, 13, ERD) | 2 h | 26 h |
| Amey | 13 h (identity 5, dispatch 8) | 10 h (sections 7, 10–12, 14, 15) | 2 h | 25 h |

Everyone logs their own prompts, writes the tests for their own slice, and records any AI mistakes they find there. Anyone who finishes early takes a stretch item from the scope tiers.

## Working agreement

At kickoff we agree on the schema, the routes, the module interfaces, the event names and the repo layout, before anyone prompts for code. After that each person can build their slice without waiting on the others. Anyone who changes one of these contracts later says so in Teams before pushing.

**Shared schema (draft, to confirm at kickoff; all times in UTC)**

| Table | Owning module | Key columns |
|---|---|---|
| `users` | identity | id, email (unique), password_hash, role (passenger, dispatcher, scheduler), display_name, preferred_language, failed_logins, locked_until |
| `flights` | dispatch | id, flight_number, origin, destination, sched_dep, sched_arr, est_dep, status (scheduled, delayed, cancelled), seats_total, seats_available, version |
| `bookings` | passenger | id, user_id, flight_id, status (confirmed, rebooked, cancelled), version |
| `rebooking_requests` | passenger | id, request_id (unique, blocks double submits), booking_id, from_flight_id, to_flight_id, status (pending, confirmed, rejected), created_at |
| `notifications` | passenger | id, user_id, flight_id, message, created_at, read_at |
| `crew_members` | crew | id, employee_no, name, role (captain, first_officer), home_base |
| `crew_assignments` | crew | id, crew_id, flight_id, assigned_role, assignment_start, assignment_end, status (proposed, pending, approved, blocked), approved_by, approved_at, version |
| `duty_periods` | crew | id, crew_id, duty_start, duty_end, source (seed, or the assignment_id that created it) |
| `compliance_checks` | compliance | id, assignment_id, crew_id, result (pass, fail, unknown), rule, details, checked_at |
| `event_history` | audit | id, event_id (unique), type, entity, entity_id, actor_user_id, old_value, new_value, reason, outcome, occurred_at. Rows are only ever inserted, never updated or deleted. |

`crew_assignments`, `duty_periods` and `compliance_checks` follow the sample schema and notes in Assignment 3 section 5.1. Rest is measured between duty periods, not between flights. An approved assignment adds its duty period, compliance check and audit row in the same transaction. A denied attempt keeps the last approved crew and still records its check and audit row. The `version` columns stop a stale form from overwriting a newer change.

**Routes (draft, to confirm at kickoff)**

The signed-in user's id and role always come from the session. A route never trusts a user id or crew id sent in the request as the actor.

| Method and path | Allowed role | Input | Purpose |
|---|---|---|---|
| `POST /login`, `POST /logout` | anyone / signed in | email, password | Start or end a session |
| `GET /dispatch/flights` | dispatcher | — | Today's flights and their status |
| `POST /dispatch/flights/<flight_id>/delay` | dispatcher | minutes, reason | Record a delay and publish FlightDelayed |
| `POST /dispatch/reservation-outage` | dispatcher | on or off | Demo switch for the failure test |
| `GET /passenger/inbox` | passenger | — | The passenger's own notifications |
| `POST /passenger/language` | passenger | lang (en; es only when `PASSENGER_LANGUAGES` enables it) | Set the passenger pages' language for the session (added in P-45, stretch item REQ-PP-004; Portuguese and Haitian Creole removed in P-48; Spanish switched off by default in P-49) |
| `GET /passenger/bookings/<booking_id>/alternatives` | passenger (own booking only) | — | Alternative flights |
| `POST /passenger/bookings/<booking_id>/rebook` | passenger (own booking only) | to_flight_id, request_id, version | Rebook in one transaction |
| `GET /crew/flights/<flight_id>` | scheduler | — | Current assignment, check results and alerts |
| `POST /crew/flights/<flight_id>/assignments` | scheduler | crew_id | Propose an assignment and run the Part 117 check |
| `POST /crew/assignments/<assignment_id>/override` | scheduler | replacement crew_id (may be the same pilot), reason, version | Replace or override, then re-check |
| `GET /audit` | scheduler, dispatcher | filters | Read-only view of event_history |

**Response codes.** Every error is shown as a friendly page or form message, never a stack trace.

| Code | When |
|---|---|
| 302 to `/login` | Not signed in |
| 400 | Invalid or malformed input. The form is shown again with field errors, and nothing is saved. |
| 403 | Signed in with the wrong role |
| 404 | The record doesn't exist or belongs to someone else. The response doesn't reveal which. |
| 409 | A Part 117 conflict, a full flight, or a stale version (the record changed after the form loaded) |
| 503 | The reservation system or the compliance check is unavailable. Nothing is changed. |

**Module interfaces.** Each of these lives in the module's `api.py`.

- `compliance.check(crew_id, duty_start, duty_end)` returns a result of `pass`, `fail` or `unknown`, plus the rule and an explanation. `unknown` means duty history is missing or the check failed. It leaves the assignment pending with a retry message and is never treated as a pass.
- `events.publish(type, entity, entity_id, actor_user_id, data)` runs inside the caller's transaction. `events.subscribe(type, handler)` registers a subscriber.
- `reservation.rebook(booking_id, to_flight_id, request_id)` returns `confirmed`, `rejected` or `unavailable`.
- `identity.require_role(*roles)` is a decorator that goes on every route.

**Events:** FlightDelayed, PassengerNotified, RebookingConfirmed, RebookingRejected, ComplianceViolationDetected, CrewAssignmentApproved, OverrideApplied, OverrideBlocked, LoginFailed. Every event carries event_id, type, entity id, actor and a UTC timestamp.

**Code rules**
- Every SQL query is parameterized.
- Every route declares the roles allowed to use it.
- A module calls another module only through events or that module's `api.py`. It never reads another module's tables.

**Repo layout**

```
skyconnect/
  PROJECT_PLAN.md          this plan
  README.md                setup, seed/reset, run and test commands
  requirements.txt         pinned versions
  app/
    __init__.py            app factory, registers the modules
    events.py              in-process event bus (Konner)
    db.py, schema.sql, seed.py   (Nicholas)
    identity/              login, sessions, roles (Amey)
    dispatch/              flights, delays, reservation adapter (Amey)
    passenger/             notifications, rebooking (Nicholas)
    crew/ compliance/ audit/     (Konner)
    templates/ static/
  tests/                   one test file per module
  docs/
    prompt_log.md  ai_issues.md  test_results.md
    screenshots/  diagrams/
```

**Git rules**

- Private GitHub repo. Anyone can commit and push directly to `main`; no pull requests or reviews are required.
- Run `pytest` before pushing, and push only when every test passes.
- Pull before you start working (`git pull`) to avoid conflicts. Branches are optional, for bigger experiments.
- `schema.sql` belongs to Nicholas. If someone else has to change it while he's away, mark the change in the file and tell him in Teams.
- Commit messages start with the ID of the prompt they came from, for example `P-07: add rebooking transaction`. This links code to the prompt log, which supports Part 5.

**Logs we keep in `docs/` from day one**

- `prompt_log.md`: ID, date, person, tool, the exact prompt, its purpose, and the result or change. Take a screenshot whenever a prompt produces something worth showing.
- `ai_issues.md`: date, person, problem, why it mattered, the corrective prompt or action, the result, and the commit with the fix. Record only real issues, at the moment you find them.
- `test_results.md`: filled in as tests are run, including failures and their fixes.
- Daily two-line check-in in Teams: what I finished, what I'm doing next, and anything blocking me.

## Schedule

The foundation must be done before Thanksgiving. The remaining checkpoints count back from the due date, D, which we still need to confirm. A checkpoint counts as met only when its "done when" column is true for the whole team.

| When | Checkpoint | Done when | Lead |
|---|---|---|---|
| 2026-11-22 | 0. Kickoff call (45 min) | Scope, stack, schema, routes, events and ownership agreed. Repo created. Everyone has access and has run the empty app. | Konner |
| 2026-11-25 | 1. Foundation | The app runs on all 3 laptops from the README. Schema and seed data load. All 3 roles can log in. Each module has an empty page. The first prompt-log entries exist. | Each owner |
| Nov 26–29 | Thanksgiving | Optional work on your own slice; no merges expected | — |
| D − 10 days | 2. Workflows end to end | Required: Workflow B runs through the UI on seed data, and its happy path has an automated test. Workflow A must reach the same state, or we drop it here. | Konner, Nicholas |
| D − 7 days | 3. Hardened, scope frozen | Validation, error messages, server-side role checks and the reservation outage switch all work. All 10 planned tests exist. Stretch items can start now, and only if there is spare time. | Amey |
| D − 4 days | 4. Code freeze, portfolio draft | Every portfolio section is drafted and traceability statuses are final. The dev sign-in shortcut (`app/devtools.py`) is removed. After this point only bug fixes are merged. | Konner |
| D − 3 days | Mac/Linux start script | Add `run.sh` (the Mac/Linux version of `run.ps1`) and test it from a fresh clone | Konner |
| D − 2 days | 5. Demo rehearsal | Each of us runs the demo script once. A backup screen recording is saved. The seed reset works. | Everyone |
| D − 1 day | 6. Submit | PDF, source code, README, diagrams, backlog, timeline, budget and AI declaration uploaded, with a copy saved in Teams. Each person submits their own peer evaluation. | Konner |

If the due date is before December 7, D − 10 falls inside Thanksgiving. In that case we merge checkpoints 1 and 2 and drop every stretch item.

## Demo script

The demo hits all 8 required items in about 10 minutes, and each person presents their own slice. Run `flask --app app reset-db` first so the data starts the same every time. The accounts and flights below are synthetic examples to put in the seed data.

1. **Login (Amey).** Log in as passenger `pat.rivera@example.test` with a wrong password. The app shows "Email or password is incorrect" and doesn't say which one was wrong. Then log in correctly. *Demo item 1.*
2. **Second role (Amey).** In a private window, log in as dispatcher `dana.ops@example.test`. Try to record a delay of −30 minutes, and the app rejects it with a message. Then record a 3-hour delay on SC101, Miami to Atlanta. *Items 2 and 6.*
3. **Passenger workflow (Nicholas).** Pat's inbox shows the delay notice. Pat opens the alternatives, picks SC105 and gets a confirmation. Show the database: the booking moved, SC105's free seats dropped by 1, and event_history has new rows. *Items 3 and 4.*
4. **Authorization (Amey).** As Pat, open the scheduler page by typing its URL. It returns 403. Change the booking ID in the URL to another passenger's booking, and it returns 404. *Item 5.*
5. **Failure handling (Nicholas).** Dana turns on the reservation-system outage switch. Pat's next rebooking shows "Reservation system unavailable — your original booking is unchanged," and the database confirms nothing changed. *Item 6.*
6. **Crew workflow (Konner).** Log in as scheduler `sam.sched@example.test` and assign First Officer Jordan Lee to SC205 after only 8 hours of rest:
   - The Part 117 check flags rule 2.
   - An override without a reason is refused.
   - An override with a reason is still blocked, because it breaks a legal limit, and the attempt is logged.
   - Picking the suggested compliant pilot gets approved, and the audit log shows every step.
7. **Persistence (Konner).** Stop the server with Ctrl+C, start it again and reload. The approved assignment, the blocked attempt and every audit row are still there. *Item 4.*
8. **Traceability (Konner).** Open the matrix, follow REQ-CM-006 to the override code, and run its test. *Item 7.*
9. **An AI mistake and its fix (whoever found it).** Show one entry from `ai_issues.md`: the bad output, the corrective prompt, and the test that now proves the fix. *Item 8.*

**If Workflow A was dropped:**
- Skip step 3.
- In step 4, the dispatcher sends a request to the scheduler's override route and gets 403.
- In step 5, remove Jordan Lee's seeded duty history. The proposal then stays pending with a retry message (T7).

At rehearsal, each person also walks through one slice they did not build, because the grader may ask anyone about any part.

## Draft: implementation traceability matrix (Part 4)

Each row's status is the status we are aiming for. Konner updates the column to match what actually ships at checkpoint 4. Being honest about Partial and Not Implemented earns more credit than overclaiming.

| Requirement ID | Requirement | Feature implemented | Architecture component | Test / evidence | Target status |
|---|---|---|---|---|---|
| REQ-SC-005, NFR-SEC-002 | Protect PII; role-based access | Login, hashed passwords, lockout, role checks on every route | Identity module (A3 Identity Service) | T1, T2, T6 | Implemented |
| REQ-CM-001 | Automated crew scheduling | Assignment, plus a suggested compliant replacement | Crew module | T9 | Partially Implemented: no full schedule optimizer |
| REQ-CM-002, NFR-COM-001 | Part 117 check before approval | Three simplified rules run on every assignment; boundary-tested | Compliance module (Part 117 Compliance Service) | T9 | Partially Implemented: 3 simplified rules |
| REQ-CM-006, NFR-SAF-001 | Manual override with audit; no bypass of legal limits | Override requires a reason, is re-checked, and is logged | Audit module (Override and Audit Service) | T5, T10 | Implemented |
| REQ-FS-001 | Real-time flight status dashboard | Dispatcher flight list with delay entry | Dispatch module (Flight Status and Disruption Service) | T3 | Partially Implemented: one hub, simulated data |
| REQ-FS-002 | Flag flights affected by a delay | At-risk flag set on FlightDelayed | Dispatch module and event bus | T3 | Partially Implemented |
| REQ-PP-001, REQ-DM-001, NFR-PER-001 | Delay notice within 90 s | In-app notification created by a FlightDelayed subscriber | Passenger module (Notification Service) | T3, T8 | Partially Implemented: in-app only, no SMS or push |
| REQ-PP-002 | Self-service rebooking | Alternatives list, rebook, confirmation | Passenger module (Rebooking Service) | T3, T5 | Implemented |
| REQ-FS-005, NFR-INT-001 | Sabre/Amadeus integration | Simulated reservation adapter with an outage switch | Dispatch module adapter (A3 AD-04) | T7 | Partially Implemented: simulated |
| NFR-PER-003 | Standard requests answered within 3 s | Timed with a simple load script | Whole app | T8 | Implemented (measured) |
| REQ-PP-004, NFR-USA-002 | Four launch languages | Language switch on passenger pages | Passenger module | Manual check | Stretch; otherwise Not Implemented |
| REQ-CM-005, NFR-REL-003 | Offline crew sync | — | Crew app cache (A3 AD-05) | — | Not Implemented: no mobile app in prototype |
| REQ-FS-007, NFR-REL-001 | Failover without data loss | — | Multi-zone deployment (A3 AD-07) | — | Not Implemented: cloud deployment not required |
| REQ-SC-001, NFR-SEC-001 | PCI DSS for payments | — | Payment adapter | — | Not Implemented: no payments in the prototype |

If Workflow A is dropped, the REQ-PP and REQ-DM rows change to Not Implemented, with the reason.

Every material deviation from Assignment 3 is recorded as **Original design → Problem encountered → Change made → Reason**, as in the table under "Stack and design changes".

## Draft: test plan (Part 6)

T1 to T8 are the eight tests the assignment requires; T9 and T10 cover the crew workflow. Every test except T8 runs automatically in `pytest` using the Flask test client. Fill in the last two columns from real runs, and keep any failures together with how they were fixed.

| Test | Requirement | Expected result | Level | Owner | Actual result | Pass/Fail |
|---|---|---|---|---|---|---|
| T1 Successful login | REQ-SC-005 | Correct credentials take each seeded user to their role's home page with a valid session | Functional | Amey |  |  |
| T2 Invalid login and lockout | NFR-SEC-002 | A wrong password gets a generic error. 5 failures lock the account for 15 min. The database holds only a password hash. | Functional, non-functional | Amey |  |  |
| T3 Delay → notification → rebook | REQ-PP-001, REQ-PP-002, REQ-DM-001 | Every passenger on the delayed flight gets a notice. The rebooking is confirmed and shown. | Acceptance | Nicholas |  |  |
| T4 Invalid input | Validation (all modules) | A negative delay, a past date, an unknown flight, an unknown crew ID or an empty override reason each get a clear error, and the database is unchanged | Functional | Amey |  |  |
| T5 Database transaction | REQ-CM-006, REQ-PP-002, AD-08 | Inject a failure between the assignment write and the audit write: both roll back, and a retry succeeds once. Inject a failure between the seat update and the booking update: both roll back. Rebooking onto a full flight is rejected. The same request submitted twice is processed once. Committed rows survive an app restart. | Functional | Nicholas |  |  |
| T6 Authorization restriction | REQ-SC-005 | A passenger gets 403 on scheduler pages and 404 on another passenger's booking. A dispatcher's request to the scheduler's override route gets 403 and changes nothing. | Functional | Amey |  |  |
| T7 Failure condition | REQ-FS-005, AD-03, AD-04 | During a reservation outage the user sees a friendly message, the booking is unchanged and the failure is logged. If duty history is missing or the Part 117 check errors, the assignment stays pending with a retry message, and the existing approved crew is untouched. | Functional | Nicholas |  |  |
| T8 Performance | NFR-PER-001, NFR-PER-003 | A notice is created within 90 s of the delay being recorded. 95% of 200 scripted requests are answered within 3 s. | Non-functional | Nicholas |  |  |
| T9 Part 117 boundaries | REQ-CM-002, NFR-COM-001 | Every rule is tested just below, exactly at, and just above its limit, using UTC fixtures (below). A violation blocks approval and alerts the scheduler. | Functional | Konner |  |  |
| T10 Illegal override blocked | REQ-CM-006, NFR-SAF-001 | An override without a reason is refused. One that breaks a rule is blocked and logged with user, time and reason. A legal override is approved and logged. A stale form (old version) gets 409. | Acceptance | Konner |  |  |

**T9 boundary fixtures**

| Rule | Fails | Passes |
|---|---|---|
| 1. No overlapping duty | The new duty period starts 1 minute before the previous one ends | The new duty period starts exactly when the previous one ends (test with rule 2 isolated) |
| 2. At least 10 h rest | 9 h 59 min of rest | Exactly 10 h 00 min, and 10 h 01 min |
| 3. Duty period of at most 13 h | 13 h 01 min | Exactly 13 h 00 min, and 12 h 59 min |
| Time handling | — | A rest period that crosses midnight UTC is measured correctly |

The acceptance tests (T3, T10) are written as Given / When / Then scenarios taken from the Assignment 2 sequence diagrams. The happy path and each `alt` branch become one scenario, so the tests trace straight back to the use cases.

## Draft: prompts and AI mistakes (Parts 5 and 7)

Between us, the prompt log has to cover all eight areas Part 5 lists. Each person owns the areas they will prompt for anyway. At the end we choose the best 9 or 10 prompts, about 3 from each person, plus 4 screenshots: one from each person and one before-and-after of a fix.

| Part 5 area | Owner | Prompt to keep |
|---|---|---|
| Initial application setup | Konner | App skeleton with one module per A3 service |
| UI / wireframes | Amey | Wireframes for the login, dispatcher, passenger and scheduler pages |
| Database generation | Nicholas | `schema.sql` and seed data from the agreed table |
| Authentication | Amey | Login, hashing and lockout |
| SkyConnect workflow | Konner, Nicholas | Part 117 check with override; rebooking transaction |
| Debugging | Konner | A real bug we hit, the prompt used and the fix |
| Security | Amey | AI review of the routes for injection, ID tampering and CSRF |
| Testing / error handling | Nicholas | Generating the pytest suite from the test plan |

Prompts get better results when they name the requirement and the rule that must hold. For example: "Implement manual override for REQ-CM-006. The override must call `compliance.check()` and must be blocked if any rule fails. Record user, time and reason in `event_history`. Write a pytest that proves an illegal override is blocked."

**AI mistakes to watch for.** Generated code commonly goes wrong in the places below, so whoever writes the code checks for them before pushing. This is a checklist, not Part 7 content. Part 7 must describe problems we actually hit, with the real prompt and the real fix.

| What to check | Why it matters here | Caught by |
|---|---|---|
| Role checks only in the UI: the button is hidden but the route is open | Anyone can call the URL directly | T6 |
| Trusting `booking_id`, `user_id` or the actor from the request | One user could act on another user's records | T6 |
| Plain-text or homemade password hashing; a hard-coded secret key | Breaks NFR-SEC-002 | T2 |
| SQL built with f-strings | SQL injection | T4 and review |
| Two related writes committed separately | A failure halfway leaves inconsistent data | T5 |
| An override path that skips the Part 117 check | Breaks AD-03 and NFR-SAF-001 | T10 |
| Treating an "unknown" check result as a pass | An unchecked pilot gets approved | T7 |
| Wrong Part 117 numbers, off-by-one limits, or rest counted between flights instead of duty periods | Wrong compliance results | T9 |
| Local times with no time zone | Rest periods calculated wrong | T9 |
| `debug=True` or stack traces shown to users | Exposes internal details | T7 |
| Library functions or package versions that don't exist | The app won't install on a teammate's laptop | Checkpoint 1 setup |

## Draft: product backlog and sprint plan (Parts 8 and 9)

These are planning artifacts for how a professional team would deliver this prototype scope in four 3-week sprints. They are not our own student schedule. The estimates add up to 1,130 hours, and that same number drives the budget below.

| ID | Product backlog item | Requirement ID | Priority | Estimate (h) | Sprint |
|---|---|---|---|---|---|
| PB-01 | Final requirements, acceptance criteria and test plan for the prototype scope | REQ-CM-001, CM-002, CM-006, PP-001, PP-002, FS-001 | Must | 70 | 1 |
| PB-02 | Wireframes for the login, dispatcher, passenger and scheduler screens | NFR-USA-001, NFR-USA-003 | Must | 30 | 1 |
| PB-03 | Architecture setup: modular app skeleton, event bus, route and interface contracts, CI pipeline | NFR-SCA-001, AD-09 | Must | 70 | 1 |
| PB-04 | Database schema, constraints and synthetic seed data | REQ-SC-005, AD-08 | Must | 60 | 1 |
| PB-05 | Login and role-based access | REQ-SC-005, NFR-SEC-002 | Must | 60 | 2 |
| PB-06 | Dispatcher dashboard and delay recording | REQ-FS-001, REQ-FS-002 | Must | 60 | 2 |
| PB-07 | Crew assignment with the Part 117 check and conflict alerts | REQ-CM-001, CM-002, NFR-COM-001 | Must | 90 | 2 |
| PB-08 | Delay notifications and passenger rebooking | REQ-PP-001, PP-002, DM-001 | Must | 90 | 2 |
| PB-09 | Manual override with a reason, a re-check and the audit log | REQ-CM-006, NFR-SAF-001 | Must | 70 | 3 |
| PB-10 | Input validation and error handling, including the reservation outage | REQ-FS-005, NFR-INT-001 | Must | 80 | 3 |
| PB-11 | Security hardening: server-side authorization, CSRF, parameterized SQL, security review | REQ-SC-002, NFR-SEC-003 | Must | 80 | 3 |
| PB-12 | Integration: delays trigger crew re-checks; adapter stubs; database integration tests | NFR-INT-001, AD-02, AD-04 | Should | 90 | 3 |
| PB-13 | Functional and non-functional test suite, including performance | NFR-PER-001, NFR-PER-003 | Must | 120 | 4 |
| PB-14 | Acceptance testing with stakeholder scenarios, and bug fixes | All Must items above | Must | 100 | 4 |
| PB-15 | Documentation, portfolio and final demonstration | — | Must | 60 | 4 |

| Sprint | Weeks | Sprint goal | Items | Team and hours | Total hours |
|---|---|---|---|---|---|
| 1 Foundation | 1–3 | Scope agreed, wireframes done, skeleton and database running | PB-01 to PB-04 | 3 developers × 70 h, 1 tester × 20 h | 230 |
| 2 Core development | 4–6 | Both workflows work end to end, crew first | PB-05 to PB-08 | 3 developers × 80 h, 1 tester × 60 h | 300 |
| 3 Integration | 7–9 | Override, validation, security and event integration complete | PB-09 to PB-12 | 3 developers × 80 h, 1 tester × 80 h | 320 |
| 4 Verification and delivery | 10–12 | Tested, accepted, documented and demonstrated | PB-13 to PB-15 | 3 developers × 50 h, 1 tester × 130 h | 280 |

Developers are part-time, working 17 to 27 hours a week. The tester's hours rise as the build stabilizes, which is why Sprint 4 is mostly testing.

## Draft: timeline and budget (Parts 10 and 11)

The build would take 12 weeks and cost about **$147,380**. The timeline assumes a start date of Monday, January 4, 2027. If we pick a different start, every date shifts by the same amount.

| Phase or milestone | Weeks | Start | Finish |
|---|---|---|---|
| Sprint 1: Foundation | 1–3 | Jan 4, 2027 | Jan 22, 2027 |
| Milestone: skeleton and database running | 3 | — | Jan 22, 2027 |
| Sprint 2: Core development | 4–6 | Jan 25, 2027 | Feb 12, 2027 |
| Milestone: both workflows end to end | 6 | — | Feb 12, 2027 |
| Sprint 3: Integration | 7–9 | Feb 15, 2027 | Mar 5, 2027 |
| Milestone: feature complete, scope frozen | 9 | — | Mar 5, 2027 |
| Sprint 4: Verification and delivery | 10–12 | Mar 8, 2027 | Mar 26, 2027 |
| Formal testing (functional, non-functional, acceptance) | 10–12 | Mar 8, 2027 | Mar 24, 2027 |
| Final acceptance and demo | 12 | — | Mar 26, 2027 |

**Labor by sprint ($100 an hour for developers and testers)**

| Sprint | Developers | Developer hours | Testers | Tester hours | Labor cost |
|---|---|---|---|---|---|
| 1 | 3 | 210 | 1 | 20 | $23,000 |
| 2 | 3 | 240 | 1 | 60 | $30,000 |
| 3 | 3 | 240 | 1 | 80 | $32,000 |
| 4 | 3 | 150 | 1 | 130 | $28,000 |
| **Total** |  | **840** |  | **290** | **$113,000** |

**Budget summary**

| Cost category | Estimated cost | Basis |
|---|---|---|
| Development | $84,000 | 840 h × $100 |
| Testing | $29,000 | 290 h × $100 |
| 30% management/overhead | $33,900 | 30% × $113,000 labor |
| Software/AI tools | $480 | 4 people × 2 AI tools × about $20 a month × 3 months. The price is an assumption; use the plans we actually have. Design tools (Figma), pytest and SQLite are free. |
| Cloud/test services | $0 | Runs locally; GitHub free tier for the repo and CI |
| Hardware | $0 | Existing laptops |
| **Total estimated budget** | **$147,380** |  |

This figure covers building and testing the prototype scope only. The charter's $3.8M pays for the full system: real Sabre, Amadeus and ACARS integration, cloud infrastructure, training for 900+ employees, and a network-wide rollout.

An alternative basis is to price our own student hours: about 120 h × $100 plus 30% overhead, which comes to about $15,600. Part 11 calls itself "an approximate planning exercise", but Part 9 asks us to assume a development team working in 3-week sprints. We choose one basis at kickoff and state the assumption in the portfolio.

## Part 1: issues we already found

We found these by rereading Assignments 1–3 ourselves. The team confirmed in P-55 that no instructor feedback was received for Assignments 1–3; the final portfolio identifies these as self-review findings. The assignment's template has rows only for Assignments 1 and 2, but the instructions say to review Assignments 1–3, so we include Assignment 3 as well.

| Assignment | Issue | What we change |
|---|---|---|
| A1–A3 | No instructor feedback received (team confirmation, P-55) | Section 13 of the final portfolio records team self-review and distinguishes completed improvements from proposed earlier-diagram edits |
| A1 | "Mangage Closely" typo in the power-interest matrix (p. 8) | Change it to "Manage Closely" |
| A1 | NFR-PER-002 and NFR-PER-003 give "Team" as their source, which is not a stakeholder | Trace each to a stakeholder, or label it "derived from REQ-…" |
| A1 | Functional requirements have no acceptance criteria; only the NFRs have them | Add acceptance criteria to the requirements the prototype implements, reusing the test plan |
| A1 | REQ-SC-002 ("comply with, and exceed" TSA directives) cannot be tested | Reword it into a verifiable criterion |
| A1 | REQ-DM-002 is rated Should Have, but it is one of the charter's three SMART objectives | Explain the difference or realign the priority |
| A2 | The headings for sections 4.3 and 4.4 are swapped relative to their diagrams | Pair 4.3 "Manually Override Schedule" with the override diagram and 4.4 "Sync Offline Crew Updates" with the sync diagram |
| A2 | The Passenger Portal use case diagram draws two systems as human stick figures, and its lines cross | Redraw them as system actors with a cleaner layout |
| A3 | The table of contents is out of date from section 5 onward. It lists sections 5–10 between 3 and 6 pages later than where they start; for example, section 7 is listed on p. 28 but starts on p. 24. | Regenerate the contents after final pagination |
| A3 | Sections 2 and 8 say the requirement IDs and performance targets come from Assignment 2. They were defined in Assignment 1. | Credit A1 for the IDs, and link each to its A2 use case |
| A3 | Figures 1 and 3 can't be read at page size | Provide legible exports plus the editable source files, which are required for submission anyway |
| A3 | No dollar estimates (acknowledged in section 10.2) | Part 11's budget fills this gap |
| A3 | The design assumes six deployed services | AD-09 records the prototype's simplification |

## Risks and fallbacks

The biggest risk is an unfinished integration in the last week, so every fallback below protects a demo that works end to end.

| Risk | Fallback |
|---|---|
| Thanksgiving week cuts the time available | Finish the foundation by Nov 25. If the due date is before Dec 7, drop every stretch item. |
| We are behind at checkpoint 2 | Drop Workflow A. The crew workflow is the core, and the graded minimums still hold without it. |
| The Part 117 check or AI-generated override code lets an unsafe assignment through | Every change goes through the same `compliance.check()`. An "unknown" result never approves. T9 covers the boundaries, and Konner and Amey review the fixtures at kickoff. |
| Merge conflicts or contract drift in shared code | Agree the schema, routes and events at kickoff. Nicholas owns the schema. Announce contract changes in Teams. Pull before starting, push small changes often. |
| AI-generated code nobody can explain | Tests must pass before every push. At rehearsal, each person demos a slice they didn't build. |
| Scope creep | Scope freezes at checkpoint 3, and stretch items start only after it |
| The app works on one laptop only | Checkpoint 1 requires a clean install on all 3 laptops from the README. The database is a plain SQLite file. |
| Live demo fails | A one-command seed reset, two rehearsals, and a backup screen recording |
| Instructor feedback for Part 1 isn't available | Collect A1–A2 comments now. If A3 feedback hasn't arrived, say so in the table and list the self-found fixes. |
| Logs are reconstructed at the end and look made up | Log prompts and AI mistakes when they happen, with links to the commits |
| Someone forgets the individual peer evaluation | Make it part of checkpoint 6; each person confirms in Teams |

## Next steps

We settle these decisions at kickoff, then everyone starts on their foundation piece.

**Decisions for kickoff**

1. What are the due date and the demo date? These set D for the schedule.
2. Flask (recommended) or Express?
3. Does the ownership split suit everyone's strengths? Swap slices now if not.
4. Do we all agree on crew first, with Workflow A dropped at checkpoint 2 if we are behind?
5. Do the schema, routes and boundary fixtures above work as written, or what needs to change?
6. Which AI tools will each person use? The AI declaration needs this.
7. Which budget basis do we use: a professional team over 4 sprints ($147,380), or our own student hours (about $15,600)?
8. Is January 4, 2027 an acceptable assumed start date for the Part 10 timeline?

**Before kickoff**

- [ ] Konner: create the private GitHub repo with the layout above, commit this plan, and add Nicholas and Amey as collaborators
- [ ] Konner: schedule kickoff for 2026-11-22
- [ ] Nicholas: draft `schema.sql` from the schema table, to review at kickoff
- [ ] Amey: sketch low-fidelity wireframes for the 4 screens
- [ ] Everyone: pull the instructor's comments on Assignments 1–3 from your graded copies
- [ ] Everyone: start `docs/prompt_log.md` with your very first prompt

## About this plan

This plan merges two independent drafts written on 2026-11-21. One was written by Claude Opus 5.5 in Claude Code, and the other by GPT-6.2-Astra in the Codex CLI.
- **From the Claude draft:** the structure, two-workflow scope, ownership split, schedule, demo script and budget.
- **From the Codex draft:**
  - the crew-first priority
  - the route and response-code contract
  - the `duty_periods` table
  - the boundary fixtures for the rest rule
  - the rollback test with an injected failure
  - the restart step in the demo
  - two of the Assignment 3 findings

List both tools in the AI development declaration (portfolio section 15).
