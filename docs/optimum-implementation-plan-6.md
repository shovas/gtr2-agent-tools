# `optimum`, implementation plan F: the plan to execute (2026-12-09)

> **Superseded on 2026-12-09 by plan G** (`docs/optimum-implementation-plan-7.md`), which merges plans A to F and is the plan to execute. This file is kept as the record of how the plan developed; do not execute it.

Status: **plan, nothing built or run in the game.** The sixth implementation plan for the design `docs/fourth-model-plan.md` (revision 1, the
user's, unchanged; the attachment of 2026-12-09 is byte-identical to it). Plans A to E (`docs/optimum-implementation-plan.md`, `-2.md` to `-5.md`)
stay as the record of how the plan developed. **Plan F is the one to execute:** it takes one answer for every point where they differed (section 9),
adds a second driving-aid finding made for it (F2), and is written so that work can stop at any moment (a power cut, a crash, the end of a session)
and resume from the repository alone (section 7). Equations and test oracles are plan C's (sections 4 and 6 there); the error budget is plan E's
(section 3 there); neither is repeated here.

## 0. State after the power cut (checked 2026-12-09)

Both repositories clean (the tools repo at `bdd8f2e`, `git fsck` without errors; the game folder at `d076cb7`, no changes), no GTR2 process, plan E
committed with its changelog. Nothing of plans A to E was lost. No game session was running at the cut, so `Documents\GTR2` was not swapped; the
first game step still starts with the drift check (section 7).

## 1. Facts this plan stands on

### 1.1 Driving aids (the regime) - the first thing to settle

| # | Fact | Source |
|---|---|---|
| F1 | The game has an anti-lock brakes aid (Options, Assists: "ANTI-LOCK BRAKES", `APP_SPINBOX_DRIVINGAID_ANTILOCKBRAKES`). The profile's `[ DRIVING AIDS ]` section holds `Antilock Brakes="2"`. The no-aids setup commit of 2026-11-22 (game folder `d076cb7`) turned off Steering Help, Brake Help, Spin Recovery, Invulnerability, Opposite Lock, Stability Control, Auto Clutch, Shift Mode and Auto Reverse, but **not** `Antilock Brakes`. `gtr2-lap-check.py` neither sets nor records it | `UIData/gtr2ui.mnu`; the profile line 41; `git show d076cb7`; `gtr2-lap-check.py` lines 48 to 62 |
| F2 | **New for this plan: traction control is probably still on too.** The game's traction-control aid is the profile key `Throttle Control` (menu control `APP_SPINBOX_DRIVINGAID_THROTTLECONTROL`, caption "TRACTION CONTROL"), in `[ DRIVING AIDS ]`, value `"2"`, unchanged since the game folder's first commit. The key `Traction Control` that the setup commit and `gtr2-lap-check.py`'s DRIVING_PROFILE set to 0 is a **sound** setting (profile line 173, among the volume keys, comment "Volume multiplier"). So the tools have turned off a sound and left the aid as it was | the profile lines 39 and 173; the menu file; `git log -G"Throttle Control"` |
| F3 | The logs are consistent with both aids being active, but do not prove it. Last trial, flying laps, game throttle over 0.95: rear slip in 2nd gear median 0.079, 95th percentile 0.100, 99th 0.111 (10,788 rows); 3rd gear median 0.068, 95th 0.080. Full pedal with the rear slip held in so narrow a band is what a traction control does, but our own `--dyn` throttle governor (0.06) and the tyre's own peak could also produce it. Under braking, front slip 99th percentile 0.12 to 0.13 with our own ABS at 0.12 | scratchpad probe on `full_20261208_215055.csv` |
| F4 | Unknown: whether Simulation difficulty (`Difficulty Type="2"`) overrides these two keys, and what `2` means (in the ISI profile convention 0 is off; 1 and 2 are usually low and high: an inference) | none yet |

**Consequence.** If either aid is active, every result since 2026-11-22 (the `designed` base 1:57.0 to 1:57.6, `horizon` 1:57.4 to 1:57.6, the
braking and exit findings) was driven with it, against the user's absolute requirement of Simulation mode with every aid off. Step F0 settles it
before anything else is measured.

### 1.2 Car, track and today's drivers

| # | Fact | Source |
|---|---|---|
| F5 | Legal room: an off-track is all four tyres wholly beyond the same line, so the car's centre may lie 1.015 m beyond a line when parallel to it (rear track-side tyre last; tracks 1.645 and 1.650 m, tyre widths 0.306 and 0.380 m, from the wheel meshes). Today's optimiser keeps the centre 1.2 to 1.6 m inside, so about 2.2 to 2.6 m per side is unused where the surface allows | `limits.car_wheels`; plans B and D |
| F6 | The AIW boundary is far beyond the paved road in places (at 1000, 2500, 3100 and 4500 m by 7 to 25 m); widths median 11.5 m. The surface must come from the logged ground names (`ROAD;CONC`, `B1ROAD` to `B3ROAD`, kerbs `BRICK;RMBL;RMBB`, grass `GRAS;LOGO;FLDGR`, `DRAIN`) and the track meshes (873 in `4Imol.gtr`, among them `GRASSEDGES00` to `11`) | plans C and D |
| F7 | Wheelbase 2.80 m from the wheel meshes (the real car's figure); the `.sp` value 3.00 m is a template shared by five GT cars; `horizon/model.py` uses 2.70 m | plan E |
| F8 | Aero from the logs: total load 11,985 + 2.740 v^2 N (last trial) and 12,446 + 2.512 v^2 N (knowledge base, many logs); front share about 0.41. A hand calculation from the `.hdc` lands between them only with one reading of the setting values; the convention is the car book's first test | plan E |
| F9 | Tyres: `.tyr` tabulated slip curves; `DryLatLong` front 1.872 and 1.909, rear 1.966 and 2.020; `AIGripMult` 0.97 front, 1.05 rear; optimum 90 C. Measured flying-lap medians: front 59 and 62 C, rear 77 and 79 C | plans B and E |
| F10 | Tracking today (last trial, mixed `horizon` and `designed` steering): distance from the planned path RMS 0.78 m, 95th percentile 1.57 m, per 250 m from 0.08 to 1.79 m | plan E |
| F11 | The existing optimiser (simple grip, constant braking) gains 0.2 to 0.3 s from the full legal width, about 0.9 s from freeing its sideways-slope limit (0.12 m per m, set for the old follower), about 1.1 s with both. The design budgets 3 to 5 s for the path. The new solver must find the difference or the budget is wrong | plan E, section 1 E7 |
| F12 | Reusable parts: `--plan-file` (a speed plan for `designed`'s pedals); `horizon` drives any path file (`s, x, z, kappa, v`, optional `room_l, room_r`); `horizon/plant.py` (a fitted plant for offline closed loops); the shadow mode; the memory policy of 2026-12-07; numpy 2.5.4 and numba 0.68.1 in the venv (no scipy, no CasADi) | plans B and D |
| F13 | Statistics: a trial mean scatters about 0.25 s; trials needed per arm for a 1.0, 0.5, 0.3 and 0.1 s difference: about 1, 4, 11 and 98 | plan C |

## 2. Decisions

The design's section 10 defaults are taken as they stand (read the car files: yes; legal overhang: yes; the session-start trajectory is geometry,
not memory: yes; input-level learning: no; setup work: out of scope; CasADi: optional, and only if stage B is reached). Two decisions are new and
are the user's:

| # | Decision | Default if not given | Why it is the user's |
|---|---|---|---|
| D1 | If F0 shows ABS or traction control active: set `Antilock Brakes` and `Throttle Control` to 0 in the driving profile and in `gtr2-lap-check.py`'s DRIVING_PROFILE, and re-measure the bases | **yes** (the user's no-aids rule says so) | every base moves; past results get a note that they were driven with the aid |
| D2 | `optimum` proceeds past F3 only if the solver predicts a lap under 1:52.0 at full scale | **yes** (the design's own stop rule, step 3) | it may end the model early |

## 3. Critical path

```
F0 regime --> F0b new bases ------------------------------------------------------------+
F1 car book ---+                                                                       |
F2 corridor ---+--> F3 solver + budget table --> [review] --> F5 early check in game --+--> F6 shadow --> F7 drives and ladder --> F8 sequences --> F9 promotion
F4 tracker (offline, from week one, on horizon's plant; re-targeted when F3 exists) --+
```

F1, F2 and F4 are independent (separate files) and can run in parallel. Nothing in the game happens before F0 is settled, because every in-game
comparison needs the regime fixed.

## 4. Steps

Each step lists inputs, files, work, output, acceptance (fixed now) and game time. Every step ends with: tests passing (`--mode quick`, and
`normal` before a game session), its result in this file's ledger (section 8) and in `docs/session-handoff.md`, `FEATURES.md`, `CAPABILITIES.md`
and `DEPENDENCIES.md` in step, a commit and the changelog commit.

### F0. Settle the driving aids (small; no driving at first)

1. **Record.** Add `Antilock Brakes` and `Throttle Control` to `MODE_KEYS` in `gtr2-lap-check.py` (recording only). Rename nothing else. Commit
   `fix: lap-check records the ABS and traction-control aids`.
2. **Read the game's own page.** With the driving profile swapped in by the launcher, navigate to Options, Assists (`OPTIONS_ASSISTS`, no session,
   no driving) and read the two spin boxes; one picture, without the player name, kept in the run folder. If the page greys them out under
   Simulation, the game overrides them: record that and stop F0 here (no change).
3. **If they are shown active:** the user's decision D1. With D1 yes: set both to 0 in DRIVING_PROFILE (replace the sound key `Traction Control`,
   which must go back to its own value) and in the game folder's profile, one commit in each repository, with the evidence in the message.
4. **Confirm in the game** with one short session of `designed` (stop at the first off-track): the logs must show the difference (traction:
   rear slip at full throttle in 2nd gear past 0.15 at least once a lap where the governor allows it; ABS: front slip past 0.2 under hard
   braking). If neither shows, the aids were not acting, D1 changes nothing in the physics and the old bases stand.

### F0b. New bases (only if F0 changed the regime; 6 sessions)

`designed` and `horizon`, three sessions each, ten flying laps, same queue. Their own options may need retuning for the new regime (`--dyn` slip
targets were tuned with the aids possibly on): that is `designed`'s and `horizon`'s work, recorded as such, not part of `optimum`. Output: the
like-for-like base every later gate compares against. M1 to M4 stay as the design set them (absolute lap times).

### F1. Car book (large; offline)

Files: `scripts/gtr2_driving/optimum/__init__.py`, `carbook.py`, `scripts/test_optimum.py`, `scripts/driving_models.json` (codename entry).
Work: read `.hdc`, `.tyr`, `.eng`, `.grb` byte-preserving (`docs/editing-files.md`); mass, centre of gravity, wheelbase 2.80 m (F7), tracks,
inertia; aero with both setting conventions tested against F8; tyre law from the `.tyr` curves with the temperature factor per axle (F9); brakes;
engine and gears (`cargears.py`); the g-g-v envelope and the handling diagram.
Acceptance (the design's step 1): on held-out sessions axle force against slip and load R^2 at least 0.95 rear and 0.90 front; load within
3 percent of the logs; the logged 99.5th percentile of combined acceleration per speed band inside the envelope and the envelope at most
15 percent above it; full-throttle acceleration within 5 percent. Logs from before F0 are used only for quantities the aids do not touch
(steady cornering, aero, straight-line acceleration below the slip the aids act at); braking and traction limits are checked on post-F0 logs.
Fallback: the fitted model of `gtr2-vehicle-id.py` for the tyres, the car book for aero, brakes and engine (design section 9).

### F2. Surface map and corridor (medium; offline, one exploration session only if a hole blocks the plan)

Files: `optimum/surface.py`, `optimum/corridor.py`, tests. Work: per metre, the left and right limit for the car's centre: the judge line plus
the legal overhang (F5, with the heading term) where the surface beyond is drivable, else the paved edge; walls from `hitgeom.py`; "unknown"
surface treated as not drivable. Margin per 20 m segment = 2.5 x the measured tracking spread there (start: F10's per-segment values, at least
0.3 m). Acceptance (the design's step 2): every logged clean position inside; every logged off-track or grass event at or beyond the limit; width
per 100 m reported against today's optimiser corridor and the AIW widths. If the corridor is no wider than today's, re-budget before F3
(design section 9).

### F3. Solver and the budget table (medium; offline)

Files: `optimum/qp.py` (own banded QP, ADMM, numba with a plain reference), `optimum/trajectory.py` (stage A: speed profile on the envelope,
then a convex path update; 4 to 5 rounds), `scripts/gtr2-optimum-plan.py`. Stage B (CasADi) only if stage A's prediction and the game disagree
by more than 1 s later.
Output: the lap estimate, radii per 100 m, section times per 250 m, and plan E's budget table: predicted lap over margin, speed scale, braking
execution and sideways agility.
Acceptance and stop rule (fixed now): the solve finishes inside an out lap (under 90 s); with grip minus 5 percent and 50 ms more delay the
offline closed loop on `horizon/plant.py` stays inside the corridor; **the predicted lap at full scale is under 1:52.0 (D2), else stop and report**.
From the table, the requirements for F4 and F7 are written into section 8 before F4 is accepted.
**Review point for the user:** the predicted lap, where the gain comes from (width, agility, speed plan), the derived requirements.

### F4. Tracker and pedal law (medium; offline, begun in week one)

Files: `optimum/tracker.py`, `optimum/longitudinal.py`, `optimum/envelope.py`, `scripts/gtr2-optimum-check.py`.
Work: plan C's sections 4.5 to 4.7: steering feedforward at a preview of v x tau (tau the measured lag), lookahead feedback with sideslip, yaw
damping, gains by speed, through the existing `RackModel` and steering speed (input rules unchanged); pedal feedforward from the planned
acceleration, our own slip governors (needed once the game's aids are off), gear and blip plan; the stability envelope with hand-back to
`designed`'s recovery.
Acceptance (the design's step 4, refined by F3's table): at speed scale 0.95 offline, lateral error RMS at most 0.3 m and maximum 0.8 m (or the
budget's sigma, whichever is stricter); feedforward at least 70 percent of the steering; achieved deceleration at least 90 percent of planned;
the plain and compiled versions agree. Competitor: `horizon`'s controller on the same trajectory and course; the better one goes to the game.

### F5. Early check in the game with existing parts (2 to 4 sessions)

The design's early cheap check and plan D's phase P: the F3 path and speed plan at scale 0.85 written as a `horizon` path file (with
`room_l`, `room_r` from F2) and as a `--plan-file` for the pedals; `horizon` drives it. Pre-registered: 10 flying laps, stop at the first
off-track. Pass: clean and the lap within 0.5 s of F3's prediction for scale 0.85. A failure says little about `optimum` and does not stop the
plan; a pass confirms the path hypothesis before the new tracker drives.

### F6. Shadow session (1 session)

`--follower designed --optimum-shadow`: `optimum` computes at 100 Hz without driving. Acceptance: loop 99th percentile under 12 ms, the plan
ready inside the out lap, steering lag re-measured inside F4's design range, feedforward against the steering the car needed explained per
corner.

### F7. First drives and the speed ladder (4 to 14 sessions)

`--follower optimum` at 0.85 (steering first with `designed`'s pedals, then the pedal law), then 0.90, 0.95 and 1.0 per 20 m segment by plan C's
rule (a segment steps up by 0.02 only where grip use and tracking allow). Per rung: 10 of 10 flying laps clean, tracking within F3's requirement,
realised-offset slope at least 0.9, lap within 0.5 s of the prediction; a miss is attributed (grip, plan, tracking, kerb) before the next rung.
M1 (1:55.0) and M2 (1:52.6) are checked here.

### F8. Learning and trial sequences (3 sequences)

`optimum/learn.py` (outcomes per 20 m: grip scale, tracking spread, response error, braking scale; re-solve between laps in its own process) and
the explorer's sequence mode with `--seq-driver optimum`. The user's rules: at least 10 clean flying laps in a row in the learning session;
exit to the main menu without closing GTR2; the trial uses the memory; any crash or interruption voids the sequence; nothing is kept after it.
Pass: all trials clean and the mean of laps 2 to 6 at least 0.1 s under the same-queue base; M3 (1:50.8).

### F9. Refinement and promotion

Braking execution, exit and tyre temperature (front first, F9); M4 (1:48.5). Then paired queues against `designed` and `horizon`, equal sessions
per arm, every failure counted. Until this passes, `designed` stays the production base and `horizon` the challenger.

## 5. Pre-registration register

| Test | Arm | Control | Runs | Pass | Stop |
|---|---|---|---|---|---|
| F0-read | Assists page | none | 1 | the page shows the state of both aids | n/a |
| F0-confirm | `designed` with both aids 0 | the last base | 1 | F0 step 4's slip signatures seen, or recorded absent | first off-track |
| F0b | `designed`, `horizon` | none | 3 + 3 | recorded as the base | first off-track |
| F5 | `horizon` on the F3 path at 0.85 | F3's prediction | 1 to 2 | clean, within 0.5 s | first off-track |
| F6 | shadow | none | 1 | F6 acceptance | first off-track, 3 laps |
| F7 rungs | `optimum` 0.85 to 1.0 | prediction and previous rung | 4 to 14 | per rung, section 4 F7 | first off-track |
| F8 | sequences | same-queue base | 3 | the user's rule | first off-track in a trial |
| F9 | paired queues | `designed`, `horizon` | equal | faster and as reliable | n/a |

No test is rerun for a better number. A failed test is recorded with its cause, and the next step follows from it.

## 6. Effort

Offline: F1 is the largest piece; F2, F3 and F4 are of medium size. In the game: F0 1 to 2 sessions, F0b 6, F5 2 to 4, F6 1, F7 4 to 14, F8 about
6 (three learning-and-trial pairs), F9 about 6: **about 26 to 40 sessions**. Review points for the user, and the only times the work waits for an
answer: D1 (F0), the F3 review, the first drive (F7 at 0.85), before promotion (F9).

## 7. Working so that an interruption costs nothing

The power cut of 2026-12-09 is the reason for this section.

- **Every step ends in a commit**, so no result lives only in the working tree, the scratchpad or the conversation. A probe whose result a step
  relies on is committed as a script under `scripts/` (or its numbers are written into section 8 with the command that produced them).
- **Section 8 below is the ledger.** It holds each step's state (not started, in progress, passed, failed, with the commit). Resuming means
  reading the ledger and `docs/session-handoff.md`, not the conversation.
- **Derived files are rebuilt, never trusted after a cut:** the car book, corridor and trajectory are recomputed at session start from the game
  files (also the memory rule); caches carry the hash of their inputs and are discarded on a mismatch or a partial write (write to a temporary
  file, then rename).
- **A game session cut short** (power, crash, focus): the session counts as void, a learning or trial sequence is voided (user rule), and the
  restart follows the fixed order: `gtr2-crash-report.py --latest --short` if a dump exists; `Tools\DocumentsGTR2.ps1` for drift (the launcher
  may not have restored `Documents\GTR2`; restore only through the launcher's own restore, never by hand); `git status` in the game folder and
  `git checkout -- UserData ReplayData`; then the session is repeated, not resumed.
- **Live files** (`live_status.json`, `signals_live.csv`, `events_live.log`) are flushed at least every second, so the last state before a cut
  is on disk.

## 8. Ledger

| Step | State | Commit | Result |
|---|---|---|---|
| F0 | items 1 and 3 done before the plan started (user, 2026-12-09: turn the aids off; do not start the plan yet) | see `git log` | both aids recorded and set to 0 in lap-check, setup and the profile; items 2 and 4 (Assists page, confirm session) not run |
| F0b | not started | | |
| F1 | not started | | |
| F2 | not started | | |
| F3 | not started | | requirements for F4 and F7 go here |
| F4 | not started | | |
| F5 | not started | | |
| F6 | not started | | |
| F7 | not started | | |
| F8 | not started | | |
| F9 | not started | | |

## 9. Where plans A to E differed, and the answer taken here

| Point | A | B | C | D | E | F |
|---|---|---|---|---|---|---|
| First step | decisions and audit | audit | audit | audit, then prove with existing parts | settle ABS | **settle ABS and traction control (F2 new)** |
| Order | the design's | work packages | specification | game proof before the build | budget, then build | **offline build in parallel, one game proof (F5) before the new tracker drives** |
| Gates | design's | design's | design's | design's | derived from the lap target | **design's, tightened by E's budget table where stricter** |
| Tracker | step 4 | WP7 | spec | after phase P | week one | **week one, with `horizon`'s controller as competitor** |
| Stage B and CasADi | optional | optional | own QP first | not needed early | not needed early | **only if stage A misses the game by over 1 s** |
| Interruptions | not covered | not covered | not covered | not covered | not covered | **ledger, commit per step, rebuild after a cut (section 7)** |
| Sessions | 40 to 60 | 26 to 45 | not given | 4 to 8 for phase P | not given | **26 to 40** |

## 10. Rules

Simulation mode with every aid off (F0 makes it true); human-like input models unchanged; track limits by geometry only; the AI's path never
used as a path; no blanket constants or speed zones; no stored maps between events, outcome memory only; live logs and a stop condition for
every session; the out lap keeps its own logic; lap times in m:ss.s, temperatures in Celsius; launch only through `scripts\gtr2-launch.ps1`;
one GTR2 at a time; read `docs/editing-files.md` before editing; commit each completed change; never push without the user's new request, and
never ask.
