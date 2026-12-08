# AGENTS.md

Instructions for AI coding agents (Codex, Claude Code and others) working in this repo. Teammates: Konner Bowles, Nicholas Badilla, Amey Malhotra.

## Team notices (agents: tell your teammate about any notice addressed to them at the start of the session)

Newest first. Delete a notice once the teammate it's addressed to has acted on it.

**2026-12-08 · From Konner · To Nicholas and Amey: please check your sections in the final portfolio.** Konner made the final edit in the Word file and its PDF export, `SkyConnect Final Portfolio.pdf`. Neither is in the repo, so ask Konner for the PDF and read your sections before submission. The Markdown drafts in `docs/portfolio/` were not updated to match. A read-only Astra review also corrected some overstated claims (AI-24).
- **Nicholas:** section 9 now opens with a short intro and has three more rows (AI-16, AI-18, AI-21), and every row names a problem type. Section 13 has four more Assignment 3 rows (contents, A1 credit, unreadable figures, no budget). Section 8's opening paragraph now gives the final 205-test run and the three test levels; the old branch counts were removed. The T8 table has a third run (P-41: slowest 14.251 ms), so the text now says "all three dated runs". Your ChatGPT mention in section 15 stays as written.
- **Amey:** section 5 has four new screenshots in your slice (login and 403, dispatcher dashboard after the delay, the −30 minute delay rejected, the outage error). Section 7's Purpose cells now start with the brief's area, and the paragraph after the table maps the prompts to those areas. Section 11 has a Gantt chart (Figure 11.1), and the "course demo date is still unconfirmed" sentence is gone because there is no demo. Section 4.5 now says the dashboard refresh was measured once (3.9 s), not that it meets the 5 s target. Section 12 lost the sentence about the $15,600 alternative. Section 15 has a Claude Code row under Portfolio assembly.

**2026-12-06 · From Konner · To Nicholas: passenger pages are English only by default (P-48, P-49).** Pull first. At Konner's request, Portuguese and Haitian Creole were deleted (P-48). The Spanish translations stay in `app/passenger/i18n.py` but aren't offered (P-49): by default there is no language switcher, and `POST /passenger/language` accepts only `en` (anything else gets the friendly 400). Set `PASSENGER_LANGUAGES = ("en", "es")` in the app config to offer Spanish again. `tests/test_passenger_i18n.py` does this so the Spanish keeps being tested, and the new `tests/test_passenger_language_default.py` checks the English-only default. The route table, the stretch list and the REQ-PP-004 traceability row are updated.

**2026-12-06 · From Konner · To Nicholas and Amey: new look for every page (P-46).** Pull first. Only markup and CSS changed: no form field, route or existing test changed. Apart from the "On Time" label below, no visible text changed either. 202 tests pass.
- **Everyone:** `app/static/style.css` is now a small design system. Use its classes (`.card`, `.page-header`, `.badge badge-success|warning|danger|info|neutral`, `.alert alert-…`, `.btn-secondary`, `.btn-danger`, `.form-grid`, `.inline-form`), listed in `docs/prompts/P-46-ui-contract.md`, instead of adding new styles. The top bar now has a plane logo, a role label and links for each role.
- **Amey (dispatch):** `dispatch.html` uses cards and status badges. The auto-refresh ids and the script tag are unchanged. At Konner's request (P-47), a flight whose status is `scheduled` now shows as a green "On Time" badge on your dashboard (display only; the database value is still `scheduled`). New test in `tests/test_dispatch_refresh.py`.
- **Nicholas (passenger):** the inbox notices are cards, and the confirmation and outage messages are coloured alert boxes. The alternatives page keeps its table, because your tests check its cells.
- **Screenshots:** `docs/screenshots/ui-before/` and `ui-after/` hold all 21 demo screens. `node scripts/take_screenshots.mjs <folder>` retakes them on a throwaway database (needs Edge or Chrome and Node 22).

**2026-12-06 · From Konner · To Nicholas and Amey: the three stretch items are on `main` (P-45).** Pull first. Built by Codex agents and reviewed by Claude; 201 tests pass.
- **Nicholas (passenger):** passenger pages now come in English, Spanish, Portuguese and Haitian Creole (Portuguese and Haitian Creole later removed in P-48). New route `POST /passenger/language` (passenger, CSRF, `lang` = en/es/pt/ht, now en/es), now in the PROJECT_PLAN.md route table. New `app/passenger/i18n.py`; `RebookingError` now takes a message key; the passenger blueprint has its own 400/404/500/CSRF error pages; `base.html` shows the language switcher and translated header on passenger pages only. Translations are machine-generated: please have a native speaker check them, especially Haitian Creole.
- **Amey (dispatch):** the dispatcher dashboard refreshes every 4 s via `app/static/dispatch-refresh.js` (no new route), pausing while the dispatcher types. `dispatch.html` gained `id="flights-region"`, `id="outage-region"` and a status line.
- **Everyone:** the crew module now subscribes to `FlightDelayed`: a delay re-checks that flight's approved pilots, blocking or making pending any that no longer pass. No new event names. Traceability rows REQ-FS-002, REQ-PP-004 and a new NFR-PER-002 row are updated in `docs/portfolio/06-traceability.md`.

**2026-12-06 · From Konner · To Nicholas and Amey: small fixes from a browser test (P-43, P-44).** Pull first.
- **Nicholas (passenger):** delay notices now say "Your flight SC101 has been delayed by 180 minutes." instead of "reference 101", using `flight_number` from the FlightDelayed event (the id is only a fallback). `app/passenger/notifications.py` and `tests/test_passenger.py` changed.
- **Amey (identity, dispatch):** `app/identity/api.py` gains read-only `display_names(user_ids)` ({id: display name}) so the audit log can show who acted without reading `users`. `upcoming_flights()` now orders by estimated departure. Please include `display_names()` when you list the module interfaces.

**2026-12-05 · From Konner · To Nicholas and Amey: PR #4 is merged, with fixes (P-42).** Pull first.
- **IDs renumbered:** PR #4's P-31 and AI-14 were already used on `main`, so they are now **P-41** and **AI-17** (prompt file `docs/prompts/P-41-departure-eligibility.md`). The branch's original commit message still says P-31.
- **Demo timing (Nicholas, your seed):** with departed flights hidden, SC105 (seeded at 14:00 UTC) vanished from Pat's alternatives after 9 am Eastern, so demo step 3 broke; the tests hid it by fixing the clock (AI-18). `seed_data()` now also takes `anchor=`, and the new `demo_anchor()` puts SC101 1 to 2 hours after the current time, with every flight and crew duty shifted by the same amount (Part 117 results unchanged). `reset-db` and `ensure-demo-data` seed that way; tests keep the fixed midnight layout.
- **New dispatch function (Amey, your file):** `app/dispatch/api.py` gains read-only `upcoming_flights(now=None)`: today's UTC flights plus anything departing in the next 24 hours, so a demo seeded late in the UTC day still lists its flights after midnight. The dispatcher and crew pages use it; `todays_flights()` is unchanged and still there. Headings now say "Today's and upcoming flights". Please announce it with the module interfaces.
- **Startup:** `run.ps1` / `run.sh` now reseed unless a demo is in progress (flights still listed and something already done). Use `-Reset` / `--reset` right before the real demo so the timing is fresh. This replaces the "no flights today" rule in the older notice below.

**2026-12-05 · From Konner · To Nicholas: T7 now passes, and the earlier T7 wording was wrong.** PR #5 is merged and its finding was right. P-40 changed the crew code to match the plan: when duty history is missing or the check errors, the proposal is **saved as pending** (not approved), with a 503 retry message and a Retry check button, and approved crew is untouched. An error inside the check is now `unknown` (503), not a 500. Ignore the "saves nothing / don't say stays pending" wording in the notice below; it was an AI mistake (AI-16). Konner has already set T7 to Pass in `docs/portfolio/08-testing.md` (your section 8 draft), using the P-40 entry in `docs/test_results.md`; check the wording. Demo step 5 now behaves as the plan describes.

**2026-12-05 · From Konner · To Nicholas: section 8 can be finished.** The crew workflow is on `main` (P-33 to P-35). Pull first.
- T9 and T10 now **pass**. Use the P-33, P-34 and P-35 entries in `docs/test_results.md`; the tests are in `tests/test_crew.py`.
- The scheduler cases for T4 (unknown crew ID, empty override reason), T6 (a dispatcher's override attempt gets 403 and changes nothing) and T7 (missing duty history, check error) pass.
- T5: `tests/test_crew_restart.py` drives the real crew routes and restarts in a separate process, so T5 no longer relies on the transaction fixture.
- ~~T7 wording: saves nothing, not "stays pending".~~ Superseded by the notice above: it now stays pending.
- Screenshots of the crew screens haven't been taken yet. Agree with Konner who takes them.

**2026-12-05 · From Konner · To Amey: a function was added to `app/dispatch/api.py`.** `get_flight(flight_id)` is new and read-only. It returns one flight's schedule, or None. The crew module uses it to work out a pilot's duty window, because it may not read the `flights` table directly. Nothing existing changed. Keep it when editing that file, and announce it if you list the module interfaces.

**2026-12-05 · From Konner · To everyone: new behaviour and checks.**
- `run.ps1` and `run.sh` reseed automatically (rule updated in the P-42 notice above), so the demo is never empty. `-Reset` / `--reset` still force a fresh start. See `README.md`.
- GitHub Actions runs `pytest` on Windows and Ubuntu on every push. Check that the run is green after you push.

## What this project is

SkyConnect is the CSC431/ECE412 final group project: a working, AI-assisted prototype of a Smart Flight Operations Management System, plus a graded portfolio. **`PROJECT_PLAN.md` is the source of truth** for scope, ownership, schema, routes, tests and schedule. Read it before making changes, and don't contradict it without saying so.

## Commands

Setup is in `README.md` (Python 3.12 virtual environment in `.venv`).

- One-step setup and start (Windows): `.\run.ps1` (add `-Reset` to reseed the database). Mac/Linux: `./run.sh` (add `--reset`); it still needs a test on a real Mac before submission.
- Reset and seed the database: `flask --app app reset-db`
- Run the app: `flask --app app run`
- Run the tests: `pytest` (run them before saying a change works)

To change data, use `with events.transaction():` and record the change with `events.publish(...)` inside it. See `app/events.py`.

## Hard rules

- **Synthetic data only.** Never use real passenger, employee or personal information. Seed users use `@example.test` emails and fictional names.
- **Push only when every test passes.** Anyone can commit and push directly to `main`; no pull requests or reviews are required. Run `pytest` first, and `git pull` before starting work.
- **`app/schema.sql` belongs to Nicholas.** Don't change it unless the teammate you're working for asks you to; then mark the change in the file so Nicholas can see it.
- **Be careful with shared contracts:** the schema, the route table, the module interfaces in `api.py`, and the event names. Change them only when asked, and tell the teammate so they can announce it to the team.
- **Don't commit the course PDFs** (they're in `.gitignore`) or any secrets. The Flask secret key comes from an environment variable.

## Code rules

- Stack: Python 3.12, Flask with server-rendered Jinja templates, SQLite through `sqlite3`, pytest. Confirm the stack in `PROJECT_PLAN.md` before adding dependencies, and pin every dependency in `requirements.txt`.
- Every SQL query is parameterized. Never build SQL with f-strings or string concatenation.
- Every route declares its allowed roles with `identity.require_role(...)`. Role checks happen on the server, not only by hiding buttons.
- The signed-in user's id and role come from the session. Never trust a user id, crew id or actor sent in the request.
- A module talks to another module only through events or that module's `api.py`. It never reads another module's tables.
- Related writes (a change plus its `event_history` row) happen in one transaction. `event_history` is insert-only.
- Store and compare all times in UTC.
- Part 117 rules are the three **simplified** rules in `PROJECT_PLAN.md`. Don't invent other limits. A check result of `unknown` is never treated as a pass.
- Users see friendly error messages, never stack traces. No `debug=True` in committed code.
- Every feature comes with pytest tests. Map them to the T1–T10 test IDs in the plan where they apply.

## Evidence logging (graded, so do it as you go)

The assignment grades the prompts we used and the mistakes AI made, so agents should help record them **in the same session they happen**:

- **`docs/prompt_log.md`**: add a row for each significant prompt. Use the next `P-NN` ID, today's date, the teammate's name (from `git config user.name` if unsure, or ask), the tool and model, the prompt copied exactly, its purpose, and the result. Long prompts go in `docs/prompts/`.
- **`docs/ai_issues.md`**: when AI output turns out to be wrong (including your own), add an `AI-NN` row: problem → why it mattered → corrective prompt or action → result. Record real problems honestly; never invent or soften them.
- **`docs/portfolio_notes.md`**: add decisions, rows for the AI declaration, lessons learned and notable events.
- **`docs/test_results.md`**: record actual test runs, including failures and their fixes.
- Commit messages start with the prompt ID the work came from, e.g. `P-12: add Part 117 rest check`.

## Ownership (see PROJECT_PLAN.md for detail)

| Area | Owner |
|---|---|
| Platform: skeleton, event bus, audit | Konner |
| Crew, Part 117 compliance, override | Konner |
| Identity and security; dispatch; reservation simulator | Amey |
| Database, seed data; passenger notifications and rebooking | Nicholas |

If a task touches someone else's area, tell the teammate so the owner hears about it.
