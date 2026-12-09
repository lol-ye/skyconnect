# Amey’s final submission review

Reviewed 2026-12-08 against main at b8a5bcc, including **SkyConnect Final Portfolio.pdf**, the nine-page final assignment brief, test evidence, applicable source interfaces and the repository artifacts. During publication, remote update f7ccd11 added only the editable Word portfolio; that update was integrated without replacing the reviewed PDF or application files. This review adds documentation only; the final PDF and application code are unchanged.

## Recommendation

**Ready from Amey’s assigned implementation and portfolio scope.** No blocking issue was found in sections 5, 7, 10–12, 14 or 15, or his section 13 contribution. This is a submission-readiness recommendation, not a guarantee of a grade or a record of actual submission.

## Portfolio checks

All 34 PDF pages were text-reviewed and rendered for a visual layout check. Contents page references match the section starts; diagrams, screenshots, tables and captions are present without observed clipping or overlap.

| Area | Result |
|---|---|
| Section 5, pp. 10–12 | Identity, lockout, role checks, CSRF, dispatcher delay/audit behavior and simulator limits match the source/tests. Login/403, delay, invalid input and passenger outage screenshots are included. The following passenger/crew pages show both complete workflows |
| Section 7, pp. 20–23 | Twelve selected prompts cover the brief’s areas; four prompt-to-output figures are present. Historical counts of 74/83/85 remain attached to their original milestones rather than represented as the final suite |
| Section 10, pp. 27–28 | Fifteen backlog items total 1,130 hours; developer and tester work is included |
| Section 11, pp. 28–29 | Four three-week sprints, matching totals, working dates and an editable Gantt source. January–March 2027 is explicitly hypothetical; the course deadline is December 9, 2026 |
| Section 12, pp. 29–30 | 840 developer + 290 tester hours = $113,000 labor; $33,900 overhead + $480 assumed tools = $147,380. Tester overtime and tool-price assumptions are explicit |
| Section 13, p. 31 | Correctly states the team received no instructor feedback; self-review is attributed separately and earlier A2 diagram edits are not falsely marked complete |
| Sections 14–15, pp. 31–34 | Amey’s reflection and AI-use declaration are included alongside teammates’ entries and the recorded confirmations; portfolio assembly is disclosed |
| Submission artifacts | Source/run instructions, architecture.svg, sqlite-erd.mmd, sprint-gantt.svg, tests, the final PDF and the editable Word portfolio are tracked. The GitHub repository is public, so the report’s source links do not require an instructor collaborator invitation |

The dashboard’s 3.9-second observation is properly limited to one measurement, not a 95th-percentile claim. Simplified compliance, simulated reservation integration, English-only default and out-of-scope production capabilities are disclosed. The earlier Markdown drafts are historical sources; the portfolio index now makes the final PDF’s precedence explicit.

## Runtime and CI evidence

- **P-60:** full suite **205 passed in 29.48s** on this Apple Silicon Mac, Python 3.12.13 and pinned dependencies. Application code and test files are unchanged since that run; this documentation review did not repeat the same full run.
- **P-60 actual startup:** `./run.sh --port 5050` initialized the synthetic database and served the live login/dashboard. Real dispatcher credentials and CSRF succeeded. Port 5000 is occupied by macOS Control Center.
- **P-61 Mac T8 rerun:** `.venv/bin/python -m scripts.t8_performance` passed: two committed notices visible within **1.125 ms**, **200/200** valid sequential HTTP responses within three seconds, nearest-rank **p95 0.610 ms**, maximum **7.286 ms**. This is a local sequential measurement, not a load test. It is a new run, separate from the three historical runs in the PDF.
- **CI at reviewed baseline b8a5bcc:** Windows and Ubuntu jobs both succeeded in Actions run [48010861696](https://github.com/lol-ye/skyconnect/actions/runs/48010861696).
- Current passenger tests and combined acceptance/restart evidence verify delay notices, actual rebooking, failure/rollback, idempotency and persistence. **Passenger behavior is no longer pending verification**; earlier dated notes correctly describe the previous stage.

## Corrections made during the final handoff

Recorded the real Mac startup result; corrected README’s leftover fixed-day seed sentence; marked the PDF as the authoritative submission report; supplied explicit Section11/Section12 anchors used by the PDF’s source links; replaced obsolete deadline/instructor-feedback placeholders in the project plan with confirmed information. Marked Amey’s final-review notice completed while preserving Nicholas’s outstanding notice. No PDF regeneration or application code change was needed.

## Submission actions outside this technical review

1. **Amey must complete the individual peer evaluation**, if not already submitted. It is separate from the group submission; this review cannot verify its LMS status.
2. The group uploader must submit the final PDF, source/run instructions and required editable artifacts by **December 9, 2026**, and retain the required Teams backup. This review does not perform those uploads or verify their completion.
3. Nicholas should acknowledge his own final-review notice. Amey’s recommendation does not stand in for another teammate’s personal approval.

Suggested message for Amey to send: “I reviewed my sections in the final PDF and the current repo. My side is good to submit. The Mac launcher and 205-test suite pass, and the source/evidence notes are up to date. I’ll make sure my individual peer evaluation is submitted.”
