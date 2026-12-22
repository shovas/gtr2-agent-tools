# Publishing this repository (privacy, safety, what may be pushed)

Rules for every agent and every person who pushes this repository to GitHub (or any other host). `CLAUDE.md` points here. Nothing in
this file is optional.

## The one rule

**Never push without the user's explicit go-ahead for that push, given in the current conversation.** An earlier "yes" does not
cover a later push: every earlier push approval (this session, an earlier session, a standing habit of pushing after a queue or a commit) is spent when that push is done and grants nothing for a new one. An agent never pushes on its own initiative, not at the end of a task, not after tests pass, not because the previous push was approved. Only a new push request from the user, made after the last push, is a go-ahead ("git push", "push now"); a request to commit is not a request to push. A conditional go-ahead ("push if the checks pass") counts only
when every check it names has passed in this conversation; the push then follows in the same turn. If a check fails, or the
checks named are unclear, do not push: report the result. **Do not ask whether to push, offer a push button or end a turn with a push question (user rule, 2026-12-03): the user decides when to push and says so; until then unpushed commits are only reported as a count.** Never force-push, rewrite published history, change the remote,
change the repository's visibility or enable GitHub features (Pages, Actions, releases) without a separate explicit yes naming that
action.

## What may be published

- Our own code, tests and notes: `scripts/`, `docs/`, `config/` (weather presets), `templates/`, `Tools/`, `README.md`,
  `DEPENDENCIES.md`, `FEATURES.md`, `CAPABILITIES.md`, `CLAUDE.md`, `AGENTS.md`, `CHANGES.md`, `LICENSE.md`, `memory/` (agent notes,
  `docs/agent-memory.md`).
- Reference pictures for page recognition under `scripts/gtr2_ui/baselines/1280x720/` (see "Pictures" below).
- Findings about how the game behaves, written in our own words, with measured numbers.

## What must never be published

1. **Game files or anything derived from them wholesale:** executables, DLLs, `.gtr`/`.mas` archives, `.gmt`/`.dds` meshes and
   textures, `.bik` movies, `.tyr/.hdc/.car/.aiw` copies, audio, `Config.ini`, `.PLR` profiles, replays, crash dumps. The tools read
   the user's own install; they never copy it.
2. **Personal details:** real names (other than the public GitHub handle the user chose), e-mail addresses other than a GitHub
   `noreply` address, absolute paths that contain a user name (`C:\Users\<name>\...`), machine names, adapter or hardware serial
   ids, IP addresses, player names from the game (profile names in screenshots, lists, logs).
3. **Secrets:** tokens, keys, passwords, the nav server token file, `gtr2-tools.json` (per machine, git-ignored), anything under
   `scripts/gtr2_ui/runs/` (logs, crash reports, results), and the whole of `scripts/.venv/`.
4. **Other people's content:** text or tables copied from the game's manuals, forums, other mods or other tool repositories without a
   licence that allows it. Link instead.
5. **Anything private the user said in conversation** (their name, plans, accounts): never in a file, a commit message or a PR.

Write examples with placeholders: `<game folder>`, `<profile>`, `<user>`, relative paths.

## Commit hygiene (applies to every commit, pushed or not)

- Subject starts with a changelog tag (`highlight:`, `improve:`, `fix:`, `docs:`, `chore:`; see `CLAUDE.md`).
- Commit trailers may carry the tool attribution line the harness asks for; they contain only the tool's own `noreply` address.
- The author identity of published commits should be the GitHub `noreply` address (`<id>+<handle>@users.noreply.github.com`), not a
  personal address. Set it before committing: `git config user.email <noreply address>`. Whatever is already pushed stays public;
  changing it means rewriting history, which needs the explicit yes above.
- Add specific paths (`git add <path>`), never `git add -A` or `git add .`, and read `git status` before every commit.
- Never commit a file you have not read when it came from outside this repository.

## Pictures

`scripts/gtr2_ui/baselines/` holds screenshots of the game's own screens, used to recognise pages. They are the largest privacy and
licence exposure of this repository, so:

- Only the shipped 1280x720 set is published; `baselines/local/` is per machine and must stay out of git except what the
  `.gitignore` exception names (and duplicates of the shipped set should be removed).
- Header and list names are painted out and masked (`pagerec.NAME_BOX`, `scrub_name`). **Look at every new picture before it is
  committed:** no player name, no profile name, no path in a title bar, no desktop, no notifications, no other window.
- Decision (owner, 2026-11-28): the shipped reference screenshots of the game's own screens are allowed to be published. The
  scanner therefore no longer raises a REVIEW item for them. Agents still look at each new picture before it is committed (no
  player name, no profile name, no path, no other window), and do not add pictures beyond the existing set without asking.

## Procedure for a push the user has asked for (an agent does all of this once, in the same turn as the request)

1. `git status` is clean or only has files that belong in the push; run the offline tests
   (`scripts\.venv\Scripts\python.exe -I scripts\test_nav_guards.py`).
2. Run the scanner: `python -I scripts\publish-check.py` (commits not yet on the remote and every tracked file) and, before a first
   public release or a visibility change, `python -I scripts\publish-check.py --all-history`. Exit code 1 means a BLOCK: do not
   push; fix (a removed line is not enough if the string is in history: say so and ask). REVIEW items need a human decision.
3. Check that `CHANGES.md` is current: it is regenerated with each commit that records important progress (`scripts\changelog.py --write`, committed with that commit or as `changelog:` right after it). If it is stale, regenerate it and commit it as `changelog:` before the push.
4. Report to the user: **how many commits were pushed** (count them before the push with `git rev-list --count origin/main..HEAD`, and say it in the reply, e.g. "pushed 10 commits, 976be1c..b767a81"), the commits (`git log origin/main..HEAD --oneline`), the scanner's output, the remote URL and
   branch, and whether the repository is public or private. No confirmation question: the user's request is the go-ahead.
5. `git push` (plain, to the branch named). Report the result, and **always state the number of commits that went up** with the range
   git printed (`git rev-list --count <old>..<new>`, e.g. "85 commits, aa510e4..c588e07"): every push report carries the count,
   with no exception (user rule, 2026-12-10). Do not tag, release or open pull requests
   unless asked.

## Enforced by a git hook (not by memory)

The rules above are checked by code, so neither a person nor an agent has to remember them. `.githooks/pre-push` (tracked) runs
`scripts/pre-push-check.py`; install it once per clone with `python -I scripts\gtr2-install-hooks.py` (it sets `core.hooksPath`;
`--status` reports whether it is active). The hook blocks the push unless all of these hold (the hook cannot see the conversation: **the written rule above, the user's go-ahead for each push, still binds every agent**):

1. No ref is deleted, no tag is pushed, and every update is a fast-forward (no force push, no rewritten history).
2. **Optional, off by default (owner decision 2026-12-03: approved if the checks pass; set `GTR2_PUSH_REQUIRE_APPROVAL=1` to require it): the user's go-ahead exists for exactly this push:** `.git/push-approval.json`, written by `python -I scripts\gtr2-push-approve.py`
   for the current commit and branch, at most 30 minutes old, single use (the hook deletes it once the checks pass). **Only the
   user runs `gtr2-push-approve.py`; an agent never does, and never uses `git push --no-verify`.** A "yes" in conversation is what
   the user acts on by running it; the agent reports the push (step 4 of the procedure).
3. The offline tests pass, the scanner finds no BLOCK and `changelog.py --check` needs no tag (steps 1 to 3 of the procedure).

Logic and tests: `scripts/pre-push-check.py`, `scripts/test_pre_push_check.py`. Limits: a hook is local to a clone, and `--no-verify`
skips it; it is a guard against forgetting, not against a person who means to bypass it. Server-side protection (a protected
branch) would need a GitHub setting, which needs the user's separate yes.

## Claude Code's auto mode and `git push` (2026-12-10)

In auto mode a classifier judges each command. After a re-login the session came back in auto mode and the classifier refused `git push` twice ("Destructive or Unwanted Actions") although the user had asked for the push; the hook never ran. The user fixed it by running Claude Code's auto-mode setup, which wrote an `autoMode.environment` description of this repository (trusted repo, its own `origin` remote) into the user settings; pushes then went through. An agent never changes its own permission settings or mode; when a push is refused, it says so, names the fixes (the auto-mode setup, an allow rule `Bash(git push:*)` in `.claude/settings.local.json`, another permission mode, or the user pushing) and pauses if the user asks.

## If something sensitive was pushed

Stop. Tell the user what and where. Do not try to fix it on your own: removing it from the latest commit does not remove it from
history or from forks and caches. The user decides about rewriting history (force-push), rotating anything secret and contacting the
host; offer the steps, do not run them.

## What the scanner cannot see

Names inside screenshots, private facts in prose that no pattern matches, and whether a picture or a document is allowed to be
public. Those are the reviewer's job (items marked REVIEW), which is why a human approves every push.
