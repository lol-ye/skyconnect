You are Agent C on the SkyConnect project. Read AGENTS.md first, then app/dispatch/routes.py, app/dispatch/api.py (`upcoming_flights`) and app/templates/dispatch.html.

Task: the stretch item "auto-refresh on the dispatcher dashboard" (NFR-PER-002: "Update operational dashboard data within five seconds under normal conditions. 95% of qualifying updates appear within five seconds.").

Edit ONLY these files: app/templates/dispatch.html, app/static/style.css (only to add a few rules for the refresh status line), and create app/static/dispatch-refresh.js and tests/test_dispatch_refresh.py. Do not create or modify any other file. Do not add routes, do not change app/dispatch/*.py, do not edit base.html, docs/ or requirements.txt. Do not run git commands. Two other agents work on other features in separate copies of the repo; ignore them.

Requirements:
- No new route and no new dependency. The script re-fetches the dashboard itself (`GET /dispatch/`, same origin, `credentials: "same-origin"`) every 4 seconds so a change made elsewhere appears within five seconds, parses the HTML with `DOMParser`, and replaces only the flights table region and the reservation-simulator status region. Give those regions stable ids in dispatch.html (for example `id="flights-region"` and `id="outage-region"`) and put the interval in a data attribute (for example `data-refresh-ms="4000"`).
- Never lose the dispatcher's work: skip a cycle while any input, select or button inside those regions has focus, or any delay input has a non-empty value, and show "Paused while you edit". Resume automatically afterwards.
- Pause while `document.hidden` is true. If a response is not 200 or was redirected (for example to /login after the session ended), stop polling and show "Auto-refresh stopped. Reload the page." Never show raw errors.
- Show a status line with `aria-live="polite"`: "Updated HH:MM:SS UTC" after each successful refresh (UTC, from the browser clock).
- Load the script with `<script src="{{ url_for('static', filename='dispatch-refresh.js') }}" defer></script>` inside dispatch.html's content block. No inline script and no inline event handlers. Plain JavaScript, no libraries, no build step.
- The page must still work without JavaScript (the forms and table are unchanged; only ids and the status element are added). The fetched forms carry fresh CSRF tokens, which is fine.

Tests (tests/test_dispatch_refresh.py, pytest). Sign in through the real login form with its CSRF token as dispatcher `dana.ops@example.test` (copy the helpers from tests/test_crew.py and seed as it does; don't import from other test files). Cover at least:
- the dashboard contains both region ids, the status element with `aria-live="polite"`, a refresh interval of at most 5000 ms, and the script tag; it contains no inline `<script>` content and no `on...=` attributes;
- `GET /static/dispatch-refresh.js` returns 200 with JavaScript content and references both region ids;
- after `app.dispatch.api.record_delay` in another app context, a fresh `GET /dispatch/` shows the new estimated time inside the flights region (what the script swaps in);
- a signed-out `GET /dispatch/` redirects to /login (what the script detects to stop);
- if `node` is on PATH, run `node --check` on the script from the test (skip that test with `pytest.skip` when node is missing).
- name tests with T-IDs where they apply (T8 for the timing requirement, T6 for the redirect).

Run tests with the project's Python, from this folder, keeping pytest's temp files inside this folder:
`C:\Users\Konne\Projects\SkyConnectProject\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp=.agent-tmp`
Run your new file first, then the whole suite (168 tests pass before your change; all must still pass). Do not point temp folders anywhere else.

Finish with a short summary: files changed, test counts (yours and the full suite), and any ambiguity you resolved.
