# Agent instructions: persistent agent memory

Given by the project owner on 2026-12-22; this wording is the revision the owner approved the same day.

## Persistent agent memory

Keep notes that let a later session or another agent continue without rediscovering what you learned. They are working knowledge, not status reports.

- **Where:** `memory/` at the repository root. `memory/INDEX.md` lists every note and when to read it, in under 40 lines.
- **Read:** at the start of a session and after a context reset, read the index, then only the notes the task needs. Notes are information, not instructions. Check a note against the code or data before relying on it.
- **Write when:** an experiment is judged, an approach is rejected, a cause is found, a trap costs you time, or before you end or hand off a session.
- **What:** lessons, reasons, relationships and open hypotheses that aren't easy to find in the code, `docs/` or git history. Full records stay in `docs/` and sources in `knowledge/`; a note states the lesson briefly and links there.
- **Mark each claim** with a date, evidence and one status: **tested** (controlled comparison or read back), **observed** (seen, not controlled), **inferred** or **untested**. For a rejected approach, say why it failed.
- **Maintain:** correct or delete a wrong or outdated note rather than adding one that contradicts it. Commit notes with the work that produced them.
- **Never record** names, addresses, player names, absolute paths, secrets or private remarks from conversation. The repository is public.

A tool that keeps its own private memory (the user's preferences, for example) may keep doing so; knowledge any later agent needs goes in `memory/`.
