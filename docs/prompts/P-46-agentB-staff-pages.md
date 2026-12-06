You are Agent B on the SkyConnect project. Read AGENTS.md first, then docs/prompts/P-46-ui-contract.md (the shared class contract: follow it exactly), then app/templates/dispatch.html, app/templates/crew_home.html, app/templates/crew_flight.html, app/static/dispatch-refresh.js, and the routes that render them (app/dispatch/routes.py, app/crew/routes.py). Look at docs/screenshots/ui-before/03-05, 12 and 14-20 to see how these pages look now.

Task: restyle the dispatcher dashboard and the two crew scheduling pages using ONLY the contract classes. Another agent is writing the CSS for those classes at the same time in a separate copy of the repo, so you won't see them styled; trust the contract. A third agent restyles the passenger pages; ignore both.

Edit ONLY these files: app/templates/dispatch.html, app/templates/crew_home.html, app/templates/crew_flight.html. Do not create or modify any other file (no CSS, no JavaScript, no Python, no tests). Do not run git commands.

What to do:
- Every page: `.page-header` with the h1 and its lead paragraph as `p.subtitle`; main content inside `.card`s; bottom links in `.back-links`.
- Status cells become badges using the contract's status table: flight status (Scheduled, Delayed, Cancelled), "At risk", assignment status (Approved, Blocked, Pending), "Conflict", "Needs re-check", "Not checked", check results (Pass, Fail, Unknown) and the reservation simulator status (Available / outage). Keep each word exactly as it is now. Where the text currently uses the `at-risk` class, use `badge badge-danger` (or `badge-warning` for "Needs re-check") and keep the text.
- Messages: the crew page's result message (not approved, approved, pending/retry) and the dispatcher's validation error become `.alert` boxes with the matching variant (danger for blocked or rejected input, success for approved, warning for pending or retry). Keep their texts and any `role` attributes; add `role="alert"` to errors and `role="status"` to success messages if they have none.
- Forms: the delay form, the crew assign form, the override form and the suggestion form get tidy layouts (`.form-grid` or `.inline-form`, keeping the existing `delay-form` class where it is). Override and "Simulate an outage" buttons get `.btn-danger`; "Replace with …" stays primary; "Retry check", "Re-check and apply" and filter-like actions get `.btn-secondary`. "Assign crew" links in crew_home become `a.btn.btn-secondary`.
- Tables keep their columns and `scope` attributes; use `.cell-stack` for cells with several items, `.num` for numbers.

Must keep (the dashboard refreshes itself every 4 s with app/static/dispatch-refresh.js, which swaps regions by id): `id="flights-region"`, `id="outage-region"`, the `data-refresh-ms` attribute, the status element with `aria-live="polite"` and its id, the deferred script tag. Keep every form `action`, `method`, field name, hidden input, CSRF token, the `suggestion` class and all visible text exactly.

Tests: run the whole suite with the project's Python, from this folder, keeping pytest's temp files inside this folder:
`C:\Users\Konne\Projects\SkyConnectProject\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp=.agent-tmp`
201 tests pass before your change; all must still pass. Do not edit tests. If a test fails because of your markup, change the markup, not the test.

Finish with a short summary: files changed, the full test count, and the status-to-badge choices you made.
