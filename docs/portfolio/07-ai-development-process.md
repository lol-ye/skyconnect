# 7. AI development process

*Draft by Amey Malhotra, 2026-12-03. Assignment brief: Part 5, pp. 3–4. Sources: [prompt log](../prompt_log.md), [AI issues](../ai_issues.md), [test evidence](../test_results.md) and [project plan](../../PROJECT_PLAN.md). Historical teammate tool names and model labels below follow the logs and need teammate confirmation before submission.*

We used prompts to develop a scoped prototype from the earlier SkyConnect requirements and architecture. The shared plan and AGENTS.md established ownership, synthetic-data restrictions, route and event contracts, transaction rules and evidence logging. Generated output was evaluated against those contracts and actual test results. Significant prompts and corrections were retained so the portfolio can show how a request led to code, verification or a revised decision.

The ten entries below are a concise selection from the existing log. Quoted short prompts are the recorded wording; links preserve longer prompts. Some broad prompts produced several features. Their results are evidence of generated output, not evidence that the prompt explicitly specified every resulting feature.

| Prompt | AI tool | Purpose | Result/change and evaluation |
|---|---|---|---|
| P-03: [full planning prompt](../prompts/P-03-codex-plan-prompt.md) | Codex CLI, GPT-6.2-Astra | Independently plan scope, architecture, ownership and delivery | Produced a second plan. Comparison exposed a student-schedule mismatch and a different budget basis; the plans were reconciled rather than accepted unchanged |
| P-05: “compare the two plans” | Claude Code, Claude Opus 5.5 | Evaluate competing AI plans | Comparison identified omissions and informed the merged plan; source checking remained necessary |
| P-06: exact request in the [prompt log](../prompt_log.md) | Claude Code, Claude Opus 5.5 | Save the reconciled plan as PROJECT_PLAN.md | Added route contracts, rest fixtures and rollback/restart checks. A claim about A3 pagination was corrected against the source (AI-03) |
| P-11: “start scaffolding the app skeleton” | Claude Code, Claude Opus 5.5 | Initial application setup | Generated module structure, event transactions, role checks and tests. Five initial test failures exposed an HTML-escaping assertion error; corrected run: 33 passed (AI-06) |
| P-12: [shared specification](../prompts/P-12-part117-spec.md), [implementation prompt](../prompts/P-12-agentA-prompt.md), [test prompt](../prompts/P-12-agentB-prompt.md) | Claude Code directing Codex CLI, GPT-6.2-Sol | Build simplified crew compliance logic and independent tests | Recorded combined run: 63 passed. Mutation checks demonstrated boundary-test sensitivity. This is rule-level evidence, not proof of a completed scheduler UI |
| P-14: “add the dev sign-in shortcut so I can see crew pages” | Claude Code, Claude Opus 5.5 | Inspect role pages while real authentication was pending | Added an opt-in shortcut, warning banner and access tests. It is development tooling and is not used as evidence of real login |
| P-16: [full database prompt](../prompts/P-16-database.md) | Codex, GPT-6 | Generate database schema, synthetic data and reset verification | Added the shared schema and seed. A missing application context was corrected (AI-10); recorded suite: 74 passed |
| P-17: exact ERD request in the [prompt log](../prompt_log.md) | Codex, GPT-6 | Explain the database with an editable diagram | Generated an ERD checked against SQLite metadata: 10 tables, 10 primary keys and 13 foreign-key relationships |
| P-18: [recorded request and follow-up](../prompts/P-18-identity-dispatch.md) | Codex, GPT-6 | Build Amey’s identity, dispatch and simulator slice | Generated login/dispatcher pages, credential checks, lockout, CSRF-protected forms, role restrictions, delay auditing and tests. Corrected canonical dispatcher redirects (AI-12); recorded early suite: 83 passed using copied dependencies |
| P-19: [full continuation prompt](../prompts/P-19-original-clone-continuation.md) | Codex, GPT-6 | Restore the work to the original clone and verify its boundaries | Verified all 14 transferred files, installed pinned dependencies, checked delay persistence, rollback and adapter outage behavior. Final run: 85 passed in 4.24s; corrected branch-history claim (AI-13) |

This selection covers setup, database generation, authentication, generated UI, a SkyConnect rules component, debugging, security controls and testing/error handling. A separate wireframe-generation session is not evidenced in the current records; the login and dispatcher templates provide generated UI evidence. Security evidence comes from the implemented controls and tests, not from an unrecorded claim of a penetration test or dedicated security review prompt.

## Verification and iteration

P-18 initially changed the dispatcher endpoint’s canonical URL and broke the expected redirect. Registering `/dispatch/` as canonical while preserving `/dispatch/flights` as an alias fixed the contract (AI-12). P-19 corrected an AI statement that confused all-branch history with main-branch ancestry before selecting Nicholas’s database base (AI-13). These examples show why generated code and status statements both need evidence checks.

The latest recorded **85 passing tests** use Python 3.12.13 with applicable pinned dependencies and include 11 identity/dispatch cases. Tests exercise actual Flask requests, session roles, CSRF, SQLite writes, persisted events and adapter outcomes. Passenger notification, rebooking and passenger-facing outage behavior remain pending verification. No elapsed pytest runtime is presented as a request-latency measurement; T8 remains open.

## Screenshot evidence still required

No authentic prompt-to-output screenshots are included with this draft. Collect four figures from the original session history where available; do not reconstruct a historical screen and label it as original evidence.

| Proposed figure | Meaningful evidence to capture | Status |
|---|---|---|
| 7.1 | Konner’s setup or compliance prompt, resulting code and relevant test output | Needed from Konner |
| 7.2 | Nicholas’s P-16/P-17 prompt and generated schema/ERD with its verification | Needed from Nicholas |
| 7.3 | Amey’s P-18 prompt with generated login/dispatch code or running synthetic-data UI | Needed from Amey’s session history |
| 7.4 | A genuine before/after of AI-12 or another recorded error, its correction and passing check | Needed; select an error with recoverable evidence |

Captions should identify prompt ID, person, tool, output and what was checked. These four figures would satisfy the brief’s 3–5 range once supplied. The present draft does not claim screenshot completion.

**December 5 review update.** T3 passed from the dispatcher dashboard through passenger confirmation. The passenger outage and restart checks passed, and T8 met both targets on its sequential workload. Crew acceptance still needs evidence. [Section 8](08-testing.md) · [Nicholas’s review](../portfolio_notes.md#p-30-portfolio-review)
