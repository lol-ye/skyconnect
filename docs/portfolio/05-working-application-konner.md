# 5. Working application · crew, compliance, override and platform contribution

*Contribution by Konner Bowles, 2026-12-06, for the compiled section 5. Evidence: [test results](../test_results.md) (P-33 to P-35, P-40, P-45), [testing, T4–T7, T9, T10](08-testing.md), [screenshots](../screenshots/ui-after/), [run instructions](../../README.md).*

My part of the prototype is the crew workflow from the brief: *crew assignment → rest requirement checked → conflict detected → scheduler notified → assignment changed → event recorded*. I also built the platform the other modules run on: the app skeleton, the event bus and the audit log.

## What was built

| Capability | How it behaves | Evidence |
|---|---|---|
| Pilot assignment | The scheduler (`sam.sched@example.test`) sees today's and upcoming flights, opens one, and proposes a pilot for the captain or first-officer slot. The duty window is the flight's estimated times, so a delay moves it | `test_compliant_assignment_is_approved_with_duty_check_and_audit`; `test_captain_and_first_officer_fill_separate_slots` |
| Part 117 check | Every proposal goes through one central check (`app/compliance/api.py`, AD-03) with three **simplified** rules: (1) no overlapping duty, (2) at least 10 h rest before and after, (3) a duty period of at most 13 h. All times are UTC. The page says the rules are simplified | T9: boundary tests in `tests/test_compliance.py`, such as 9 h 59 min of rest failing and 10 h passing |
| Conflict alert | A failed check blocks the assignment and shows the scheduler which rule failed and by how much. The flight list marks the flight "Conflict" | T9: `test_t9_rest_violation_blocks_approval_and_alerts_the_scheduler` |
| Suggested replacement | A blocked slot suggests only pilots of the same role who pass all three rules at that moment. A pilot whose check is unknown is never suggested | `test_blocked_assignment_suggests_only_compliant_pilots_of_the_same_role`, `test_unknown_check_is_never_suggested` |
| Override with a reason | The scheduler can override with any pilot, but must give a reason, and the override is checked again. An illegal override is refused and logged as `OverrideBlocked`; a legal one is approved and logged as `OverrideApplied` with who, when and why. A stale form gets 409 | T10: `test_t10_override_without_a_reason_is_refused`, `test_t10_illegal_override_is_blocked_and_logged`, `test_t10_legal_override_after_a_delay_is_approved_and_logged`, `test_t10_stale_form_gets_409_and_changes_nothing` |
| Check failure | If duty history is missing or the check itself fails, the result is "unknown", never a pass. The proposal is saved as pending with a 503 message and a Retry check button, and already approved crew is untouched | T7: `test_t7_missing_history_leaves_the_assignment_pending_and_keeps_approved_crew`, `test_t7_error_inside_the_check_is_unknown_not_a_500` |
| Re-check after a delay | The crew module subscribes to `FlightDelayed`. When a dispatcher delays a flight, its approved pilots are checked again; a pilot who now fails is blocked, and one whose check is unknown becomes pending | `tests/test_crew_recheck.py` |
| Security | Only the scheduler role can use the crew pages; a dispatcher's override attempt gets 403 and changes nothing; every form needs a CSRF token; bad input (unknown pilot, unknown flight) gets a clear error and changes nothing | T6: `test_t6_dispatcher_cannot_override_and_nothing_changes`, `test_t6_passenger_gets_403_on_scheduler_pages`; T4: `test_t4_unknown_or_invalid_crew_id_is_rejected` |
| Event bus and audit log | Every change and its `event_history` row commit in one transaction, or neither does; subscribers run after the commit. `event_history` is insert-only, enforced by database triggers. Dispatchers and schedulers can filter the audit log by event type and record, and it names who acted | `tests/test_events.py`, `tests/test_audit.py`; T5: `tests/test_crew_restart.py` |

All crew data is synthetic. The seed has three pilots before SC205 (Atlanta to Miami): Jordan Lee (first officer, 8 h rest), Casey Vale (first officer, 12 h rest) and Morgan Lane (captain, 13 h rest).

## The crew workflow in the app

The screenshots below were taken by `scripts/take_screenshots.mjs` on a fresh synthetic database (demo step 6).

**1. Conflict detected and the scheduler notified.** Sam assigns Jordan Lee to SC205 after only 8 hours of rest. The check fails rule 2, the assignment is blocked, and the page suggests Casey Vale.

![Jordan Lee blocked by rule 2, with Casey Vale suggested](../screenshots/ui-after/16-crew-blocked.png)

**2. An override that breaks a legal limit is refused.** An override with no reason is refused. With a reason ("Crew shortage") it is checked again, still breaks rule 2, and is blocked. The attempt is logged.

![An override with a reason is still blocked](../screenshots/ui-after/18-crew-override-blocked.png)

**3. Assignment changed.** Sam picks the suggested pilot with a reason. Casey Vale passes all three rules and is approved.

![Casey Vale approved as the replacement](../screenshots/ui-after/19-crew-replacement-approved.png)

**4. Event recorded.** The audit log shows every step: `ComplianceViolationDetected`, `OverrideBlocked` and `OverrideApplied`, with who acted, when and the reason.

![Audit log with the crew workflow events](../screenshots/ui-after/21-audit-log.png)

The whole sequence is also one automated test, `test_demo_step_6_end_to_end`, which checks the status codes, the final assignment and the three audit rows in order.

## Demonstrating this contribution

Start the app with `.\run.ps1 -Reset` (Windows) or `./run.sh --reset` (Mac/Linux) so the demo timing is fresh, then:

1. **Crew workflow (demo step 6).** Sign in as `sam.sched@example.test` (synthetic password `SkyConnect-demo`), open SC205 and follow the four steps above.
2. **Persistence (step 7).** Stop the server with Ctrl+C, start it again with `.\run.ps1` (no reset) and reload. The approved assignment, the blocked attempt and every audit row are still there. `tests/test_crew_restart.py` checks the same thing in a second process.
3. **Traceability (step 8).** Open section 6, follow REQ-CM-006 to `override()` in `app/crew/assignments.py`, and run its tests with `pytest tests/test_crew.py -k t10`.

## Limits

- The Part 117 rules are **simplified**. The real flight-duty limit depends on Part 117 Table B (9 to 14 hours); the prototype uses a flat 13 hours and does not model cumulative limits.
- The scheduler chooses each pilot; the system checks and suggests but does not build a roster by itself (REQ-CM-001 is partially implemented).
- A delay re-checks only the delayed flight's own crew, not the pilots' later flights.
- There is no offline crew app (REQ-CM-005, out of scope).
