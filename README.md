# SkyConnect

CSC431/ECE412 final group project: a local prototype of the SkyConnect Smart Flight Operations Management System. All data is synthetic.

> **Team: read the "Team notices" at the top of [`AGENTS.md`](AGENTS.md#team-notices-agents-tell-your-teammate-about-any-notice-addressed-to-them-at-the-start-of-the-session).** There are notices for Nicholas (section 8) and Amey (`dispatch/api.py`).

- **Plan, scope and ownership:** [`PROJECT_PLAN.md`](PROJECT_PLAN.md)
- **Rules for AI coding agents:** [`AGENTS.md`](AGENTS.md)
- **Evidence logs (prompts, AI mistakes, tests):** [`docs/`](docs/)

## Quick start (Windows)

Needs Python 3.12 or newer. From the project folder in PowerShell:

```powershell
.\run.ps1          # first run sets everything up, then starts the app
.\run.ps1 -Reset   # wipe and reseed the database first (use before a demo)
.\run.ps1 -DevLogin  # development only: sign in as any role at /dev/login
```

`-DevLogin` is a temporary development shortcut. Use `/login` to test real credentials. Without it, `/dev/login` doesn't exist (404). While it's on, every page shows a yellow warning banner. Never use it for the demo.

**Demo data is timed from when you start it.** Seeding puts SC101 1 to 2 hours after the current time and SC105 (Pat's rebooking choice) 2 hours after that; the crew duties move with them, so the Part 117 results stay the same. Pages list today's flights plus anything departing in the next 24 hours (UTC). Flights that have already departed are never offered for rebooking, so an old schedule can leave Pat nothing to choose. Each time `run.ps1` or `run.sh` starts, it reseeds unless a demo is in progress (its flights are still listed and something has been done, such as a delay or an assignment); a demo in progress is kept, so restarting keeps your changes. To run the check by hand: `flask --app app ensure-demo-data`. Before the real demo, start with `-Reset` / `--reset` so the timing is fresh.

Then open http://127.0.0.1:5000. Press Ctrl+C to stop. If PowerShell blocks the script, run `powershell -ExecutionPolicy Bypass -File .\run.ps1`.

## Quick start (Mac/Linux)

Needs Python 3.12 or newer. From the project folder in a terminal:

```bash
./run.sh              # first run sets everything up, then starts the app
./run.sh --reset      # wipe and reseed the database first (use before a demo)
./run.sh --dev-login  # development only: sign in as any role at /dev/login
./run.sh --port 5050  # use a different port
```

If the script isn't executable, run `bash run.sh`. It does the same steps as `run.ps1`. It has been tested in Git Bash on Windows and on an Apple Silicon Mac (2026-12-08, Python 3.12.13). If macOS Control Center is using port 5000, run `./run.sh --port 5050` and open http://127.0.0.1:5050.

## Manual setup (once)

Needs Python 3.12.

**Windows (PowerShell)**

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Mac**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
flask --app app reset-db   # drop, recreate and seed the database (instance/skyconnect.sqlite)
flask --app app run        # http://127.0.0.1:5000
```

A reset places SC101 one to two hours after the current time, with SC105 on the same route two hours later. Pat Rivera (`pat.rivera@example.test`) holds booking 1 on SC101. The dispatcher and scheduler accounts are `dana.ops@example.test` and `sam.sched@example.test`. All seeded accounts use the local demo password `SkyConnect-demo`; the database stores salted Werkzeug hashes.

Sign in as the dispatcher to view today's and upcoming flights (UTC), record a delay, or simulate a reservation outage. On SC101, enter 180 minutes and a reason to see the estimated departure and at-risk status update. The delay appears in the audit log.

Optional: set `SKYCONNECT_SECRET_KEY` to any long random string so sessions survive a restart. Without it, the app uses a random key and logs a warning. Never commit a real key.

## Test

```bash
pytest
```

## Layout

| Path | What | Owner |
|---|---|---|
| `app/__init__.py` | App factory, error pages | Konner |
| `app/events.py` | In-process event bus and `transaction()` | Konner |
| `app/db.py`, `app/schema.sql`, `app/seed.py` | Database, schema, seed data | Nicholas |
| `app/identity/` | Login, sessions, `require_role` | Amey |
| `app/dispatch/` | Flights, delays, reservation simulator | Amey |
| `app/passenger/` | Notifications, rebooking | Nicholas |
| `app/crew/`, `app/compliance/`, `app/audit/` | Crew assignment, Part 117 check, audit log | Konner |
| `tests/` | pytest suite | Everyone |

## How modules change data

```python
from app import events

with events.transaction() as conn:
    conn.execute("UPDATE flights SET status = ? WHERE id = ?", ("delayed", flight_id))
    events.publish("FlightDelayed", entity="flight", entity_id=flight_id,
                   actor_user_id=user_id, new_value={"delay_minutes": 180})
```

The change and its `event_history` row commit together. Subscribers (`events.subscribe(...)` in a module's `init_app`) run after the commit.
