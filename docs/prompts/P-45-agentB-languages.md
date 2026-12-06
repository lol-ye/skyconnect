You are Agent B on the SkyConnect project. Read AGENTS.md and the route table in PROJECT_PLAN.md first, then app/passenger/ (routes.py, rebooking.py, notifications.py), app/templates/base.html and the three passenger templates.

Task: the stretch item "a language switch for English, Spanish, Portuguese and Haitian Creole" (REQ-PP-004, NFR-USA-002: "Core notification and rebooking workflows work in all four languages").

Edit ONLY these files: app/passenger/routes.py, app/passenger/rebooking.py (only if needed to carry a message key), app/templates/base.html, app/templates/passenger_inbox.html, app/templates/passenger_alternatives.html, app/templates/passenger_confirmation.html, and create app/passenger/i18n.py and tests/test_passenger_i18n.py. Do not create or modify any other file. Do not edit docs/, app/schema.sql or requirements.txt. Do not run git commands. Two other agents work on other features in separate copies of the repo; ignore them.

Requirements:
- No new dependencies. Put the translations in a plain Python dict in app/passenger/i18n.py, keyed by language code: "en", "es", "pt", "ht". English is the default and the fallback for any missing key.
- Add one route: `POST /passenger/language`, `@require_role("passenger")`, form field `lang` (one of the four codes) plus the CSRF token. It stores the choice in the session (`session["lang"]`) and redirects. An unknown code returns 400 with a friendly message and changes nothing. Never redirect to a URL taken from the request unless it is a relative path that starts with "/passenger/" (no "//", no scheme); otherwise redirect to the passenger home. This is a new row in the route table: name it in your summary so the owner can announce it.
- Every passenger page (inbox, alternatives, confirmation, and the rebooking error responses such as the reservation outage "Reservation system unavailable. Your original booking is unchanged.") renders in the chosen language: headings, table headers, buttons, links, empty states and error messages. Show a small language switcher (a select plus a submit button, POST with CSRF) on passenger pages only, with each language named in itself (English, Español, Português, Kreyòl ayisyen).
- base.html: set `<html lang="...">` from the session language on passenger pages (default "en"), and translate the shared header text ("Signed in as", "Log out", "Prototype · synthetic data only") only when the signed-in role is passenger. Dispatcher and scheduler pages must stay exactly as they are now in English. Keep base.html valid UTF-8.
- Notices are stored in English in the notifications table (for example "Your flight SC101 has been delayed by 180 minutes." or "Your flight (reference 101) has been delayed."). Translate them at display time by matching those known formats in i18n.py; any other text is shown unchanged. Do not change how notices are stored.
- Flight numbers, times and seat counts are not translated. Times stay UTC.
- Translations are machine-generated for a prototype: keep them short and plain. Add a comment at the top of i18n.py saying that they need review by a native speaker before real use.
- Rules: role checks on the server, CSRF on the POST, friendly errors only, no stack traces.

Tests (tests/test_passenger_i18n.py, pytest). Use the `app`, `client` and `login_as` fixtures from tests/conftest.py and seed with `init_db(seed_data)` as tests/test_passenger.py does, or sign in through the real login form with its CSRF token (copy helpers; don't import from other test files). Cover at least:
- for each of the four languages: the inbox shows the translated delay notice, the alternatives page and the confirmation page show translated text, and the outage error is translated (use `app.dispatch.api.set_reservation_outage(True)` inside an app context);
- English by default; the choice persists across pages in the session; `<html lang>` matches;
- an unknown language code gives 400 and keeps the old choice; a missing CSRF token is rejected; a dispatcher or scheduler gets 403 on `POST /passenger/language`; the redirect never goes to an outside URL;
- dispatcher and scheduler pages are unchanged in English even if a passenger session language was set earlier in the same browser;
- name tests with T-IDs where they apply (T3 for the passenger workflow, T6 for authorization, T4 for invalid input, T7 for the outage message).

Run tests with the project's Python, from this folder, keeping pytest's temp files inside this folder:
`C:\Users\Konne\Projects\SkyConnectProject\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp=.agent-tmp`
Run your new file first, then the whole suite (168 tests pass before your change; all must still pass). Do not point temp folders anywhere else.

Finish with a short summary: files changed, the new route, test counts (yours and the full suite), and any ambiguity you resolved.
