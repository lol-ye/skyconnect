@AGENTS.md

## Claude Code notes

- The shared instructions are in `AGENTS.md` (imported above), so Codex and Claude Code follow the same rules. Edit `AGENTS.md`, not this file, for anything that applies to both.
- At the start of a session, check `docs/prompt_log.md` and `docs/ai_issues.md` for the next free `P-NN` and `AI-NN` IDs, and log as you go.
- Run `pytest` before saying a change works, and report failures as they are.
