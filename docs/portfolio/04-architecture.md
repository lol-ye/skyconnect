# 4. Final architecture and database design

*Architecture part drafted by Konner, 2026-11-21. It describes the prototype as built so far; update it as features land. The database design (ERD) part is Nicholas's.*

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

```mermaid
flowchart TB
  DU([Dispatcher]) --> ID
  PU([Passenger]) --> ID
  SU([Crew scheduler]) --> ID
  ID["Identity and security<br/>login, role check on every route, CSRF"]
  ID --> DSP
  ID --> PAS
  ID --> CRW
  DSP["Dispatch<br/>flights, delays, at-risk flag"]
  PAS["Passenger<br/>notices, alternatives, rebooking"]
  RES["Reservation simulator<br/>stands in for Sabre/Amadeus"]
  CRW["Crew and Part 117 compliance<br/>assignment, 3 simplified rules, override"]
  PAS -- rebook --> RES
  DSP -- FlightDelayed --> BUS
  CRW -- check and override events --> BUS
  BUS -- notify passengers --> PAS
  BUS["Event bus, in-process<br/>change and event saved in one transaction"]
  BUS -- every event kept --> DB
  DB[("SQLite database<br/>one owner per table; event_history is insert-only")]
```

*For the PDF: export this as an image, and submit the editable source with the other diagrams.*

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
