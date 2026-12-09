# 11. Sprint plan and timeline

<a id="Section11"></a>

*Draft by Amey Malhotra, 2026-12-03. Assignment brief: Parts 9–10, pp. 5–6. Basis: [project plan](../../PROJECT_PLAN.md), [product backlog](10-product-backlog.md) and [staffing budget](12-staffing-budget.md).*

The planning model uses four three-week sprints, with three part-time developers and one tester. It assumes a start on **Monday, January 4, 2027**, for a 12-week delivery horizon. These are hypothetical planning dates, not the student submission schedule or a claim that the work has already occurred. The actual course due date and demo date remain to be confirmed.

## Sprint backlog and exit criteria

| Sprint | Goal and backlog | Planned exit evidence | Total person-hours |
|---|---|---|---:|
| 1 Foundation | PB-01–PB-04: scope, acceptance criteria, wireframes, module/API/event contracts, CI and synthetic database | Agreed requirements and wireframes; runnable skeleton; repeatable seed/reset and initial tests | 230 |
| 2 Core development | PB-05–PB-08: identity, dispatcher frontend/backend, crew checks, passenger workflow | Role-based login; audited delay; crew conflict path; passenger notice, rebooking and confirmation demonstrated on synthetic data | 300 |
| 3 Integration | PB-09–PB-12: override/re-check, validation, outage behavior, security and integration | Version conflicts and failures leave data consistent; legal/illegal override scenarios have evidence; passenger outage result is friendly and audited; freeze core scope | 320 |
| 4 Verification and delivery | PB-13–PB-15: functional/non-functional tests, acceptance, bug fixes, portfolio and demonstration | Recorded results for required tests; measured NFR evidence; stakeholder acceptance; editable artifacts, run instructions and rehearsed demo | 280 |
| **Total** | | | **1,130** |

Dependencies drive the order: identity and database foundations support role workflows; delay events feed notification handling; the simulator contract supports passenger failure handling. Overrides depend on the same compliance checks as ordinary assignments. Testing and evidence logging occur in every sprint, followed by formal testing and acceptance in Sprint 4. PB-12 is deferred if required work threatens the schedule.

## Timeline and milestones

The dates below are working-day start/finish dates within consecutive three-week sprint windows; weekends remain within the calendar sprint. Sprint 1’s calendar window ends January 24, Sprint 2 February 14, Sprint 3 March 7, and Sprint 4 March 28.

| Phase / milestone | Weeks | Working start | Target finish / milestone |
|---|---|---|---|
| Sprint 1 Foundation | 1–3 | Jan 4, 2027 | Jan 22, 2027 |
| M1: skeleton and database available | 3 | — | Jan 22, 2027 |
| Sprint 2 Core development | 4–6 | Jan 25, 2027 | Feb 12, 2027 |
| M2: both workflows demonstrated end to end, crew first | 6 | — | Feb 12, 2027 |
| Sprint 3 Integration | 7–9 | Feb 15, 2027 | Mar 5, 2027 |
| M3: core feature complete; scope frozen | 9 | — | Mar 5, 2027 |
| Sprint 4 Verification and delivery | 10–12 | Mar 8, 2027 | Mar 26, 2027 |
| Formal functional, non-functional and acceptance testing | 10–12 | Mar 8, 2027 | Mar 24, 2027 |
| M4: final acceptance and demonstration | 12 | — | Mar 26, 2027 |

M2–M4 are planned outcomes and have not been established by the present test suite. Current evidence is **85 passed in 4.24s** on Python 3.12.13 with applicable pinned dependencies. Passenger notification, rebooking and passenger-facing outage behavior are pending verification; request-latency and notification-timing measurements remain outstanding.

For the actual student handoff, the next dependencies are passenger integration, complete workflow acceptance, authentic prompt screenshots, instructor feedback and final report assembly. The team must confirm the real deadline, review these planning assumptions, and map remaining work to that deadline. This draft does not claim that the November checkpoints in the original plan were achieved.

**December 5 review update.** T3 passed from the dispatcher dashboard through passenger confirmation. The passenger outage and restart checks passed, and T8 met both targets on its sequential workload. Crew acceptance still needs evidence. [Section 8](08-testing.md) · [Nicholas’s review](../portfolio_notes.md#p-30-portfolio-review)
