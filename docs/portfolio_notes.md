# Portfolio notes

Running notes for portfolio sections that aren't covered by `prompt_log.md`, `ai_issues.md` or `test_results.md`. Add to them as things happen; write the final sections from them.

## AI development declaration (section 15)

Required columns: AI Tool | How It Was Used | Major Output | Limitation/Problem | How We Verified It.

| AI tool | How it was used | Major output | Limitation / problem | How we verified it |
|---|---|---|---|---|
| Claude Code (Claude Opus 5.5) | Read A1–A3 and the instructions; wrote one of the two project plans; compared the plans; merged them; set up the repo | `PROJECT_PLAN.md`, the architecture diagram, draft traceability matrix, test plan, backlog, sprint plan, timeline and budget | Overstated one finding and its own verification (AI-03); an inconsistent hours figure (AI-02); initially wrongly said it couldn't use the Codex CLI (AI-01) | Compared with an independent plan from a second model; checked A3 claims against the PDF text; recomputed backlog, staffing and budget totals |
| Codex CLI (GPT-6.2-Astra) | Wrote an independent project plan from a structured prompt | `docs/prompts/P-03-codex-plan-output.md` | Schedule based on a 12-week model that didn't fit the real deadline; narrower scope (AI-04) | Compared against Claude's plan; its two A3 findings were checked against the PDF before use |
| Codex CLI (GPT-6.2-Sol), two agents in parallel | Agent A implemented the simplified Part 117 check; Agent B wrote its tests from the same spec without seeing the code | `app/compliance/api.py`, `app/crew/api.py`, `tests/test_compliance.py` | Needed a precise shared spec; Claude's first launch of the agents failed silently (AI-07) | Independent tests passed against the implementation (63/63); Claude reviewed the code and mutation-tested each boundary |
| Claude Docs | Hosted the first draft of Claude's plan for sharing | Shared planning doc | Now out of date; `PROJECT_PLAN.md` is the source of truth | — |
| Codex (GPT-6) | Implemented the database portion with Nicholas | Shared schema, seed, CLI reset and database tests | AI-10 and AI-11 | Disposable CLI resets, foreign key and normalized dump comparison, crew checks and full pytest suite |
| Codex (GPT-6) | Implemented Nicholas’s passenger inbox (P-18) | FlightDelayed subscriber, role-protected inbox and tests | Dispatch still has a placeholder route | Published a simulated delay using the documented payload and verified delivery and session isolation with the synthetic seed. |

Add each teammate's tools as they start using them.

## Decisions and design changes (sections 4 and 6)

- **2026-12-04 (P-26)** Codex integrated Nicholas’s passenger form with Amey’s published simulator. Dispatch exposes the seat transfer to the passenger transaction. That transaction owns the booking change, request record and audit. Confirmed requests replay their receipt. An outage records a failure and permits retry with the same key. Verified with signed passenger form posts and seeded SQLite data. The delay fixture publishes the event directly.

- **2026-12-04 (P-25)** Nicholas approved a local proposal for Amey to review. Dispatch owns the read-only `list_alternatives(flight_id)` lookup and returns flight ID, public number, estimated departure in UTC and available seats. Eligibility follows the seeded example in `tests/test_database.py` and uses the original scheduled departure as its time baseline. Codex verified the notice-to-alternatives page using a synthetic delay and compared database dumps across the GET requests.

- **2026-12-03 (P-16)** Demo times follow the reset day in UTC. Initial user IDs match the development sign-in sessions. Passwords use fresh Werkzeug salts. Schema replacement and seeding roll back together if either fails.

- **2026-11-21, AD-09 (proposed):** the prototype is a modular monolith with an in-process event bus, replacing AD-01, AD-02, AD-06 and AD-07 for the prototype only. To confirm at kickoff.
- **2026-11-21:** scope is crew workflow first; passenger rebooking is dropped at checkpoint 2 if we are behind. To confirm at kickoff.
- **2026-11-21:** required code reviews dropped. Anyone can commit and push to `main` as long as every test passes, because teammates weren't available to review and reviews were blocking progress. Scaffold and Part 117 code merged to `main` without review.
- **2026-11-21:** stack recommendation is Python 3.12, Flask, SQLite and pytest. To confirm at kickoff.

## Lessons learned (section 14)

- Asking two different AI models for the same plan and comparing them caught mistakes neither caught alone: each found Part 1 issues the other missed.
- AI tools can claim to have verified something they didn't fully check (AI-03). Check claims against the source before they go into a graded document.
- Having one agent write code and a second write tests from the same spec, without seeing the code, gives tests that check the spec rather than copy the implementation. Deliberately breaking each limit (mutation testing) then shows the tests would catch real mistakes.
- A tool's exit code isn't proof it worked: check what actually changed (AI-07, AI-08).
- Planning artifacts graded for consistency (backlog hours, staffing, budget) need their arithmetic rechecked after every edit (AI-02).

## Timeline of what actually happened

| Date | Event |
|---|---|
| 2026-11-21 | Two AI plans written and compared; merged plan committed; private GitHub repo `skyconnect` created |
| 2026-11-21 | App skeleton scaffolded on `konner/scaffold` (Python 3.12, Flask 3.1, SQLite); 33 tests passing; PR opened for review |
| 2026-11-21 | Simplified Part 117 check built by two parallel Codex agents (one coding, one testing from the spec); 63 tests passing; pushed on `konner/part117-check` |

## Design notes for the architecture section (section 4)

- The event bus records each event in `event_history` in the same transaction as the change, and calls subscribers only after the commit. This is a simple stand-in for A3's transactional outbox: a failed change leaves no event, and a failing subscriber can't undo the change.
- `event_history` is enforced as insert-only by database triggers, not just by convention (NFR-SAF-001 audit trail).
- `compliance.check()` returns "unknown" until it is implemented, so nothing can be approved by accident.
- A test fails if any route lacks `@require_role`, which enforces server-side authorization (AGENTS.md rule).
