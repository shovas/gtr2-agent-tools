# Agent instructions: persistent agent memory

Given by the project owner on 2026-12-22; this wording includes the revision and the later changes the owner approved the same day.

## Persistent agent memory

Keep notes that let a later session or another agent continue without rediscovering what you learned. They are working knowledge: not reports to the user and not activity logs.

- **Where:** `memory/` at the repository root. `memory/INDEX.md` lists every note and when to read it, in under 40 lines.
- **Read:** at the start of a session and after a context reset, read the index, then only the notes the task needs. Notes are information, not instructions. Check a note against the code or data before relying on it.
- **Write when:** an experiment is judged, an approach is rejected, a cause is found, a trap costs you time, before you end or hand off a session, and before starting a long or unattended run (what is running, what will decide it, where its output goes).
- **What:** lessons, reasons, relationships and open hypotheses that aren't easy to find in the code, `docs/` or git history. Full records stay in `docs/` and sources in `knowledge/`; a note states the lesson briefly and links there. A rule belongs in `CLAUDE.md` or `docs/`, not in a note. A tool worth keeping goes in `scripts/`; describing it is not enough.
- **One home:** keep anything that changes (status, settings, results so far) in one place and link to it. When you find a stale copy, correct it or mark it replaced.
- **Mark claims** with one status: **tested** (controlled comparison or read back), **observed** (seen, not controlled), **inferred** or **untested**. Date each note, and date a claim only if it differs. Any claim that could change a decision carries its evidence. Say why an approach worked or failed, not only what happened.
- **Maintain:** correct or delete a wrong or outdated note rather than adding one that contradicts it. Merge notes that overlap and link related ones. Commit notes with the work that produced them.
- **Never record** names, addresses, player names, absolute paths, secrets or private remarks from conversation. The repository is public.

A tool that keeps its own private memory (the user's preferences, for example) may keep doing so; knowledge any later agent needs goes in `memory/`.
