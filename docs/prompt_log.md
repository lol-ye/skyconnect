# Prompt log (Part 5)

Record every significant prompt as it happens. Copy the prompt exactly. Commit messages start with the prompt ID (for example `P-07: add rebooking transaction`). At the end we choose the best 8–12 prompts for the portfolio and take 3–5 screenshots.

| ID | Date | Person | AI tool | Prompt (exact) | Purpose | Result / change |
|---|---|---|---|---|---|---|
| P-01 | 2026-11-21 | Konner | Claude Code (Claude Opus 5.5) | "Look at the pdfs in the directory" | Get a summary of A1–A3 and the final assignment instructions as context for planning | Summary of all four PDFs: requirement IDs, A2 subsystem owners, A3 architecture and decisions AD-01 to AD-08, final rubric and deliverables |
| P-02 | 2026-11-21 | Konner | Claude Code (Claude Opus 5.5) | "I want to create the overall plan and method of splitting the work with my 2 teammates, I know this is a big task so I am wondering if I should have opus 5.5 or astra 6.2 do that" | Choose a model for project planning | Advice on which model to use; led to getting two independent plans and comparing them |
| P-03 | 2026-11-21 | Konner | Codex CLI (GPT-6.2-Astra), prompt written by Claude Code | Full prompt: [`prompts/P-03-codex-plan-prompt.md`](prompts/P-03-codex-plan-prompt.md). Konner's request to Claude: "Prompt codex astra 6.2 to make the plan" | Independent project plan: scope, stack, work split, integration, schedule, backlog, budget, logs, risks | Codex wrote a plan: [`prompts/P-03-codex-plan-output.md`](prompts/P-03-codex-plan-output.md). Crew-only scope, $15,600 student-hours budget, schedule on a 12-week model |
| P-04 | 2026-11-21 | Konner | Claude Code (Claude Opus 5.5) | "Now I want you to make your own plan" | Second, independent plan, written without reading Codex's | Shared Claude Docs plan: two workflows, subsystem-based split, schedule counted back from the due date, architecture diagram, draft traceability matrix, tests, backlog, $147,380 budget |
| P-05 | 2026-11-21 | Konner | Claude Code (Claude Opus 5.5) | "compare the two plans" | Cross-check the two AI plans against each other | Side-by-side comparison. Each plan caught issues the other missed. Recommended Claude's plan as the base plus six items from Codex's |
| P-06 | 2026-11-21 | Konner | Claude Code (Claude Opus 5.5) | "make those edits but make it an md file titled "PROJECT_PLAN.md" so anyone who clones the repo can see it" | Merge the two plans into one file in the repo | `PROJECT_PLAN.md`: crew-first scope, route contract, `duty_periods` table, T9 boundary fixtures, injected-failure rollback test, restart demo step, two A3 findings. Claude checked the A3 claims against the PDF text before writing (see AI-03) |
| P-07 | 2026-11-21 | Konner | Claude Code (Claude Opus 5.5) | "init a git repo and commit the plan then push to my github as a new repo" | Set up version control | Private repo `skyconnect` with the plan on `main`; `.gitignore` added for PDFs |
| P-08 | 2026-11-21 | Konner | Claude Code (Claude Opus 5.5) | "The assignment asked for important prompts and any things AI may have gotten wrong and many other things, can you keep note of anything in our sessions that would fit those descriptions and anything else needed for the final document" | Start the evidence logs for Parts 5, 7 and the portfolio | `docs/prompt_log.md`, `docs/ai_issues.md` (AI-01 to AI-05), `docs/portfolio_notes.md`; Codex prompt and output saved in `docs/prompts/` |
| P-09 | 2026-11-21 | Konner | Claude Code (Claude Opus 5.5) | "can you add a CLAUDE and AGENTS.md to the repo to make things smoother for my team mates" | Give every teammate's AI agent the same project rules | `AGENTS.md` (shared rules: synthetic data, branches, schema ownership, code rules, evidence logging) and `CLAUDE.md` importing it |
| P-10 | 2026-11-21 | Konner | Claude Code (Claude Opus 5.5) | "tell me exactly why you chose the stack we are using briefly" | Get the justification for the stack, for the architecture section | Six reasons: minimal stack that covers Part 3, one install with no database server, server-side rules (A3 thin clients), built-in hashing and CSRF, pytest drives whole workflows, SQLite transactions for T5. Trade-off recorded as AD-09 |
| P-11 | 2026-11-21 | Konner | Claude Code (Claude Opus 5.5) | "start scaffolding the app skeleton" | Initial application setup (Part 5 area) | Branch `konner/scaffold`: app factory, one module per A3 service, working event bus with `transaction()`, `require_role`, friendly error pages, placeholder pages, stubs for Nicholas and Amey, 33 passing tests, README. One test bug found and fixed (AI-06) |
| P-12 | 2026-11-21 | Konner | Claude Code (Claude Opus 5.5) directing two parallel Codex CLI agents (GPT-6.2-Sol) | "yes and just commit and push when all tests pass. also use sol 6.2 agents in parallel for building". Claude wrote a shared spec ([`prompts/P-12-part117-spec.md`](prompts/P-12-part117-spec.md)) and two agent prompts ([A](prompts/P-12-agentA-prompt.md), [B](prompts/P-12-agentB-prompt.md)) | SkyConnect workflow (Part 5 area): the simplified Part 117 check, with tests written independently of the implementation | Agent A implemented `app/compliance/api.py` and `app/crew/api.py`; Agent B wrote 30 tests in `tests/test_compliance.py` from the spec alone. 63 of 63 tests passed on the first combined run. Mutation check: deliberately loosening each boundary made tests fail. Branch `konner/part117-check` |

## Prompts to consider for the portfolio

- **P-03:** shows a structured prompt with explicit constraints (synthetic data, placeholders for unknowns, known issues to fix).
- **P-05:** shows using one AI's output to check another's, which is verification evidence for Part 7 and the declaration.
- **P-06:** shows an AI's claim being checked against the source before it was used.

## Screenshots to take

- [ ] The comparison table from P-05 (Claude Code terminal)
- [ ] The architecture diagram in `PROJECT_PLAN.md` as GitHub renders it
- [ ] One prompt and the code it produced, per person, once building starts
- [ ] A before-and-after of one AI mistake being fixed
