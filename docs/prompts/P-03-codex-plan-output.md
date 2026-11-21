# SkyConnect final project plan

**CSC431/ECE412 · November 21, 2026 · Due [DUE DATE - TBD]**  
Konner Bowles, Nicholas Badilla and Amey Malhotra. All application records, credentials, screenshots and test fixtures use synthetic data. The final assignment governs submission. Assignment 1 (A1) supplies requirement IDs and priorities, Assignment 2 (A2) supplies the use cases, and Assignment 3 (A3) supplies the architecture and transaction rules.

## Prototype and acceptance target (Parts 2–4)

Deliver one local Crew workflow. A scheduler signs in, selects a seeded flight and requests an automatic proposal. The server selects a qualified, available pilot and checks duty history before approval. A deliberately short rest interval produces a conflict, a recorded check and a scheduler inbox notice. The scheduler tries the same pilot with a reason and sees the denial recorded. They then select a rested pilot, enter a reason and pass the same check. The assignment and audit event commit together. After signing in as the replacement pilot, a crew member sees their own saved assignment, including after restart. Only schedulers may propose or override.

| A1 Must Have | Demonstrated slice | Evidence to collect |
|---|---|---|
| REQ-CM-001 | Generate a proposal for one flight and one pilot position | Proposal and final roster, T3 |
| REQ-CM-002, NFR-COM-001 | Detect a rest conflict before approval and alert the scheduler | Check result, notice, boundary cases T3/T8 |
| REQ-CM-006, NFR-SAF-001 | Authorized replacement, mandatory reason, actor/time/outcome for accepted and blocked attempts | Audit rows, T3–T6 |
| REQ-SC-005, NFR-SEC-002 | Limit access to synthetic crew records through sign-in, role and record ownership | T1/T2/T6, partial privacy coverage |

Use one documented, instructor-reviewable rest rule with UTC fixtures just below, at and above its threshold. Label this a simplified Part 117 scenario. Comprehensive duty rules, offline sync and real airline integrations exceed the prototype scope. Reject blank reasons and unknown IDs. If duty history is unavailable, leave the proposal pending and explain what the scheduler can retry.

**Stretch only.** After the core tests pass and the portfolio draft is ready, Nicholas may lead a passenger slice if capacity is approved. A synthetic flight delay triggers an in-app notice, the passenger sees alternatives, selects one and sees confirmation after a mock reservation adapter confirms and the booking commits. A rejection preserves the original booking. Trace REQ-PP-001/002 and NFR-PER-001 (95% of qualifying notices within 90 seconds). Record local browser and simulated delivery coverage as partial. This work is outside the baseline estimate.

## Earlier work and feedback (Part 1)

Use this table in the portfolio. The revisions below govern this plan. Apply them to the selected final artifacts and attach the revised excerpts before marking them complete.

| Assignment | Important feedback or team finding | Revision for final artifact |
|---|---|---|
| A1–A3 | [INSTRUCTOR FEEDBACK - TBD] | Obtain comments, attribute each to its assignment, record the change and cite the revised page or figure. |
| A1, stakeholder grid | “Mangage Closely” typo | Use “Manage Closely” for the high-power, high-interest quadrant. |
| A2 §§4.3–4.4 | Section headings and sequence diagrams are paired in reverse | Pair §4.3 Manually Override Schedule with the override diagram and §4.4 Sync Offline Crew Updates with the sync diagram. Retain §4.3 in the portfolio. |
| A3 contents and body | Contents lists §7 on p. 28. Failure-Scenario Analysis starts on p. 24. §8 also describes the IDs as Assignment 2 requirements. | Regenerate contents after pagination. Credit A1 for the IDs and link to the corresponding A2 use case. |

## Local stack and integration contract

Use Python, Flask with server-rendered Jinja forms, SQLite via Python's sqlite3, and pytest. One local process serves both roles. SQLite transactions and a restartable database file make persistence and rollback visible on a laptop. Use hashed passwords, signed sessions, CSRF tokens on writes and server-side role and row checks.

| A3 design | Local implementation and reason |
|---|---|
| API gateway, identity and thin clients (AD-01) | Flask routes and session middleware serve scheduler and crew views. One install and one origin simplify rehearsal. |
| Six services (A3 §3.2, AD-01/03) | Crew Scheduling proposes, Part 117 Compliance checks, Override and Audit records decisions, Notification builds the inbox. Flight Status and Disruption supplies seeded flight data. Rebooking is reserved for stretch. Keep these responsibilities in Python modules with one shared check. |
| Broker and managed SQL (AD-02/08) | One SQLite transaction stores the state change and append-only EventHistory. A synchronous in-process event handler inserts the inbox row in that transaction. Failure rolls it back. This avoids a broker, publisher and replica for a single-user demo. |
| Vendor adapters, offline cache, hybrid cloud, failover and warehouse (AD-04–08) | Use deterministic local fixtures, a localhost web app and operational SQL queries. Offline queues, cloud resilience and analytics remain future work. |

**Proposed repository.** README.md for setup, seed/reset, run and test commands. app/ for routes, templates, auth and service modules. db/ for versioned schema and seed script. tests/ for fixtures and T1–T8. docs/ for editable diagrams, matrices, logs, plans and portfolio evidence. Pin dependencies and try the README on a second laptop.

**Freeze in Sprint 1.** Agree on POST /login, POST /flights/{id}/proposals, POST /proposals/{id}/override (replacement crew ID, reason, expected version), GET /inbox and GET /me/assignments. Derive actor and crew identity from session. Return a visible outcome and use 400 for malformed input, 403 for denied access and 409 for a rest or version conflict. The shared check accepts crew, flight and duty history and returns pass, conflict or unknown with an explanation.

**Database contract.** Users(id, login unique, password_hash, role, crew_id), Crew(id, qualification, available), Flights(id, hub, report_utc, end_utc, required_qualification), DutyPeriod(id, crew_id, end_utc), CrewAssignment(id, flight_id unique, proposed_crew_id, approved_crew_id, status, version), ComplianceCheck(id, assignment_id, crew_id, result, checked_utc), EventHistory(id, assignment_id, actor_id, type, before_crew_id, after_crew_id, reason, outcome, at_utc), Notification(id, recipient_id, event_id, unique recipient/event). Enforce foreign keys, valid status/role values and UTC timestamps. Preserve the last approved crew on denial. Write blocked attempts with their check and audit record, and version-check changes to prevent a stale form from replacing a newer assignment.

**Review and merge.** Use short branches by backlog ID. Each PR cites requirement, test and prompt evidence. A teammate reviews and runs the affected checks before merge. Konner owns integration into main. Amey reviews and merges Konner's PRs. Nicholas reviews schema changes and supplies matching fixtures. Change contracts through a reviewed PR before dependent branches merge.

**Part 4 matrix.** Maintain one row per ID with Requirement ID | Requirement | Feature implemented | Architecture component | Test/evidence | Status. Start each at “Not Implemented”. Use “Partially Implemented” or “Implemented” only after review against the original requirement. For example, REQ-CM-002 maps to the conflict check and inbox, Compliance and Notification, and T3/T8. Record each material deviation as Original design → Problem encountered → Change made → Reason. Update only affected decision-log entries.

## Ownership and handoffs

One owner assembles each deliverable. Reviewers verify it against the final instructions. The split follows A2 Crew/Passenger/Dispatch and A3 Konner §§3/6/7/9, Nicholas §5 and Amey §4. Adjust after the team confirms preferences.

| Part | Owner | Reviewer | Output or acceptance condition |
|---|---|---|---|
| 1 Prior work | Konner | Nicholas | Feedback table and corrected excerpts |
| 2 AI development | Nicholas | Konner | Runnable source, SQL/seed and README. Each author prompts for their module and re-prompts for substantial fixes. |
| 3 Prototype | Konner | Amey | Crew rules and complete two-role walkthrough. Amey supplies flight fixtures, auth and local startup. |
| 4 Traceability | Konner | Nicholas | Evidence-linked matrix, architecture differences and decision updates |
| 5 Prompt engineering | Nicholas | Amey | Curate 8–12 significant prompts and 3–5 prompt-to-code/application screenshots |
| 6 Testing | Amey | Nicholas | Functional, acceptance and non-functional evidence for T1–T8 |
| 7 AI mistakes | Amey | Konner | At least three observed defects, corrective prompts/actions and verified results |
| 8 Product backlog | Nicholas | Amey | Priorities, requirement links and estimates |
| 9 Sprint plan | Amey | Konner | Sprint backlogs, capacity and exit checks |
| 10 Timeline | Amey | Nicholas | Confirm deadline and date each checkpoint |
| 11 Staffing/budget | Nicholas | Amey | Reconcile hours and cost with backlog |
| 12 Portfolio/submission | Konner | Nicholas | Assemble PDF, declaration, editable artifacts and group package |
| Final demo | Amey | Konner | Lead rehearsal and run the timed demonstration with all three |

**Planned hours including reviews.** Each member contributes 10 hours per sprint, 40 hours each, 120 total. Konner owns the safety path and final integration, Nicholas the database, UI and evidence packaging, and Amey auth, fixtures, failure tests and demo logistics.

## Product backlog (Part 8)

Estimates are team person-hours including review. Items are ordered for delivery within each sprint. P0 gates a working or submittable release. P1 supports delivery and is included in the baseline. Part references identify rubric work without an A1 product ID.

| ID | Item | Requirement ID / rubric | Priority | Hours | Sprint |
|---|---|---|---|---:|---|
| B01 | Freeze requirements, corrected diagrams, architecture and contracts | REQ-CM-001/002/006, Part 1 | P0 | 8 | 1 |
| B02 | Wireframe scheduler conflict, override and crew views | REQ-CM-006, NFR-SAF-001 | P1 | 6 | 1 |
| B03 | Scaffold app, schema, migrations and synthetic seeds | REQ-CM-001/002, Part 3 | P0 | 16 | 1 |
| B04 | Implement sign-in, role guards and session-bound crew views | REQ-SC-005, NFR-SEC-002 | P0 | 8 | 2 |
| B05 | Generate proposal and evaluate rest/availability on server | REQ-CM-001/002, NFR-COM-001 | P0 | 12 | 2 |
| B06 | Connect forms, notice, replacement and audit transaction | REQ-CM-006, NFR-SAF-001 | P0 | 10 | 2 |
| B07 | Integrate constraints, denial logging and restart/rollback paths | REQ-CM-002/006, NFR-SAF-001 | P0 | 10 | 3 |
| B08 | Test login, authorization, invalid input and acceptance flow | REQ-SC-005, REQ-CM-001/006 | P0 | 8 | 3 |
| B09 | Exercise compliance boundaries, DB failure and recovery | NFR-COM-001, NFR-SAF-001 | P0 | 8 | 3 |
| B10 | Reconcile matrix, prompt captures and observed AI mistakes | Parts 4/5/7 | P1 | 4 | 3 |
| B11 | Fix defects, rerun eight tests and obtain acceptance sign-off | REQ-CM-001/002/006, Part 6 | P0 | 10 | 4 |
| B12 | Compile portfolio, feedback, diagrams and AI declaration | Parts 1/4/5/7/12 | P0 | 8 | 4 |
| B13 | Reconcile backlog, sprint staffing, timeline and budget | Parts 8–11 | P1 | 4 | 4 |
| B14 | Verify clean startup, rehearse, package, submit and back up | Part 12, demo | P0 | 8 | 4 |

## Four-sprint plan and timeline (Parts 9–10)

The graded model assumes four three-week sprints. Dates below are relative estimates until the instructor confirms **[DUE DATE - TBD]**. Begin logs and confirm the actual course calendar on November 21. If fewer than 12 weeks remain, keep this planning model and compress the internal gates to real available days immediately, pairing UI/DB work and testing each merge.

| Sprint / estimated window | Backlog | Exit and internal checkpoints |
|---|---|---|
| 1 · due date minus 83 days through due date minus 63 days | B01–03 | Scope freeze **due date minus 70 days**. Approve fixtures, schema and role screens by due date minus 63 days. |
| 2 · due date minus 62 days through due date minus 42 days | B04–06 | End-to-end Crew workflow working on main **due date minus 42 days**. Show both roles and saved audit row. |
| 3 · due date minus 41 days through due date minus 21 days | B07–10 | Run the eight cases, exercise failure paths and link evidence by due date minus 21 days. |
| 4 · due date minus 20 days through due date | B11–14 | Tests done and fixes retested **due date minus 10 days**. Portfolio draft **due date minus 7 days**. Demo rehearsal **due date minus 3 days**. Clean-machine acceptance and package freeze **due date minus 1 day**. Submit and demonstrate on the confirmed dates. |

## Staffing and budget (Part 11)

Students rotate tester duties. Development hours include design, integration, documentation and review. Each sprint has 30 distinct hours. The counts below refer to roles, with a student appearing in both columns when splitting a sprint.

| Sprint | Developers × hours each | Testers × hours each | Labor at $100/hour for both roles |
|---|---|---|---:|
| 1 | 3 × 9 | 3 × 1 (fixture/schema checks) | $3,000 |
| 2 | 3 × 8 | 3 × 2 (component checks) | $3,000 |
| 3 | 3 × 5 | 3 × 5 (integration/security) | $3,000 |
| 4 | 3 × 6 | 3 × 4 (regression/acceptance) | $3,000 |

| Cost category | Estimate |
|---|---:|
| Development · (27 + 24 + 15 + 18) h × $100 | $8,400 |
| Testing · (3 + 6 + 15 + 12) h × $100 | $3,600 |
| Management/overhead · 30% × $12,000 labor | $3,600 |
| AI access, diagram editor and software licenses · assumed existing/free access | $0 |
| SQLite, local hosting and pytest | $0 |
| Existing student laptops | $0 |
| **Total estimated budget · $8,400 + $3,600 + $3,600** | **$15,600** |

## Day-one evidence logs (Parts 5–7)

Each author records significant prompts, observed errors and test runs in the corresponding PR. Keep the exact prompt or a stable reference, the commit, and a screenshot or test artifact. Start with setup, wireframes, DB, auth, rules, security, debugging and tests. Populate actual results only after execution.

| Prompt | AI Tool | Purpose | Result/Change |
|---|---|---|---|
| [Exact prompt] | [Tool/model] | [Requirement or problem] | [Change, commit and screenshot] |

| Problem | Why It Mattered | Corrective Prompt/Action | Result |
|---|---|---|---|
| [Observed output and reproduction] | [Consequence and ID] | [Prompt or action taken] | [Retest and evidence] |

| Test | Requirement | Expected | Actual | Pass/Fail |
|---|---|---|---|---|
| T1 Successful login | Part 3, REQ-SC-005 | Each seeded account lands on its role view, with a valid session. | Pending | — |
| T2 Invalid login | Part 3, NFR-SEC-002 | Wrong password shows a generic error and yields no authenticated access. | Pending | — |
| T3 Main workflow (acceptance) | REQ-CM-001/002/006, NFR-SAF-001 | Proposal conflicts, scheduler sees notice, unsafe override is denied and logged, rested replacement with reason succeeds. Crew sees committed assignment. | Pending | — |
| T4 Invalid input | REQ-CM-006, NFR-SAF-001 | Blank reason and nonexistent replacement ID each produce a field error and preserve schedule. | Pending | — |
| T5 DB transaction | REQ-CM-006, NFR-SAF-001 | Inject failure between assignment and audit writes. Both roll back. Retry succeeds once, and the matching pair survives restart. | Pending | — |
| T6 Authorization restriction | REQ-SC-005, NFR-SEC-002 | Crew POST to scheduler override gets 403 with no change. Crew cannot retrieve another pilot's roster by changing a request ID. | Pending | — |
| T7 Failure condition | REQ-CM-002, NFR-COM-001 | Missing duty history leaves proposal pending with a retry message and existing approved crew intact. | Pending | — |
| T8 Non-functional safety/compliance | NFR-COM-001 | Run below/at/above minimum-rest fixtures through proposal and override. Detect 100% of defined violations before approval. At/above pass with all other conditions valid. | Pending | — |

## Portfolio and demonstration checklist

Konner compiles one concise PDF covering executive summary, SkyConnect problem, revised requirements, architecture/DB, working app, traceability, AI process, testing, corrected AI problems, backlog, sprint timeline, staffing/budget, feedback, lessons and declaration. Use the required declaration columns **AI Tool | How It Was Used | Major Output | Limitation/Problem | How We Verified It**. Submit once per group with source, run instructions, important editable diagrams, product/sprint backlog, timeline, budget and declaration. Keep a backup of the final submission in Teams. Each member separately completes their individual peer evaluation.

Amey opens the demo with login and a scheduler proposal. Konner shows the rest conflict, blocked override and valid replacement with a reason. Nicholas signs in as crew, reloads the saved roster, shows the audit row and attempts a restricted action. Amey demonstrates a recoverable failure and traces one requirement to its component and test. Close with one actual AI defect, corrective prompt and passing retest. Rotate speakers during rehearsal so anyone can explain the full workflow.

## Deadline risks

| Trigger | Owner and response |
|---|---|
| Due date leaves fewer days than the sprint model | Amey confirms calendar immediately, drops Passenger first and books integration, test and rehearsal sessions backward from delivery. |
| Rest rule or AI-generated override admits an unsafe proposal | Konner reviews fixtures with Nicholas at scope freeze. Route every change through the same check and block approval on unknown history. |
| Schema or event mismatches break integration | Nicholas merges agreed fixtures early. Run a seeded proposal-to-inbox smoke check on main after each interface change. |
| Evidence is missing or demo laptop fails | Amey checks logs at sprint exits. Nicholas verifies local startup and reset on a second laptop. Retain a tested source snapshot and Teams backup. |

## Open questions for the team

- What are the submission date/time, demo slot and time limit? Which internal gates need compression?
- What instructor feedback was received on A1–A3, and which revised figures should accompany the portfolio?
- Which rest-rule assumption and synthetic duty fixtures will the team use for T8?
- Do preferences, availability and AI-tool access support the proposed owners, 40 hours each and zero incremental tool costs?
- After core acceptance, is there verified spare capacity for the Passenger slice, and who will review it?
