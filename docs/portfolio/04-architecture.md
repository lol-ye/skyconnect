# 4. Final architecture and database design

*Architecture part by Konner, drafted 2026-11-21 and updated 2026-12-06 to the build on `main`. The database design (ERD) in section 4.6 is Nicholas's.*

## 4.1 From the Assignment 3 design to the prototype

Assignment 3 designed SkyConnect as a hybrid-cloud platform with six services, an event broker, adapters for external systems, and a relational database with an event history and a separate reporting warehouse. The prototype keeps the **same service boundaries and the same rules**, but runs them inside **one local Flask application** with an **in-process event bus** and **one SQLite database**. That is enough to demonstrate the workflows on a laptop, and it is recorded as decision AD-09 (section 4.5).

| Assignment 3 service | Prototype module | Owner |
|---|---|---|
| API gateway and identity service | `app/identity/` (login, sessions, role checks) | Amey |
| Flight Status and Disruption Service | `app/dispatch/` | Amey |
| Rebooking Service and Notification Service | `app/passenger/` | Nicholas |
| Crew Scheduling Service | `app/crew/` | Konner |
| Part 117 Compliance Service | `app/compliance/` | Konner |
| Override and Audit Service | `app/audit/` plus `event_history` | Konner |
| Event broker | `app/events.py` (in-process event bus) | Konner |
| Sabre/Amadeus adapter | Simulated reservation adapter with an outage switch, in `app/dispatch/` | Amey |

Each module owns its own tables and talks to other modules only through events or the other module's `api.py`. It never reads another module's tables. This keeps the Assignment 3 boundaries, so a module could later become a separate service without its callers changing.

## 4.2 Architecture diagram

![SkyConnect architecture: three roles reach five modules through the identity layer; modules call each other through api.py, commit changes and events through the event bus, and the bus delivers FlightDelayed to the passenger and crew modules; all tables live in one SQLite file](figures/architecture.png)

*Figure 4.1. The prototype as built. Editable source: [`figures/architecture.svg`](figures/architecture.svg).*

Read it from top to bottom, the way a request travels:

- **Identity layer.** Every request from the three roles passes the identity layer first. It signs the user in, takes the user's id and role from the session, checks the role on every route, and checks the CSRF token on every form.
- **Five modules.** Each module is one Assignment 3 service (table in 4.1). Black arrows between modules are calls through the other module's `api.py`. For example, passenger asks dispatch for alternative flights and rebooks through dispatch's reservation simulator, and crew asks dispatch for a flight's times and calls the Part 117 check. The audit module asks identity only for display names.
- **Event bus.** Every change goes down through the bus, which commits it to SQLite together with its `event_history` row. The pink arrows show the one event that other modules react to: after a delay commits, `FlightDelayed` goes to the passenger module (notices) and to the crew module (re-check the flight's pilots), the fan-out Assignment 3 designed for a delay. The dashboard is the one difference: it fetches updates instead of receiving them (section 4.5). The other events, listed in the bus, are recorded for the audit log.
- **Database.** One SQLite file, grouped by owner. No module reads another module's tables. The audit module only reads `event_history` (dotted arrow).

## 4.3 How a change moves through the system

Every change follows the same pattern (`app/events.py`):

1. A module opens `events.transaction()`, makes its change, and calls `events.publish(...)`.
2. The change and its `event_history` row are committed **together**. If anything fails, both are rolled back, so the audit log never records something that didn't happen, and nothing happens without being recorded.
3. Only **after** the commit are subscribers called, for example the passenger module reacting to `FlightDelayed`. Each subscriber makes its own changes in its own transaction. A failing subscriber is logged and does not undo the original change.

This is a simple stand-in for Assignment 3's transactional outbox and event broker (section 6.3 there), and it keeps the same guarantee: the state change and its event are recorded atomically.

`event_history` is **insert-only**, enforced by database triggers rather than by convention, so recorded decisions, including overrides, can't be edited or deleted later (NFR-SAF-001).

## 4.4 Safety and security in the design

- **Rules run on the server.** Pages are rendered by the server, so no business rule or role check depends on the browser (Assignment 3's thin-client principle).
- **Every route declares the roles allowed to use it.** Signed-out users are sent to the login page and the wrong role gets a 403. An automated test fails if any route lacks a role check.
- **Identity comes from the session,** never from IDs sent in a request.
- **CSRF protection** on every form, and **friendly error pages**: users never see a stack trace.
- **One central Part 117 check** (`compliance.check()`), kept from AD-03. Every assignment and override goes through it. If duty history is missing or the check can't run, the result is "unknown", which never approves an assignment.

## 4.5 Changes to the Assignment 3 architecture

| Original design | Problem encountered | Change made | Reason |
|---|---|---|---|
| Six separately deployed microservices (AD-01) | Too much infrastructure for a local prototype built by three people | One Flask app with one module per service; modules never read each other's tables | Keeps the service boundaries and runs with one command |
| Redundant event broker (AD-02) | No broker available locally | In-process event bus; each change and its event are committed together, subscribers run after the commit | Keeps the event-driven design and its atomicity without extra infrastructure |
| Managed relational database replicated across zones (AD-07, AD-08) | Cloud deployment isn't required | One SQLite file; each module owns its tables | Still transactional, which the workflows and tests need |
| Real Sabre/Amadeus and ACARS adapters (AD-04) | No vendor access | A simulated reservation adapter with an outage switch | Lets us demonstrate failure isolation |
| Separate reporting warehouse (AD-08) | Not needed to show the workflows | Reports query `event_history` directly | Historical analytics is out of the prototype's scope |
| Live push of flight status to the dashboard (A3 real-time updates, NFR-PER-002) | Server-sent events or WebSockets would add a second kind of server connection for one page | The dispatcher dashboard re-fetches its flight table every 4 s and pauses while the dispatcher types | Meets the 5 s target with plain HTTP; the trade-off is a request every 4 s per open dashboard |
| Notification providers deliver push, SMS and email notices (A3 assumptions) | No provider accounts, and real messages would need real contact details | Notices go to an in-app inbox, written by the passenger module's `FlightDelayed` subscriber | Shows the 90-second notice path with synthetic data only; a provider adapter could be added behind the same subscriber |

### Decision log update

| ID | Decision | Alternatives considered | Selected approach | Requirement IDs | Rationale / trade-off | Owner | Date |
|---|---|---|---|---|---|---|---|
| AD-09 | Prototype deployment style | Six local services with a broker (AD-01, AD-02 as designed); one unstructured app | Modular monolith: one Flask app, one module per A3 service, in-process event bus, one SQLite database | NFR-SCA-001, REQ-CM-002, REQ-CM-006, NFR-SAF-001 | Runs on any laptop with one command and keeps the service boundaries and the change-plus-event atomicity. Trade-off: no independent scaling or failover, which the prototype doesn't need | Konner | 2026-11-21 |

| ID | Risk | Mitigation |
|---|---|---|
| AD-09 | Modules become tangled, so the design can't be split into services later | Modules only use events or each other's `api.py`; one owner per table |

AD-09 replaces AD-01, AD-02, AD-06 and AD-07 **for the prototype only**. AD-03 (single Part 117 check) and AD-04 (one adapter per external system) are kept as designed. AD-05 (offline crew app) is out of the prototype's scope. The full system would still follow the Assignment 3 design.

## 4.6 Database design

A booking connects a passenger account to a flight. Each rebooking request records the booking, the original flight and the requested flight. On the crew side, duty periods supply each pilot’s work history, and compliance checks record the result for a pilot and an assignment. An assignment can exist before a user approves it.

The diagram shows every primary key (PK) and foreign key (FK), plus selected fields for context. Each line is labeled with the foreign key in the child table. A crow’s foot means the parent can have many child rows, and a circle means zero is allowed.

```mermaid
erDiagram
    users ||..o{ bookings : user_id
    flights ||..o{ bookings : flight_id
    bookings ||..o{ rebooking_requests : booking_id
    flights ||..o{ rebooking_requests : from_flight_id
    flights ||..o{ rebooking_requests : to_flight_id
    users ||..o{ notifications : user_id
    flights ||..o{ notifications : flight_id
    crew_members ||..o{ crew_assignments : crew_id
    flights ||..o{ crew_assignments : flight_id
    users |o..o{ crew_assignments : approved_by
    crew_members ||..o{ duty_periods : crew_id
    crew_assignments ||..o{ compliance_checks : assignment_id
    crew_members ||..o{ compliance_checks : crew_id

    users {
        INTEGER id PK
        TEXT email
        TEXT role
    }
    flights {
        INTEGER id PK
        TEXT flight_number
        TEXT sched_dep
    }
    bookings {
        INTEGER id PK
        INTEGER user_id FK
        INTEGER flight_id FK
    }
    rebooking_requests {
        INTEGER id PK
        INTEGER booking_id FK
        INTEGER from_flight_id FK
        INTEGER to_flight_id FK
        TEXT request_id
    }
    notifications {
        INTEGER id PK
        INTEGER user_id FK
        INTEGER flight_id FK
        TEXT message
    }
    crew_members {
        INTEGER id PK
        TEXT employee_no
        TEXT role
    }
    crew_assignments {
        INTEGER id PK
        INTEGER crew_id FK
        INTEGER flight_id FK
        INTEGER approved_by FK
    }
    duty_periods {
        INTEGER id PK
        INTEGER crew_id FK
        TEXT duty_start
        TEXT duty_end
    }
    compliance_checks {
        INTEGER id PK
        INTEGER assignment_id FK
        INTEGER crew_id FK
        TEXT result
    }
    event_history {
        INTEGER id PK
        TEXT event_id
        TEXT entity
        INTEGER entity_id
        INTEGER actor_user_id
    }
```

The audit table stands alone because SQLite declares no foreign keys on it. Its `entity`, `entity_id` and `actor_user_id` fields describe what happened and who acted. Two triggers preserve the history by blocking updates and deletes. [SQLite schema](../../app/schema.sql)
