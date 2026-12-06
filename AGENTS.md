# AGENTS.md

Instructions for AI coding agents (Codex, Claude Code and others) working in this repo. Teammates: Konner Bowles, Nicholas Badilla, Amey Malhotra.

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
