# 9. AI problems found and corrected

*Draft by Nicholas, 2026-12-05. Each example comes from a recorded development session.*

| Teammate and evidence | What the AI got wrong | Why it mattered | Correction and observed result |
|---|---|---|---|
| Konner · P-11, AI-06 | A generated authorization test expected a literal apostrophe in the HTML response. Jinja had escaped it. | Five tests reported failures even though the access-denied page behaved correctly. | The team inspected the rendered response and checked stable text. The same suite went from 28 passed and 5 failed to 33 passed. |
| Nicholas · P-16, AI-10 | The generated reset command accessed Flask’s database helper without an application context. | The demo could not be initialized from the documented command. | Adding Flask’s application-context decorator let the runner and standalone command each complete two resets. Password checks and normalized database dumps verified the restored data. |
| Nicholas · P-16, AI-11 | An AI summary said a test had proved a business write and its audit rolled back together. The test inserted only an event. | It gave the team a false basis for claiming transaction safety. | The corrected test writes a crew assignment, injects a failure before audit, then retries. It checks zero rows after failure and one committed pair after retry. Section 8 records the later process-restart check separately. |
| Amey · P-18 (identity/dispatch), AI-12 | The route decorators changed the canonical dispatcher home URL to /dispatch/flights. | Existing login redirects expected /dispatch/. | Amey restored the canonical endpoint and kept the flights alias. The login redirect and dashboard route checks passed. |

The two historical P-18 entries belong to different authors. The Amey example above uses the identity/dispatch prompt. [Exact prompt](../prompts/P-18-identity-dispatch.md) · [AI issue log](../ai_issues.md) · [Run log](../test_results.md)
