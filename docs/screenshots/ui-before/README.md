# Screenshots: ui-before

Taken 2026-12-06T03:42 UTC by `scripts/take_screenshots.mjs` on a throwaway database with the synthetic seed data.

| File | Screen |
|---|---|
| `01-login.png` | Login page |
| `02-login-wrong-password.png` | Wrong password: generic error that doesn't say which field was wrong |
| `03-dispatch-dashboard.png` | Dispatcher dashboard before any delay |
| `04-dispatch-invalid-delay.png` | Input validation: a delay of -30 minutes is rejected |
| `05-dispatch-after-delay.png` | SC101 delayed by 3 hours and marked at risk |
| `06-passenger-inbox.png` | Passenger inbox with the delay notice |
| `07-passenger-alternatives.png` | Alternative flights for the delayed booking |
| `08-passenger-confirmation.png` | Rebooking confirmation on SC105 |
| `09-forbidden.png` | A passenger opening the scheduler page gets 403 |
| `10-not-found.png` | Another passenger's booking ID gets 404 |
| `11-passenger-inbox-spanish.png` | Passenger inbox in Spanish |
| `12-dispatch-outage-on.png` | Dispatcher turns on the reservation-system outage |
| `13-passenger-outage-error.png` | Rebooking during the outage: friendly error, booking unchanged |
| `14-crew-home.png` | Scheduler's flight list |
| `15-crew-flight.png` | Crew page for SC205 before any assignment |
| `16-crew-blocked.png` | Jordan Lee after 8 hours of rest: Part 117 rule 2 blocks the assignment |
| `17-crew-override-no-reason.png` | An override without a reason is refused |
| `18-crew-override-blocked.png` | An override with a reason is still blocked and logged |
| `19-crew-replacement-approved.png` | Picking the suggested compliant pilot gets approved |
| `20-crew-home-after.png` | Flight list after the crew workflow |
| `21-audit-log.png` | Audit log with every step |
