You are Agent C on the SkyConnect project. Read AGENTS.md first, then docs/prompts/P-46-ui-contract.md (the shared class contract: follow it exactly), then app/templates/passenger_inbox.html, app/templates/passenger_alternatives.html, app/templates/passenger_confirmation.html, app/passenger/routes.py and app/passenger/i18n.py. Look at docs/screenshots/ui-before/06-08, 11 and 13 to see how these pages look now.

Task: make the passenger pages friendly and modern, using ONLY the contract classes. Another agent is writing the CSS for those classes at the same time in a separate copy of the repo, so you won't see them styled; trust the contract. A third agent restyles the staff pages; ignore both.

Edit ONLY these files: app/templates/passenger_inbox.html, app/templates/passenger_alternatives.html, app/templates/passenger_confirmation.html. Do not create or modify any other file (no CSS, no Python, no i18n.py, no tests). Do not run git commands.

What to do:
- Every page: `.page-header` for the h1; bottom links in `.back-links`.
- Inbox: each notice is a `.card` with the notice text prominent, the time muted and small, and the "view alternatives" link as an `a.btn`. The empty state is a muted `.card`.
- Alternatives: show each alternative flight as a `.flight-card` inside a `.flight-list` instead of a table row: `.flight-card-header` with `.flight-number` and (if the page shows a status) a status badge, `.route` "MIA → ATL", and a `dl.flight-times` with the same labels and values the table shows now (the column headers become the `dt` labels, with the same `passenger_t` texts). The Rebook form stays inside each card, unchanged apart from layout. The empty state is a muted `.card`. If the page shows an error message, use `.alert alert-danger` with `role="alert"`.
- Confirmation: success uses `.alert alert-success` with `role="status"` inside a `.card`, with a clear heading; the error branch (for example the reservation outage "Reservation system unavailable. Your original booking is unchanged.") uses `.alert alert-danger` with `role="alert"`.
- Status badges follow the contract's status table.

Must keep: every text comes from `passenger_t(...)` or `passenger_notice(...)` exactly as now (pages are translated into English, Spanish, Portuguese and Haitian Creole; don't add new visible words). Flight numbers, times and seat counts stay as they are (UTC). Every form `action`, `method`, field name, hidden input (`request_id`, `version`, `to_flight_id`) and CSRF token stays exactly.

Tests: run the whole suite with the project's Python, from this folder, keeping pytest's temp files inside this folder:
`C:\Users\Konne\Projects\SkyConnectProject\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp=.agent-tmp`
201 tests pass before your change; all must still pass (tests/test_passenger.py and tests/test_passenger_i18n.py check the translated texts). Do not edit tests. If a test fails because of your markup, change the markup, not the test.

Finish with a short summary: files changed, the full test count, and anything in the contract you had to interpret.
