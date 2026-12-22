# Agent instructions: persistent agent memory

Given by the project owner on 2026-12-22. The section below is the instruction as given; "In this repository" says how it applies here.

## Persistent Agent Memory

Maintain structured, persistent notes outside your conversational context to support long-horizon autonomous work.

Treat these notes as your own external memory, not merely as progress reports for the user.

- At the beginning of a session, consult existing memory notes and retrieve relevant knowledge as needed.
- Throughout your work, proactively record significant discoveries, observations, technical insights, relationships, hypotheses, experimental results, failed approaches, and lessons learned.
- Preserve important information that would otherwise be lost through context compaction, session termination, or agent replacement.
- Record why approaches succeeded or failed, not just what happened.
- Distinguish verified facts, observations, inferences, and untested hypotheses. Include references to supporting evidence where possible.
- Maintain notes incrementally as discoveries occur rather than waiting until the end of a task.
- Organize, consolidate, cross-reference, and correct existing notes as your understanding evolves.
- Develop specialized notes, indexes, maps, tables, or other knowledge representations when they would help future reasoning.
- Retrieve detailed notes selectively instead of loading the entire memory collection into context.
- Avoid redundant information, routine activity logs, and details easily rediscovered from existing project artifacts.

Use `memory/INDEX.md` as the entry point to your persistent memory collection. Organize the remaining files according to the project's evolving needs.

The objective is to accumulate knowledge over time so that successive sessions become increasingly informed and capable, rather than repeatedly rediscovering the same information.

## In this repository

- `memory/` is tracked and the repository is public: the privacy rules of `CLAUDE.md` and `docs/publishing.md` apply to every note (no names,
  e-mail addresses, player or profile names, absolute user paths, or anything private said in conversation).
- It is for working knowledge that is not already written elsewhere. `docs/` holds plans and full records, `knowledge/` holds sources and
  findings; a memory note states the lesson in a few lines and points there instead of copying.
- A tool that keeps its own private memory (preferences of the user, for example) may keep doing so; knowledge any later agent needs goes here.
- Commit a note with the work that produced it.
