# 10. Product backlog

*Draft by Amey Malhotra, 2026-12-03. Assignment brief: Part 8, p. 5. Basis: [PROJECT_PLAN.md](../../PROJECT_PLAN.md), with implementation evidence in [test results](../test_results.md).*

This prioritized backlog estimates delivery of the local prototype scope in four three-week sprints. It is a planning baseline covering the whole delivery effort, including work already implemented. Estimates are combined developer and tester person-hours, not measured student effort. The 15 items total **1,130 hours**, matching sections [11](11-sprint-plan-timeline.md) and [12](12-staffing-budget.md).

Must items are ordered by dependency and delivery sequence; PB-12 is a Should item scheduled after core work. Requirement identifiers are inherited from the agreed plan; architecture decisions are identified as AD entries rather than requirements. Requirements with broader production wording are only partially addressed by the prototype.

| ID | Product backlog item | Requirement ID / design reference | Priority | Estimate (h) | Sprint |
|---|---|---|---|---:|---:|
| PB-01 | Finalize prototype requirements, acceptance criteria and test plan | REQ-CM-001, REQ-CM-002, REQ-CM-006, REQ-PP-001, REQ-PP-002, REQ-FS-001 | Must | 70 | 1 |
| PB-02 | Design login, dispatcher, passenger and scheduler wireframes | NFR-USA-001, NFR-USA-003 | Must | 30 | 1 |
| PB-03 | Set up frontend/backend module structure, event bus, route/API contracts and CI | NFR-SCA-001; AD-09 | Must | 70 | 1 |
| PB-04 | Build database constraints and repeatable synthetic seed/reset | REQ-SC-005; AD-08 | Must | 60 | 1 |
| PB-05 | Implement login, logout, lockout and role-based access | REQ-SC-005, NFR-SEC-002 | Must | 60 | 2 |
| PB-06 | Build dispatcher flight dashboard, delay recording and delay-based at-risk display | REQ-FS-001, REQ-FS-002 | Must | 60 | 2 |
| PB-07 | Implement crew assignment, simplified Part 117 checks and conflict alerts | REQ-CM-001, REQ-CM-002, NFR-COM-001 | Must | 90 | 2 |
| PB-08 | Deliver passenger notifications, alternatives, atomic rebooking and confirmation | REQ-PP-001, REQ-PP-002, REQ-DM-001 | Must | 90 | 2 |
| PB-09 | Implement reasoned overrides, compliance re-check and audit | REQ-CM-006, NFR-SAF-001 | Must | 70 | 3 |
| PB-10 | Handle invalid input and simulated reservation outages with friendly errors | REQ-FS-005, NFR-INT-001 | Must | 80 | 3 |
| PB-11 | Review and harden role enforcement, CSRF, parameterized queries and tamper resistance | REQ-SC-002, NFR-SEC-003 | Must | 80 | 3 |
| PB-12 | Integrate delay-triggered crew re-checks, adapter stubs and database integration tests | NFR-INT-001; AD-02, AD-04 | Should | 90 | 3 |
| PB-13 | Complete functional and non-functional tests, including notification timing and request performance | NFR-PER-001, NFR-PER-003; T1–T9 as applicable | Must | 120 | 4 |
| PB-14 | Run stakeholder acceptance scenarios and correct defects | Implemented Must requirements; T3 and T10 | Must | 100 | 4 |
| PB-15 | Finish run instructions, portfolio, editable artifacts and final demonstration | Final assignment submission requirements | Must | 60 | 4 |
| **Total** | | | | **1,130** | |

A backlog item is complete when its agreed acceptance criteria and evidence are satisfied, including database and error paths where relevant. The Sprint 4 testing allocation covers formal verification and completion of coverage; earlier implementation items still include their development tests.

## Current delivery position

Identity, dispatch delays, the event boundary and the simulator have test evidence; passenger notification, rebooking and passenger-facing outage handling remain pending verification. PB-08 and the passenger portion of PB-10 therefore remain open. The 85 passing tests are evidence for covered behaviors, not completion of PB-13/PB-14; T8 performance and complete workflow acceptance remain outstanding. Separate wireframes and full CI evidence must also be confirmed before marking PB-02/PB-03 complete.

PB-12’s automatic crew re-check is a stretch capability in the implementation scope and must not delay the required complete workflow. The plan permits dropping the passenger workflow if necessary, but that is a team scope decision requiring an updated traceability matrix and a verified crew workflow. No drop decision is assumed in this draft. Real reservation providers, cloud failover, payments and offline crew synchronization are outside this estimate.

**December 5 review update.** T3 passed from the dispatcher dashboard through passenger confirmation. The passenger outage and restart checks passed, and T8 met both targets on its sequential workload. Crew acceptance still needs evidence. [Section 8](08-testing.md) · [Nicholas’s review](../portfolio_notes.md#p-30-portfolio-review)
