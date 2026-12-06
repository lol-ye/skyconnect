You are Agent A on the SkyConnect project. Read AGENTS.md first, then docs/prompts/P-46-ui-contract.md (the shared class contract: follow it exactly), then app/static/style.css, app/templates/base.html and the templates listed below. Look at docs/screenshots/ui-before/*.png to see how the app looks now.

Task: give the app a polished, consistent look. You own the design system and the shared page frame.

Edit ONLY these files: app/static/style.css, app/templates/base.html, app/templates/login.html, app/templates/error.html, app/templates/devlogin.html, app/templates/audit.html, app/templates/placeholder.html. Do not create or modify any other file. Do not run git commands. Two other agents restyle the other templates in separate copies of the repo, using the classes from the contract; ignore them.

1. app/static/style.css: rewrite it as a small design system. Define CSS custom properties for colours, spacing, radius and shadow, then implement EVERY class in the contract, plus the global element styles it names. Keep working styles for the existing classes other templates still use: `.at-risk`, `.form-error`, `.delay-form` (and its label/input/button rules), `.table-scroll`, `.reservation-panel`, `.suggestion`, `.notice`, `.logout`, `.dev-banner`, `.dev-roles`, `.login-panel`, `#dispatch-refresh-status`. Style `.at-risk` and `.form-error` so they look good on their own. Plain CSS, no preprocessors, no external resources. Organise it with short section comments.
2. app/templates/base.html: a nicer top bar.
   - The brand becomes an inline SVG plane icon (with `aria-hidden="true"`) plus the word SkyConnect.
   - Show the signed-in role as a small badge next to the name.
   - Add a nav with links for the signed-in role, using `url_for` and only routes that exist: dispatcher → the dispatch dashboard and the audit log; scheduler → crew scheduling and the audit log; passenger → the passenger inbox. Mark the current page with `aria-current="page"` (compare `request.endpoint`). Nav link text for staff: "Flights", "Crew scheduling", "Audit log". For passengers use the existing `passenger_t('inbox')` text so it stays translated.
   - KEEP the passenger language switcher (same form, fields, ids, CSRF and `passenger_t` texts), the "Prototype · synthetic data only" notice, the logout form and the dev banner, with the same texts and translation logic. Style the switcher compactly (`.inline-form`, secondary button).
   - `<html lang>` logic, the title block and the stylesheet link stay. The top bar must wrap neatly at 375 px.
3. login.html, error.html, devlogin.html, placeholder.html: centred card layout (`.login-panel` / `.card`), clear heading, `.alert alert-danger` for the login error (keep its text and any `role`), primary buttons. error.html: show the status code subtly above the title if `code` is available; keep the title, message and home link texts.
4. audit.html: `.page-header`; the filter form as a compact `.inline-form` inside a `.card`; the results table inside a `.card` with `.table-scroll`; event types as `badge badge-info`; outcomes that start with "blocked" or "approved" may get a matching badge. Keep every text, field name and the error `role="alert"`.

Rules: all visible text stays exactly the same apart from the new nav link texts above; no inline scripts, no `on…=` or `style=` attributes; keep valid UTF-8; dispatcher and scheduler pages stay English.

Tests: run the whole suite with the project's Python, from this folder, keeping pytest's temp files inside this folder:
`C:\Users\Konne\Projects\SkyConnectProject\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp=.agent-tmp`
201 tests pass before your change; all must still pass. Do not edit tests. If a test fails because of your markup, change the markup, not the test.

Finish with a short summary: files changed, the full test count, the CSS custom properties you defined, and any contract class you interpreted.
