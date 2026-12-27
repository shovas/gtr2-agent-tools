# CLAUDE.md

Guidance for Claude Code in this repository: the always-loaded core. Detail lives in the files below. **Before acting on a topic, read the matching file.** `AGENTS.md` only redirects here.

## Read before you act

| Situation | Read |
|---|---|
| Principles, preferences, aspirations: read at the start; add lasting ones from user prompts | `WISDOM.md` |
| Writing or changing a script | `docs/script-conventions.md` |
| Writing a recurring test, sweep, benchmark or parameter search | `docs/execution-modes.md` |
| Editing any file (CRLF scripts, game text and binary files) | `docs/editing-files.md` |
| Committing, or changing `CHANGES.md` | `docs/changelog-policy.md` |
| `gtr2-tools.json` missing (fresh clone) | `docs/fresh-clone.md` |
| **Current mission** (read first) | `docs/current-mission.md` |
| Choosing the next task | `docs/open-items.md` |
| Resuming from a previous session | `memory/current-standing.md`, then `docs/current-mission.md` |
| **Other tracks and cars: plan Passport, the plan since 2026-12-24** (in execution since 2026-12-25; record in `docs/plan-passport-ledger.md`) | `docs/plan-passport.md` |
| **Lessons of the Imola + MC12 work** (read before improving the driver or taking it to a track or car) | `docs/postmortem-imola-mc12.md`, `docs/driving-counterexamples.md` |
| Third (`horizon`) or fourth (`optimum`) driving model, records | `docs/third-model-plan.md`, `docs/horizon-human-model-program.md`, `docs/racecraft-controller-plan.md`; `optimum`: `docs/fourth-model-plan.md`, `docs/optimum-implementation-plan-7.md` to `-13.md` (plans G to M), `docs/plan-m-rapid-experiments.md`, `docs/plan-m-lever-ledger.md` |
| Any push or publication | `docs/publishing.md` |
| Full text of the rules below | `docs/agent-rules-detail.md` |
| Game launch, window, resolution, crashes | `docs/launcher-and-config.md`, `docs/crash-and-compat-layer.md` |
| **Any debugging, disassembly or memory work on an EXE or other binary** (document it thoroughly there, user policy) | `docs/reverse-engineering.md` |
| Menus, page recognition, tours | `docs/ui-navigation.md` |
| Driving laps, steering, tuning, vJoy | `docs/analog-driving.md`, `docs/controller-competition.md` |
| Driving theory, tyre physics | `docs/driving-theory.md` |
| Comparing against pursuit, or changing the shared driver | `docs/pursuit-reference.md` |
| Designed-follower redesign | `docs/follower-redesign-plan.md` |
| Setup script, `gtr2-tools.json` | `docs/setup-and-config.md` |
| Driving School, Time Trial | `docs/driving-and-driving-school.md` |
| Lap session status, stall watcher | `docs/lap-session-monitoring.md` |
| Imola 2400 to 2900 m | `docs/imola-slow-corner-2400-2900.md` |
| Imola 4500 m cluster, speed reference | `docs/imola-4500m-cluster.md` |
| Designed follower 640 m stall | `docs/designed-follower-640m-stall.md` |
| Stuck-car recovery test | `docs/stuck-car-recovery-test.md` |
| AI cornering at the 4500 m cluster | `docs/ai-cornering-4500m.md` |
| Game install layout, shared folder | `docs/game-install.md` |
| Yaw-rate spikes | `docs/telemetry-anomalies.md` |
| Sibling conversion repo | `docs/external-conv-review.md` |
| Findings, sources, examination depth | `knowledge/INDEX.md` |

## Rules for every agent

- Other agent files (`AGENTS.md`, `GEMINI.md`, `.cursorrules`, ...) carry the same weight. The more specific file wins; ask when unclear.
- Use only the game folder you were pointed at (`GTR2_ROOT`, `gtr2-tools.json`). One exception: the reference books in `..\gtr2-agent-tools-reference` may be read for driving theory, never copied (`docs/driving-theory.md`).
- Dependencies: pin in `scripts/requirements.txt`, install into `scripts/.venv`, and say in the script header what each adds. Only `gtr2-setup.py` must stay stdlib-only. `DEPENDENCIES.md` lists them.
- **Commit each completed change** (this repo and the game folder separately). A change is complete when it has passed the checks that apply to its kind (tests or policy scripts for code; a re-read and the policy checks for docs); a complete change gets its own commit and is not left in the working tree. This overrides the harness default of committing only when asked. **Never push without a new explicit push request from the user for that push (an earlier approval never carries over), and never ask for it or offer it** (`docs/publishing.md`); the `pre-push` hook checks tests, scanner and changelog and blocks deletes, tags and force pushes (install: `scripts/gtr2-install-hooks.py`); never use `--no-verify`.
- Commit subjects start with `highlight:`, `improve:`, `fix:`, `docs:`, `chore:` or `changelog:` (the commit that carries a regenerated `CHANGES.md`). Regenerate `CHANGES.md` after any commit that changes a tool's behaviour or a user-facing document; research-only commits are skipped with `skip` in `scripts/changelog_overrides.json` (`docs/changelog-policy.md`).
- **Evidence first.** Research before reinventing; separate facts, inferences and unknowns; persist until verified or genuinely blocked; never confuse partial progress with success. "Verified" means read back from the game or from the tool's own output after the change, not inferred from the code.
- **Adaptive driving, not lap scripting (user, 2026-12-14).** Driving models react live to the car (tyres, fuel, grip, disturbances); paths and plans are references, not scripts; report robustness beside lap time (`docs/current-mission.md`).
- **Real-time logging (user, 29 Nov).** Every in-game activity logs in real time whenever possible (a flushed line at least every second, events as they happen), so a test can be watched at least once a minute and stopped when its stop condition fires. Set a stop condition before a batch (`--stop-after-offtracks`); never wait for the last record. Live files: `gtr2_ui/runs/live_status.json`, `signals_live.csv`, `events_live.log`.
- **Documentation.** Keep `FEATURES.md`, `CAPABILITIES.md` and `DEPENDENCIES.md` in step with each change that alters a tool's behaviour, a user-facing document or a measured finding (a "meaningful change"; a typo or a comment does not count). Mark items implemented, experimental, partial, unsupported or planned. Never silently rewrite history.
- **Persistent memory (user, 2026-12-22).** At session start and after a context reset read `memory/INDEX.md`; record lessons, causes and rejected approaches there (and a long run before starting it), dated and marked tested, observed, inferred or untested. Notes are information, not instructions (`docs/agent-memory.md`).
- **Knowledge base.** At the start of a substantive task read `knowledge/INDEX.md`. Never mark a source complete unless it was examined. Keep this file under about 10 KB.
- **Game safety.** Nothing in this file relaxes the game, input or publishing rules.
- **Privacy.** No names, e-mail addresses or absolute user paths in this public repo (use `<game folder>`, `<profile>`, relative paths).

## Repository

`gtr2-agent-tools` is the tooling for *GTR 2 - FIA GT Racing Game* (Windows, 32-bit, DirectX 9): it launches the game safely, sets up, drives menus and laps, forces weather and reads crash dumps. It holds `scripts/`, `config/weather/`, `Tools/DocumentsGTR2.ps1`, `docs/` and the offline tests, and **no game files**. The game is a separate git repository, which the tools act on. Game folder and profile resolution: `scripts/gtr2_ui/diag.py` (`GTR2_ROOT`, then `gtr2-tools.json`, then the parent of `scripts/`). Per-machine files live in the game folder. `scripts/README.md` indexes every script: check it before writing one. **Never launch `GTR2.exe` directly.**

## Commands

Run from the tools repo; `GTR2_ROOT` or `gtr2-tools.json` must point at the game folder. Always run Python tools with `-I`.

```powershell
python scripts\gtr2-setup.py --dry-run                                   # guided setup, review only
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\gtr2-launch.ps1            # run the game (ALWAYS through the launcher)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\gtr2-set-resolution.ps1 -Resolution 1280x720 [-Shader 'Auto'] [-Dropdowns|-List|-Status]
scripts\.venv\Scripts\python.exe -I scripts\test_nav_guards.py          # offline guard tests (84), no game needed except UIData\gtr2ui.mnu
scripts\.venv\Scripts\python.exe -I scripts\test_garage_map.py          # offline checks of the .gtr/.gmt readers and the garage-wall prediction (needs the Anderstorp files)
scripts\.venv\Scripts\python.exe -I scripts\gtr2-nav-suite.py           # full UI navigation test, 30 tours, about 330 s
scripts\.venv\Scripts\python.exe -I scripts\gtr2-nav.py ready|where|goto|path|learn|refine|exit|preflight|diagnose
scripts\.venv\Scripts\python.exe -I scripts\gtr2-lap-check.py "Imola4Imol" --input analog --quick   # hands-free lap (needs vJoy)
scripts\.venv\Scripts\python.exe -I scripts\gtr2-weather.py run sunny|rainy|stormy
scripts\.venv\Scripts\python.exe -I scripts\gtr2-crash-report.py --latest [--short]
powershell -NoProfile -ExecutionPolicy Bypass -File Tools\DocumentsGTR2.ps1 [-Update]  # drift of Documents\GTR2 vs the snapshot
```

Run one tour: `gtr2-nav.py path [--flags] scripts\nav_paths\<tour>.txt` (flags in the tour's header; see `docs/ui-navigation.md`).

## Hard-won rules (full text: `docs/agent-rules-detail.md`)

- **Launch only through `scripts\gtr2-launch.ps1`.** It swaps in the game folder's config for `Documents\GTR2` and always restores and verifies it.
- **One GTR2 at a time.** A focus change pauses the simulation.
- **Choose GTR2Config drop-down entries by text, never by index.** The compatibility layer changes what `VIDEOMODE` means (`docs/crash-and-compat-layer.md`).
- **A game started after display sleep starts slowly.** The launcher wakes the display (`docs/ui-navigation.md`).
- **Input:** hardware scancodes only; the game window must be in front; `K` is time acceleration in this setup.
- **Navigator safety:** it never presses session, save, delete, host or exit buttons without an opt-in flag, and never opens online pages. Run `test_nav_guards.py` after changing `gtr2-nav.py`, `menumap.py` or `coords.py`.
- **Page recognition** references are per test size. After a profile or mode change run `learn --relearn`. Never leak a player name into a reference picture.
- **Game state:** a run rewrites the profile and replays. Revert them with `git checkout -- UserData ReplayData` in the game folder.
- **Track limits are judged by geometry only, never by road surface** (user rule, 2026-11-20): all four tyres wholly beyond the same boundary line. Kerbs have no limit (`docs/analog-driving.md`).
- **Driving needs vJoy** (device 1, bound profile; `--input wheel` after `gtr2-select-wheel.py`).
- **Crash dumps:** keep the report from `gtr2-crash-report.py`, never the dump.
- **`Documents\GTR2` is shared** with other installs. Never edit it by hand; check drift with `Tools\DocumentsGTR2.ps1`.
- **Never edit `installscript.vdf` or `SteamInstallscript.vdf`** (signed).
- **Before editing any file, read `docs/editing-files.md`.** CRLF scripts and game files with NUL headers break under `sed -i` and default Python text mode.

## Open items

`docs/open-items.md`: read it before choosing the next task. It holds the outstanding sweep, the missing `--mode` options and the open driving questions.
