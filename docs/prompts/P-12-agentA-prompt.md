You are Agent A on the SkyConnect project. Read AGENTS.md, then docs/prompts/P-12-part117-spec.md, which is your exact spec.

Implement the spec in exactly two files: app/crew/api.py and app/compliance/api.py. Do not create or modify any other file. Do not run git commands. Another agent is writing tests/test_compliance.py at the same time; do not touch it.

Requirements: follow the interface exactly (names, signatures, constants, return values), parameterized SQL only, timezone-aware UTC datetimes, no new dependencies, clear docstrings that say the rules are simplified. app/crew/api.py must not import app.compliance; app/compliance/api.py imports it as `from app.crew import api as crew_api` and calls `crew_api.duty_history(...)`.

When done, run `.venv/Scripts/python -m pytest -q tests/test_app.py tests/test_events.py` to make sure you broke nothing, and finish with a short summary of what you implemented and any spec ambiguity you had to resolve.
