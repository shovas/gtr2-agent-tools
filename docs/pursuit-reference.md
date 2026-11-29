# Pursuit reference: a frozen driver to compare against

Written 2026-11-28. Read this before comparing any follower or driver change against pursuit.

## Why

Pursuit is the known-good follower. The driver script (`scripts/gtr2-drive-lap.py`) is shared by every follower, so a change meant for the designed follower (gear logic, braking, throttle, parameter handling) also changes how pursuit drives. During 28 Nov the gear logic, the brake-command parameters, the command-line override and the corner-lift option all changed in that shared script. A pursuit number measured before those changes is no longer a number for the current driver.

## What is frozen

- **Tag `pursuit-reference-2026-11-28`** (annotated, at commit `4f564e4`, the last commit before the 28 Nov driver changes). Do not move it. Local only; nothing is pushed.
- **A git worktree at `.reference/pursuit-2026-11-28/`** (git-ignored). It holds the driver and the whole `scripts/gtr2_driving/` package, including `track_params.json` and `analog_tuned.json`, as of that commit. The driver reads those files from its own folder, so the frozen copy is self-contained.
- **`scripts/gtr2-pursuit-ref.py`**: `setup` (creates the tag and the worktree), `check` (verifies the tag, the worktree's commit, that the worktree is clean, and the driver's SHA-256 `ad324f8a52ac...`), `driver` (prints the path), `reset-state`.

The runners stay current. Only the driver comes from the frozen copy, through `GTR2_DRIVER_SCRIPT`, which `gtr2-lap-check.py` already honours.

## How to run against it

```powershell
scripts\.venv\Scripts\python.exe -I scripts\gtr2-pursuit-ref.py check
scripts\.venv\Scripts\python.exe -I scripts\gtr2-paired.py --list
scripts\.venv\Scripts\python.exe -I scripts\gtr2-paired.py --models pursuit designed --pairs 4 --laps 3 --log paired_ref.jsonl
```

Models are codenames from `scripts/driving_models.json`, not A and B: `pursuit` is the known-good follower on the frozen driver, `pursuit-live` is pursuit on the current driver (to see whether shared-driver changes have moved it), `designed` is the designed follower on the live driver, and `designed-nolift` is a named variant (a model can `extend` another). Add a new codename there for every new driving model or variant. Every record carries the model name in `arm` and `model`, and a `driver` field when a frozen driver was used. The runner verifies the frozen driver itself before a `pursuit` batch (`gtr2-pursuit-ref.py check`) and refuses to start if it moved. Each round runs every model once in an order that rotates, so each model goes first in turn.

## What is not frozen, and what that means

- **The learned state is not frozen.** `scripts/gtr2_driving/learned/` and `line_cache/` are git-ignored, per-machine files. The frozen copy starts with empty ones. The pursuit laps recorded on 28 Nov (120.0 to 122.3 s on Imola, signal logs `175731` and `181650`) were driven with the machine's learned maps of that day, which cannot be recovered. They are therefore not a baseline for the frozen driver.
- **Re-measure once.** The pursuit baseline to beat is a fresh batch with the frozen driver after `reset-state` (empty learned maps): for example six-lap sessions, five or more, on Imola with the Maserati. That batch is the reference number, and it is the only one to compare against. Not yet run.
- **The live driver also learns.** `learned/` in the live tree is updated by every live session, including designed ones, so a designed result depends on how many sessions ran before it. For comparisons use `--no-memory` on the live arm, or reset the live state first. Open item.
- **The frozen driver has the pre-28 Nov gear logic.** That includes the shift hunting and the missing off-road and pit-exit handling. That is intended: it is the behaviour the pursuit reference was known-good with. Do not fix it there.

## Rules

1. Do not edit anything under `.reference/`. `check` fails if the worktree is dirty.
2. Do not move the tag. If a newer pursuit reference is needed, create a new tag and a new worktree with a new date, and keep the old one.
3. A comparison against pursuit uses the model `pursuit`. Records that name `pursuit-live`, or that have no `driver` field, used the live driver and are not the reference.
