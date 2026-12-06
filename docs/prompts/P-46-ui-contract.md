# P-46 UI refresh: shared class contract

All three agents get this contract. Agent A implements every class below in `app/static/style.css`. Agents B and C only use these classes in their templates and never edit CSS. No agent invents other class names for styling.

## Look and feel

A calm, modern operations console: system font stack, white cards on a light grey-blue page, one blue accent, generous spacing, 8 px radius, soft 1 px borders and a very light shadow. No external fonts, CDNs, images or frameworks: the app must work offline. Text contrast meets WCAG AA. Status is never shown by colour alone: the text stays in the badge. Every focusable element has a visible focus ring. Pages work from 375 px wide up (tables scroll sideways inside `.table-scroll`).

## Classes

| Class | Use |
|---|---|
| `.page-header` | wraps the page `h1` and an optional `p.subtitle` (muted lead text) |
| `.card` | white panel with border, radius, padding; `h2` inside it is the card title |
| `.stack` | vertical spacing between children (for a card's contents or a page section) |
| `.actions` | a row of buttons and links with a gap, wrapping on small screens |
| `.back-links` | the "Back to …" / "Audit log" links at the bottom of a page |
| `button` (global) | primary button: filled accent |
| `.btn` | an `a` styled as a primary button |
| `.btn-secondary` | outlined button (on `button` or `a.btn`) |
| `.btn-danger` | red button for overrides and the outage switch |
| `.form-grid` | stacked label + field pairs in a form (labels above fields) |
| `.inline-form` | label, field and button in one row, wrapping on small screens |
| global `input`, `select` | consistent padding, border, radius, focus ring |
| `.badge` + one of `.badge-success`, `.badge-warning`, `.badge-danger`, `.badge-info`, `.badge-neutral` | small rounded status pill |
| `.alert` + one of `.alert-success`, `.alert-warning`, `.alert-danger`, `.alert-info` | message box with a coloured left border |
| global `table` | inside a card look: shaded header row, row hover, comfortable padding |
| `.num` | right-aligned, tabular figures (seats, minutes) |
| `.cell-stack` | stacks a cell's contents vertically with a small gap |
| `.flight-list` | responsive grid of flight cards |
| `.flight-card` | a `.card` variant for one flight |
| `.flight-card-header` | top row: flight number on the left, status badge on the right |
| `.flight-number` | bold flight number |
| `.route` | large "MIA → ATL" |
| `.flight-times` | a `dl` of label/value pairs (Scheduled, Estimated, Seats) laid out in columns |
| `.muted`, `.small` | muted colour; smaller text |

## Status to badge

| Status text | Badge |
|---|---|
| Scheduled, Available | `badge-neutral` |
| Approved, Pass, Confirmed, Rebooked | `badge-success` |
| Delayed, Pending, Needs re-check, Not checked, Unknown | `badge-warning` |
| Blocked, Conflict, At risk, Fail, Cancelled, Outage active | `badge-danger` |
| Event types in the audit log | `badge-info` |

## Must not change (all agents)

- Visible text. Every word on every page stays exactly the same (tests check text, and the passenger pages are translated through `passenger_t`). You may add `aria-*` attributes. Don't add new visible words except where your prompt allows it.
- Form `action`s, `method`s, field `name`s and values, hidden inputs, CSRF tokens, element `id`s, `data-*` attributes and the `suggestion` class on the crew suggestion form. `scripts/take_screenshots.mjs` and `app/static/dispatch-refresh.js` find forms and regions by these.
- No inline `<script>`, no `on…=` attributes, no `style=` attributes.
- Python files, tests, routes and `requirements.txt`. Don't edit them.
