# P-12 spec: simplified Part 117 compliance check

Shared spec given to two parallel Codex agents (GPT-6.2-Sol). Agent A implements it; Agent B writes the tests from this spec alone. Read `AGENTS.md` and the "Part 117" parts of `PROJECT_PLAN.md` for context.

## Rules (SIMPLIFIED, label them that way)

1. **No overlapping duty.** The new duty period [start, end) overlaps an existing period p when `p.start < end and start < p.end`. Periods that only touch (`p.end == start`) do not overlap.
2. **At least 10 consecutive hours of rest** (14 CFR 117.25(e)), in both directions:
   - before the new duty: for the latest existing period with `p.end <= start`, `start - p.end` must be `>= 10 h`;
   - after the new duty: for the earliest existing period with `p.start >= end`, `p.start - end` must be `>= 10 h`.
   - Periods that overlap the new duty are ignored by rule 2 (rule 1 already fails them).
   - Exactly 10 h 00 min passes.
3. **Flight duty period at most 13 hours.** `end - start <= 13 h` passes; 13 h 01 min fails. Exactly 13 h passes.

All times are timezone-aware and compared in UTC. Naive datetimes are a programming error.

## Interface

### `app/crew/api.py` (Agent A)

```python
@dataclass(frozen=True)
class DutyPeriod:
    start: datetime  # timezone-aware, UTC
    end: datetime

def parse_utc(value: str) -> datetime
    # datetime.fromisoformat; raise ValueError if the result is naive; return it converted to UTC.

def duty_history(crew_id: int) -> list[DutyPeriod] | None
    # Uses app.db.get_db() (needs a Flask app context). Parameterized SQL only.
    # Returns None if the crew member doesn't exist in crew_members(id),
    # or if crew_members or duty_periods doesn't exist yet (sqlite3.OperationalError
    # whose message contains "no such table"; re-raise any other OperationalError).
    # Otherwise returns that crew member's rows from
    # duty_periods(crew_id, duty_start TEXT, duty_end TEXT), ISO 8601 with offset,
    # parsed with parse_utc, ordered by start. An existing crew member with no rows -> [].
```

Keep the existing module docstring's intent. This file must NOT import `app.compliance`.

### `app/compliance/api.py` (Agent A)

Keep `CheckResult` as it is: `result` is `"pass"`, `"fail"` or `"unknown"`, plus `rule: str | None`, `details: str`, and the `passed` property (true only for `"pass"`).

```python
RULE_OVERLAP = "rule 1: no overlapping duty"
RULE_REST = "rule 2: at least 10 hours rest"
RULE_FDP = "rule 3: duty period at most 13 hours"
MIN_REST = timedelta(hours=10)
MAX_FDP = timedelta(hours=13)

def rule_no_overlap(start, end, history) -> str | None   # violation message, or None if it passes
def rule_min_rest(start, end, history) -> str | None
def rule_max_fdp(start, end) -> str | None

def evaluate(start: datetime, end: datetime, history: Iterable[DutyPeriod]) -> CheckResult
    # Validates input first: raise ValueError if start or end is naive, or end <= start.
    # Runs rules 1, 2, 3 in that order. No violations -> CheckResult("pass", None, <short explanation>).
    # Otherwise CheckResult("fail", <constant of the FIRST failing rule>, <all violation messages joined with "; ">).
    # Messages say what was found in hours and minutes, e.g. "only 9 h 59 min rest before this duty (needs 10 h)".

def check(crew_id: int, duty_start: datetime, duty_end: datetime) -> CheckResult
    # Validates input exactly like evaluate (ValueError for naive or end <= start), BEFORE loading history.
    # Loads history with app.crew.api.duty_history(crew_id).
    # None -> CheckResult("unknown", None, "Duty history is unavailable for this crew member; try again later.")
    # Any exception while loading history -> log it with current_app.logger.exception and return
    #   CheckResult("unknown", None, "The compliance check could not run; try again later.")
    # Otherwise return evaluate(...).
```

`rule_*` functions take UTC-aware datetimes and an iterable of objects with `.start` and `.end`.

## Required test cases (Agent B, file `tests/test_compliance.py`)

Use fixed UTC datetimes (no `now()`). Test the rule functions in isolation and `evaluate` as a whole:

| Case | Expected |
|---|---|
| Rule 1: new duty starts 1 min before the previous ends | `rule_no_overlap` returns a message; `evaluate` fails with `RULE_OVERLAP` |
| Rule 1: new duty starts exactly when the previous ends | `rule_no_overlap` returns None (rule 2 fails on its own; test rule 1 in isolation) |
| Rule 1: new duty entirely inside an existing one | fails |
| Rule 2: 9 h 59 min rest before | fails with `RULE_REST` |
| Rule 2: exactly 10 h 00 min, and 10 h 01 min | pass |
| Rule 2: only 9 h 59 min before the NEXT existing duty | fails with `RULE_REST` |
| Rule 2: exactly 10 h before the next existing duty | passes |
| Rule 2: uses the latest earlier period, not the first one | e.g. history with a period 2 days earlier and one ending 9 h before start -> fails |
| Rule 3: 13 h 01 min | fails with `RULE_FDP` |
| Rule 3: exactly 13 h 00 min, and 12 h 59 min | pass |
| Empty history, 8 h duty | pass |
| Several violations | `rule` is the first failing one in order 1, 2, 3; `details` mentions each |
| Midnight crossing: previous duty ends 20:00 UTC, new starts 06:00 UTC next day | pass; starting 05:59 fails |
| Time zones: same instant given with a UTC-5 offset gives the same result as UTC | pass/fail identical |
| Naive start or end | `ValueError` from `evaluate` and from `check` |
| end equal to start, and end before start | `ValueError` |
| `CheckResult("unknown", ...).passed` and `("fail", ...).passed` | both False |
| `check()` when tables don't exist (the current schema has neither) | `result == "unknown"`, not passed |
| `check()` with tables created in the test DB, crew member exists, compliant history | pass |
| `check()` with tables, crew member exists, 9 h rest | fail with `RULE_REST` |
| `check()` with tables, crew_id not in crew_members | unknown |
| `check()` when loading history raises (monkeypatch `app.crew.api.duty_history` as used by compliance to raise) | unknown, not passed |

For the `check()` tests, use the `app` fixture from `tests/conftest.py`, open `app.app_context()`, and create minimal tables in the test database yourself:
`CREATE TABLE crew_members (id INTEGER PRIMARY KEY, name TEXT)` and
`CREATE TABLE duty_periods (id INTEGER PRIMARY KEY, crew_id INTEGER, duty_start TEXT, duty_end TEXT)`,
storing times as ISO 8601 strings with `+00:00`. Don't edit `app/schema.sql`. Use synthetic data only (e.g. "Jordan Lee").

To monkeypatch: `app.compliance.api` should call the history loader as `crew_api.duty_history(...)` where `from app.crew import api as crew_api`, so tests can do `monkeypatch.setattr("app.crew.api.duty_history", boom)`.
