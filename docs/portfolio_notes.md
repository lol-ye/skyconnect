# Portfolio notes

Running notes for portfolio sections that aren't covered by `prompt_log.md`, `ai_issues.md` or `test_results.md`. Add to them as things happen; write the final sections from them.

## AI development declaration (section 15)

Required columns: AI Tool | How It Was Used | Major Output | Limitation/Problem | How We Verified It.

| AI tool | How it was used | Major output | Limitation / problem | How we verified it |
|---|---|---|---|---|
| Claude Code (Claude Opus 5.5) | Read A1–A3 and the instructions; wrote one of the two project plans; compared the plans; merged them; set up the repo | `PROJECT_PLAN.md`, the architecture diagram, draft traceability matrix, test plan, backlog, sprint plan, timeline and budget | Overstated one finding and its own verification (AI-03); an inconsistent hours figure (AI-02); initially wrongly said it couldn't use the Codex CLI (AI-01) | Compared with an independent plan from a second model; checked A3 claims against the PDF text; recomputed backlog, staffing and budget totals |
| Codex CLI (GPT-6.2-Astra) | Wrote an independent project plan from a structured prompt | `docs/prompts/P-03-codex-plan-output.md` | Schedule based on a 12-week model that didn't fit the real deadline; narrower scope (AI-04) | Compared against Claude's plan; its two A3 findings were checked against the PDF before use |
| Codex CLI (GPT-6.2-Sol), two agents in parallel | Agent A implemented the simplified Part 117 check; Agent B wrote its tests from the same spec without seeing the code | `app/compliance/api.py`, `app/crew/api.py`, `tests/test_compliance.py` | Needed a precise shared spec; Claude's first launch of the agents failed silently (AI-07) | Independent tests passed against the implementation (63/63); Claude reviewed the code and mutation-tested each boundary |
| Codex CLI (GPT-6.2-Sol), three agents in parallel (P-45) | Built the three stretch items, each in its own git worktree with a fixed file list: delay re-checks crew, four passenger languages, dashboard auto-refresh | `app/crew/recheck.py`, `app/passenger/i18n.py`, `app/static/dispatch-refresh.js` and their tests | Agent A left the stored duty window stale on blocked/pending re-checks (AI-19); the translations are machine-generated and unreviewed | Claude read every diff, reran each agent's tests outside the sandbox, merged, ran the full suite (201) and checked each feature in the browser |
| Codex CLI (GPT-6.2-Sol), three agents in parallel (P-46) | UI refresh: a shared CSS design system and page frame, and restyled dispatcher, crew and passenger templates, from one shared class contract | `app/static/style.css`, `app/templates/*.html` | A self-contradictory prompt from Claude (AI-20); mid-word line breaks and a cell-wide badge (AI-21) | Claude reviewed the diffs, ran the suite (201), and compared before and after screenshots of all 21 demo screens |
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

- **2026-12-05 (P-42): the demo is seeded relative to the current time.** PR #4 rightly hides departed flights, but a schedule fixed at 12:00-16:00 UTC then breaks the rebooking step after 9 am Eastern. Seeding SC101 1 to 2 hours ahead (with every duty shifted equally) keeps the demo playable at any hour; pages now list today's flights plus the next 24 hours so a late-day seed that crosses UTC midnight still shows. Tests keep a fixed layout and clock.

- **2026-12-06 (P-45): stretch items built.** Konner asked for all three stretch items. They touch three owners' areas, so each Codex agent got its own worktree and file list, and the owners get notices in AGENTS.md. The course deadline, confirmed on December 7, is December 9, 2026.
- **2026-12-06 (P-46): UI refresh with before and after screenshots.** The app looked like a wireframe. Claude captured every demo screen first (`docs/screenshots/ui-before/`) with a repeatable script, then three Codex agents restyled it from one class contract, so the CSS and templates could be written at the same time without conflicts. Text, forms and routes did not change, so the tests did not need to. The after set is in `docs/screenshots/ui-after/`; pairs from these folders can serve as the assignment's 3–5 prompt-to-application screenshots. Lesson: tests cannot see layout bugs (AI-21), so look at the screens.
- **2026-12-06 (P-48): languages cut to English and Spanish.** Konner removed Portuguese and Haitian Creole. They were machine translations nobody on the team could check, and the P-45 notice had already flagged the Haitian Creole as the riskiest. REQ-PP-004 stays Partially Implemented: two of the four launch languages.
- **2026-12-06 (P-49): Spanish switched off by default.** Konner wanted the Spanish translations kept but not offered in the app. A `PASSENGER_LANGUAGES` setting now controls which languages appear; the default is English only, and the tests switch Spanish on so it stays tested. REQ-PP-004 is reported honestly: the mechanism exists, but the running app offers one language.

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
| 2026-12-08 | Final edit of `SkyConnect Final Portfolio.docx` with Claude Code, after checking it against the brief: added login, 403, dispatcher, invalid-delay and outage screenshots (Figures 5.1–5.4); cropped the crew screenshots; put Figure 4.1 on a landscape page; added a Gantt chart (Figure 11.1, source `docs/portfolio/figures/sprint-gantt.svg`); added three AI problems to section 9 (AI-16, AI-18, AI-21) and four Assignment 3 rows to section 13; mapped each section 7 prompt to the brief's areas; shortened test evidence in sections 5 and 6 to T-IDs and files; new cover page, curly quotes, US spelling, fixed links. 34 pages; the Markdown drafts in `docs/portfolio/` were not updated to match. pytest: 205 passed |
| 2026-12-08 | Codex CLI (GPT-6.2-Astra) reviewed the final portfolio read-only against the brief and the repo (AI-24). Fixed: overstated claims about dashboard timing, the audit guarantee and overrides; the override reason now matches Figure 5.11; a third T8 run (P-41, slowest 14.251 ms); the 9h59 test wording; the figure count; the Testing links now jump to section 8. Pushed the ERD and Gantt sources (`2aca08c`). Kept as they were: the notification status and the role/CSRF wording |

## Design notes for the architecture section (section 4)

- The event bus records each event in `event_history` in the same transaction as the change, and calls subscribers only after the commit. This is a simple stand-in for A3's transactional outbox: a failed change leaves no event, and a failing subscriber can't undo the change.
- `event_history` is enforced as insert-only by database triggers, not just by convention (NFR-SAF-001 audit trail).
- `compliance.check()` returns "unknown" until it is implemented, so nothing can be approved by accident.
- A test fails if any route lacks `@require_role`, which enforces server-side authorization (AGENTS.md rule).

### P-18 Identity, dispatch, and reservation integration

- Assignment 3 sections 4 and 6 call for centralized identity, server-side authorization, an auditable flight update, an event to drive notifications, and a separate reservation adapter. The local prototype uses Flask sessions, role decorators, and the SQLite event bus covered by AD-09 and the team's prototype integration decisions.
- The dashboard marks delayed flights at risk from committed flight status. Delay minutes are the total from scheduled departure. The prototype publishes `FlightDelayed`, the repository's event name for the delay described in Assignment 3. The event's `new_value` carries `flight_number`, `est_dep`, `status`, and `delay_minutes`.
- The outage switch is in memory for the running local app and resets on restart. Passenger code owns the booking transaction and the user-facing outage response. It calls `app.dispatch.api.reservation_rebook(booking_id, to_flight_id, request_id)` for the simulated provider result.
- AI declaration evidence for section 15. Codex generated the login, dispatch, reservation simulator, and integration tests. Review checked the repository contracts and Assignment 3. Tests exercised live Flask request handling, the CSRF tokens, SQLite writes, and the event subscriber interface.


### P-19 Original clone and portfolio handoff (2026-12-03)

- Original clone was clean on main at 19d1794 before transfer. Remote refresh succeeded. Nicholas’s commits 21ed23c (database and seed) and 449203b (ERD) are on origin/nick-database-passenger, not origin/main. Local amey/identity-dispatch now starts at 449203b; main was left unchanged. The temporary clone's working files were left intact.
- All 14 P-18 files were copied and compared byte-for-byte before further work: README; identity and dispatch api/routes; stylesheet; login/dispatch templates; identity/dispatch tests; prompt, AI-issue, test and portfolio logs; P-18 prompt source. There were no existing original-clone edits or teammate overlaps to reconcile. Schema, seed, event names and production module interfaces were preserved.
- P-19 adds two tests (durable delay event contract; real delay/audit rollback and successful retry), strengthens outage snapshots, and records this continuation prompt and actual pinned-dependency runs. 83 transferred tests passed; final suite has 85 passing tests. AI-13 records the mistaken main-branch claim and correction.

#### Amey’s assigned portfolio sections still needing work

| Section | Current evidence | Remaining work |
|---|---|---|
| 5 Working application (own slice) | README and passing identity/dispatch tests | Write the concise implementation/demo contribution for Konner; rehearse after passenger integration |
| 7 AI development process | P-18/P-19, earlier team prompts, AI-12/AI-13 | Draft the section; select 8–12 prompts covering the required areas and collect 3–5 genuine screenshots with team evidence |
| 10 Product backlog | Draft PB-01–PB-15 in PROJECT_PLAN.md | Turn the draft into the portfolio artifact and confirm requirement links, priorities and estimates |
| 11 Sprint plan/timeline | Four-sprint, 12-week model in the plan | Finalize artifact and assumptions with the team; confirm actual deadline and distinguish professional planning dates from the student schedule |
| 12 Staffing/budget | 1,130 h and $147,380 professional model in the plan | Confirm budget basis and staffing assumptions; recheck arithmetic and produce final section |
| 13 Feedback (own A1–A3 sections) | Self-found issues in the plan | Obtain real instructor comments and document Amey’s actual corrections; do not invent feedback |
| 14 Lessons learned | Raw team notes and this transfer/integration experience | Draft Amey’s paragraph and collect teammates’ paragraphs for the combined section |
| 15 AI declaration | Tool/use evidence in logs | Finalize declaration with each teammate’s actual tools, uses, human checks and limitations |

Amey also reviews sections 1, 2, 4, 5 and 6, participates in the final edit/demo, and submits the individual peer evaluation. Only sections 2, 4 and 6 currently have dedicated portfolio drafts. Passenger integration and final screenshots remain open; this session did not fabricate them. All changes remain uncommitted and local for review; nothing was pushed or changed on GitHub.


### P-20 Portfolio drafts (2026-12-03)

Created sections 7, 10–12, 14 and 15 plus separate Amey contributions to 5 and 13 under docs/portfolio; linked them from the portfolio index. Read the nine-page final assignment brief from Downloads, relevant logs and existing drafts. The brief’s source requirements are distinguished from this session’s user request; its submission instructions did not authorize a push, upload or message.

The drafts preserve the P-19 result (85 passed in 4.24s, Python 3.12.13, applicable pinned dependencies) as historical recorded evidence. No pytest run was performed for this documentation-only change. Passenger notification, rebooking and passenger-facing outage behavior remain pending verification. No full-workflow acceptance or request-performance claim was added.

The 15-item backlog, sprint totals (230/300/320/280 h), staffing (840 developer + 290 tester h), labor ($113,000), overhead ($33,900), tool allowance ($480) and total ($147,380) agree. Section 12 explicitly flags the 43.3 h/week tester peak and treats subscription costs as assumptions rather than current prices. The January–March 2027 dates are a hypothetical planning baseline, separate from the actual course deadline.

Checked local SkyConnect PDFs for annotation comments and local SkyConnect Word copies for comment parts; none were found. A connected email search for SkyConnect/ECE412/CSC431 feedback returned no messages. Actual LMS/returned instructor comments, original/revised artifact pairs and page references remain required; team self-review is labelled separately. No screenshot or instructor feedback was fabricated. Existing sections 2, 4 and 6 were left intact; the index warns the compilers about outdated implementation claims in 2 and 6.

Remaining review items: authentic screenshots; actual feedback; personal reflection approval and teammate paragraphs; declaration confirmation; real deadline and planning/budget assumptions; pending integration/acceptance/performance evidence. Amey’s assigned sections now have drafts rather than only raw notes. All application code and prior local edits are preserved; no commit, push, remote modification or message was made.


### P-21 Publication authorization and pre-push verification (2026-12-03)

The user’s “push our work” supersedes the earlier local-only restriction. Refreshed origin: Nicholas’s database work has now landed on main through merge ce9675e, whose tree matches 449203b. Fast-forwarded only amey/identity-dispatch to include that merge before committing Amey’s implementation, tests, evidence and eight portfolio drafts. Fresh pinned-dependency run: 85 passed in 4.02s on Python 3.12.13; pip check and whitespace checks passed. The intended remote target is origin/amey/identity-dispatch. Earlier entries describe the historical local-only state; pending passenger verification and missing portfolio evidence remain unchanged.


P-21 push outcome: `git push -u origin amey/identity-dispatch` was rejected with “Permission to lol-ye/skyconnect.git denied to ameymalhotra”. `gh auth status` confirmed the active account ameymalhotra; `gh repo view lol-ye/skyconnect --json viewerPermission,nameWithOwner` returned READ. No remote work branch was created or main modified. The local commit contains all reviewed work. The repository owner must grant ameymalhotra Write access (or the user must provide an already authorized account) before this push can succeed. No credentials or repository settings were changed.


### P-22 Successful push retry (2026-12-03)

Following the user’s “try again”, `git push -u origin amey/identity-dispatch` succeeded and published dd7f7f8 to lol-ye/skyconnect. The previous P-21 permission blocker is resolved. Publication includes identity/dispatch code, tests, evidence logs and portfolio drafts; remote main was not modified. No application code changed during retry, and tests were not rerun; the latest recorded result remains 85 passed in 4.02s. Passenger integration and portfolio evidence gaps remain unchanged.


### P-23 Main integration (2026-12-03)

The user explicitly requested “just merge it to main”. Remote main remained ce9675e after refresh. The full pinned-dependency suite passed 85 tests in 4.02s before integration. Updated local main with `git pull --ff-only origin main`, then `git merge --ff-only amey/identity-dispatch` included all published code, tests, evidence and portfolio drafts without conflicts. Main is the authorized publication target for this session; earlier branch-only statements describe historical sessions. Passenger notification, rebooking and passenger-facing outage verification, actual instructor feedback and authentic prompt screenshots remain outstanding.

## P-30 portfolio review

Nicholas’s assigned review of Amey’s December 3 drafts, checked against the combined checkout on December 5. The drafts retain their dated run history. The following conclusions update the handoff for compilation.

| Section | Review finding | Action before final PDF |
|---|---|---|
| 7 · AI process | Ten selected prompts meet the 8–12 range. The two historical P-18 entries have different authors and exact-prompt files. Login templates support the UI example. Four figures are proposed, with no authentic captures attached. | Label P-18 by author. Each person supplies an original prompt/output capture; select one genuine before/after correction. Date the 85-test baseline and cite section 8 for later results. |
| 10 · Backlog | PB-01–15 each have a sprint and estimate. The four allocations reconcile to 230, 300, 320 and 280 hours. PB-08, passenger outage handling and T8 now have direct evidence. | Update the December 3 delivery paragraph for T3/T5/T7/T8. Crew acceptance, CI and wireframe evidence still need owners’ confirmation. |
| 11 · Timeline | Four three-week sprints cover Jan 4–Mar 26, 2027. Their hour totals match the backlog. Actual course dates are outstanding. | Keep the professional scenario dates labelled as assumptions. Konner should supply the real submission and demo dates and crew milestone evidence. |
| 12 · Budget | 840 developer hours plus 290 tester hours gives 1,130 hours. At $100/hour, labor is $113,000, overhead is $33,900 and tools are $480, totaling $147,380. Sprint 4 allocates 130 hours to one tester across three weeks (43.3 h/week). | Confirm the tool allowance and peak capacity or redistribute those hours. |
| 14 · Lessons | Amey’s paragraph traces to his redirect and branch checks. Nicholas’s draft now covers the restart and two recipient fixtures. | Nicholas and Amey review their own wording. Konner supplies his own paragraph. |
| 15 · Declaration | The recorded tools, outputs, limitations and verification methods correspond to the prompt/issue logs. The December 5 addendum covers passenger code, benchmarking, integration and portfolio drafting. | Each person confirms tool/model labels, any additional uses and final wording. |

The section 4.6 ERD link resolves to the editable Mermaid source. Check figure labels again at final PDF page size. The passenger/database slice for section 5 and updated sections 3, 8, 9 and 13 are indexed in the [portfolio](portfolio/README.md).


### P-60 Real Mac startup check (2026-12-08)

The previously untested-on-Mac run.sh succeeded on Amey’s Apple Silicon Mac with Python 3.12.13. Syntax/help, dependency step, first database initialization, live credential/CSRF login and rendered dispatcher flight list passed; full suite: 205 passed in 29.48s. macOS Control Center occupies 5000, so use `./run.sh --port 5050`. No application/script code fix was needed. Updated README/AGENTS verification wording and kept evidence edits local. The final-portfolio review notice was relayed to Amey; the PDF review itself was not performed as part of the startup check.


### P-61 Final PDF review and go-ahead (2026-12-08)

Reviewed Konner’s 34-page final PDF on main b8a5bcc, including Amey’s sections 5, 7, 10–12, 14–15 and the section 13 statement. The final PDF has the screenshots/Gantt/confirmations absent from older Markdown drafts and correctly describes the current passenger workflow. No blocking issue in Amey’s assigned scope was found. Planning totals reconcile; prior no-feedback confirmation is correctly reflected. Published review detail is docs/submission_review_amey.md.

Preserved the final PDF and all application code. Corrected documentation drift, added the two explicit source anchors the PDF references, acknowledged Amey’s final-review notice and recorded the Mac startup/performance evidence. P-60 full suite: 205 passed in 29.48s; P-61 T8: notices 1.125 ms, 200/200 requests under 3 s, p95 0.610 ms, max 7.286 ms. Reviewed baseline CI passed on Windows and Ubuntu. No new AI-generated code mistake was found; the edits reconcile stale handoff notes with verified final state.

Amey still needs to ensure the separate individual peer evaluation is submitted. Final group upload and Teams backup belong to the group submission process; they are not claimed complete. Nicholas’s personal final-review notice remains. No approval or message was sent on Amey’s behalf; a suggested go-ahead is in the review note.


P-61 concurrent main update: Konner added SkyConnect Final Portfolio.docx in f7ccd11 while the review was being published. That commit changes only the editable Word file, so the reviewed PDF/application tree remains unchanged. Integrated the update with a normal merge, preserving both histories and the Word artifact; no force push was used.
