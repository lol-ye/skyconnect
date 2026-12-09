# Final portfolio

**Submission version:** [SkyConnect Final Portfolio.pdf](../../SkyConnect%20Final%20Portfolio.pdf) at the repository root, 34 pages. Konner’s Word/PDF final edit supersedes the Markdown source drafts below. Do not rebuild the submission from these older drafts or interpret their historical missing-evidence notes as the current status.

**Amey’s final review, 2026-12-08:** sections 5, 7, 10–12 and 14–15 reviewed in the PDF; section 13 correctly reports no instructor feedback. The PDF includes four AI-process figures, application screenshots, the Gantt chart, editable-diagram references, reconciled 1,130-hour/$147,380 planning tables and the confirmed reflections/declarations. No blocking item was found in Amey’s assigned scope. [Review evidence and remaining submission actions](../submission_review_amey.md).

The Mac startup check passes (P-60, port 5050); the full local suite passed 205 tests. Passenger workflow and outage verification are complete in the current code/evidence. Older 85-test and pending-passenger statements below describe their dated sessions.

## Historical Markdown draft index

The files below preserve the source material and original ownership. Their status cells and handoff notes describe earlier drafts, not the final PDF’s submission status.

| # | Section | Owner | File | Status |
|---|---|---|---|---|
| 1 | Executive summary | Konner | — | Written last |
| 2 | SkyConnect problem | Konner | [`02-skyconnect-problem.md`](02-skyconnect-problem.md) | Updated 2026-12-06 to the build |
| 3 | Key requirements | Nicholas | [03-key-requirements.md](03-key-requirements.md) | Draft for review |
| 4 | Final architecture / database design | Konner (architecture), Nicholas (ERD) | [`04-architecture.md`](04-architecture.md) | Architecture updated 2026-12-06 with the as-built diagram ([`figures/architecture.svg`](figures/architecture.svg)); [editable ERD in section 4.6](04-architecture.md#46-database-design) |
| 5 | Working application | Konner compiles; each writes their slice | [Dispatch](05-working-application-amey.md) · [Passenger and database](05-working-application-nicholas.md) · [Crew and platform](05-working-application-konner.md) | All three contributions drafted; final compilation pending |
| 6 | Requirements traceability | Konner | [`06-traceability.md`](06-traceability.md) | Updated 2026-12-06 to the current build; final unless features change |
| 7 | AI development process | Amey | [`07-ai-development-process.md`](07-ai-development-process.md) | Draft: ten recorded prompts; four authentic screenshots still needed |
| 8 | Testing | Nicholas | [08-testing.md](08-testing.md) | Draft for review |
| 9 | AI problems found and corrected | Nicholas | [09-ai-problems.md](09-ai-problems.md) | Draft for review |
| 10 | Product backlog | Amey | [`10-product-backlog.md`](10-product-backlog.md) | Draft: 15 items, 1,130 hours |
| 11 | Sprint plan / timeline | Amey | [`11-sprint-plan-timeline.md`](11-sprint-plan-timeline.md) | Draft: four three-week sprints; dates are planning assumptions |
| 12 | Staffing and budget | Amey | [`12-staffing-budget.md`](12-staffing-budget.md) | Draft: $147,380; basis and tool allowance need team confirmation |
| 13 | Feedback received and improvements | Nicholas | [Combined draft](13-feedback-improvements.md) · [Amey’s contribution](13-feedback-amey.md) | Awaiting marked submissions and revised pages |
| 14 | Lessons learned | Amey | [`14-lessons-learned.md`](14-lessons-learned.md) | All three paragraphs drafted (Konner’s added 2026-12-06). |
| 15 | AI-use declaration | Amey | [`15-ai-use-declaration.md`](15-ai-use-declaration.md) | Draft from logs; each teammate must confirm actual tools and use |

Raw material for several sections is already in `docs/` (prompt log, AI issues, test results, portfolio notes) and in `PROJECT_PLAN.md`.

The assignment asks for a concise report: summaries and key artifacts, not full copies of Assignments 1–3.


## P-20 draft review and evidence still needed

Drafts dated 2026-12-03 follow the final assignment brief, *ECE412-Final Group Assignment.pdf* (local source: `/Users/ameymalhotra/Downloads/ECE412-Final Group Assignment.pdf`, nine pages), the repo plan, prompt/AI-issue logs and the P-19 test evidence. Sections 5 and 13 are Amey’s contributions for the compiling owners; existing sections 2, 4 and 6 were preserved.

At P-20 the latest recorded full suite was **85 passed in 4.24s**, Python **3.12.13**, applicable pinned dependencies. Documentation drafting did not rerun pytest or change application code. Passenger notification, rebooking and passenger-facing outage behavior remain **pending verification**. The 85-test total does not prove the brief’s complete-workflow requirement or unmeasured performance requirements.

Before final compilation:

- Supply 3–5 genuine prompt-to-output screenshots; section 7 proposes four, including a recorded correction.
- Recover instructor comments for Amey’s A1–A3 sections and pair them with revised editable artifacts and final page/figure references. The checked local PDFs/Word copies and email search did not supply that feedback.
- Confirm the course deadline/demo date and the hypothetical January–March 2027 planning baseline; confirm the budget/tool allowance and peak tester availability.
- Review Amey’s first-person reflection; collect Konner’s and Nicholas’s paragraphs; have each person verify their AI declaration entry.
- Complete passenger integration and full-workflow acceptance evidence, measure required performance, and update the older traceability/status prose with the compiling owners. Section 2 currently describes intended workflows in present tense and section 6 predates the identity/dispatch work; neither should be submitted unchanged as current evidence.
- Check final PDF figure readability and gather final editable diagrams; each person must complete the separate individual peer evaluation.

No instructor attribution, screenshot, teammate endorsement, acceptance result or signature was fabricated. Drafts and all prior work remain local and uncommitted on amey/identity-dispatch.


## P-21 publication update (2026-12-03)

The user subsequently authorized pushing the work. Fresh pre-push verification passed **85 tests in 4.02s**, Python 3.12.13 with pinned dependencies; this supersedes the earlier runtime as the latest recorded run while preserving the original P-19 evidence. The publication target is amey/identity-dispatch. Nicholas’s database commits have now landed on remote main through ce9675e; earlier branch/local-only notes above describe the state at their original sessions. Draft review gaps and pending passenger verification still apply.

## December 5 handoff

The combined passenger and dispatcher acceptance run, restart evidence and two dated performance runs are in [section 8](08-testing.md). Nicholas’s [review findings for sections 7, 10–12, 14 and 15](../portfolio_notes.md#p-30-portfolio-review) supersede the December 3 passenger status.
