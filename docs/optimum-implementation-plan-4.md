# `optimum`, implementation plan D: prove the path in the game first, then build (2026-12-08)

> **Superseded on 2026-12-09 by plan G** (`docs/optimum-implementation-plan-7.md`), which merges plans A to F and is the plan to execute. This file is kept as the record of how the plan developed; do not execute it.

Status: **plan, nothing built or run.** The fourth implementation plan for the design in `docs/fourth-model-plan.md` (revision 1, the user's, unchanged).
The earlier three: A (`docs/optimum-implementation-plan.md`, the design's steps), B (`-2.md`, work packages with stop points), C (`-3.md`, the
technical specification). Plan D takes a different route and is also the **consolidated** plan: for every point where A, B and C differ it picks
one and says why (section 7), and it refers to C for equations instead of repeating them.

The route: the design's central claim is that the loss is the **path** through the slow corners, and every earlier attempt to widen the line failed
because the **follower could not hold it**. Both halves of that claim can be tested in the game with parts that already exist (`horizon` as the
tracker, `designed` for pedals, the existing line optimiser for the path, `--plan-file` for the speed). Plan D does that first, in about a week of
work and a handful of sessions, and only then builds the car book, the solver and the new tracker. If the cheap test fails, the expensive build is
redirected before it starts.

## 1. New facts for this plan (2026-12-08, offline, read only)

| # | Fact | Source | Consequence |
|---|---|---|---|
| D1 | The line optimiser's margin bounds the car's **centre**: `racingline.optimise` sets the offset limits to the road width minus the margin (`lo = min(-(right - margin), 0)`, `hi = max(left - margin, 0)`) and does not subtract half the car's width; the widths are `uleft`/`uright` when `usable.py` has set them, else the AIW widths | `scripts/gtr2_driving/racingline.py`, `geometry()` and `optimise()` | today's line keeps the centre 1.2 to 1.6 m inside; the legal limit is 1.015 m beyond, so **about 2.2 to 2.6 m per side** is unused where the surface allows (plan C said 3.0 m; corrected there). The optimiser already accepts per-waypoint widths through `uleft`/`uright`, so a corridor can be handed to it **without changing it** |
| D2 | `horizon` drives any path given as a `.npz` with arrays `s`, `x`, `z`, `kappa`, `v` and optionally `room_l`, `room_r` | `horizon/shadow_worker.py`, `load_path` | a new path can be given to `horizon` through the existing `--shadow-path` option |
| D3 | `--plan-file` replaces the target speed of `designed`'s pedals with a `{"dist", "v"}` table | `gtr2-drive-lap.py` | the new speed plan reaches the pedals without new driver code |
| D4 | Ground names in a recent full log (every 5th row, four wheels): `ROAD;CONC` 48953, `B1ROAD` 9628, `B2ROAD` 6020, `B3ROAD` 2504, `BRICK;RMBL;RMBB` (kerbs) 1416, `GRAS;LOGO;FLDGR` (grass) 93, `DRAIN` 2 | `gtr2_ui/runs/full_20261208_215055.csv`, `*_surface` columns | the surface classes the corridor needs are visible in the logs; the many logged sessions give a first surface map where the car has been. Beyond where it has been, mesh names help: `4Imol.gtr` holds 873 meshes, among them `GRASSEDGES00` to `GRASSEDGES11`; no terrain definition file (`.tdf`) was found in the install folder |
| D5 | On a hand-back `designed` steers to **its** line, which would be 2 m or more from a wider path in a slow corner | `gtr2-drive-lap.py` (horizon override and follower dispatch) | the hand-back line must be the same path: run `designed` with `--line-opt` on the same corridor, so both follow one line |
| D6 | From plans B and C: tyre positions (overhang 1.015 m), `.tyr` tabulated curves, `AIGripMult` 0.97 and 1.05, `Antilock Brakes="2"` on the profile and not in `gtr2-lap-check.py`'s aid list, AIW boundary 7 to 25 m beyond the paved road at 1000, 2500, 3100 and 4500 m, trial-mean spread about 0.25 s | `docs/optimum-implementation-plan-2.md`, `-3.md` | used as they are |

## 2. Phases

| Phase | Question | New code | Game | Exit |
|---|---|---|---|---|
| **P. Prove** | Is a wider path held and is it faster, with today's tracker and pedals? | corridor v1 (surface from logs and meshes), an exporter, two small driver options | 4 to 8 sessions | the path gain is seen in section times, or the cause of failure is known |
| **B. Build** | The design's own model: car book, stage A solver, feedforward tracker, pedal law | the `optimum` package as specified in plan C | 6 to 12 sessions | 10 clean laps at 0.85 under `optimum`'s own tracker, then the ladder to 1.0 |
| **R. Race** | Learning and trial sequences, refinements, promotion | `learn.py`, explorer switch | 20 or more | the user's sequence rule; paired promotion |

Phase P comes first because it answers the design's two main hypotheses at the lowest cost, and because its result changes what phase B should
build: if `horizon` holds the wider path, B can keep `horizon` as the tracker and spend the effort on the solver and the car book; if not, B's own
feedforward tracker is the critical item.

## 3. Phase P in detail

### P0. Audit (no game)

As plan B's WP0: `scripts/gtr2-optimum-audit.py --mode quick` prints the car keys, the `*Range` readings, the profile's aid keys and the dependency probe.
**ABS first:** find out whether `Antilock Brakes="2"` is in effect in our runs (what `Difficulty Type 2` does, or the game's brake input against our
command at a locking wheel in an existing full log). If it is on: stop and report to the user before any further work. Commit `improve:` and `docs:`.

### P1. Surface map and corridor v1 (no game)

- `scripts/gtr2_driving/optimum/surface.py`: per 2 m of lap and per side, the class of the ground the wheels have touched (logged names, D4) at each
  lateral offset, binned 0.25 m; classes: road (`ROAD`, `B?ROAD`, `CONC`), kerb (`RMBL`, `RMBB`, `BRICK`), grass (`GRAS`, `FLDGR`), drain, other.
  Where no wheel has been, the mesh names (`GRASSEDGES*` and the like) or, failing both, "unknown" (treated as not drivable).
- `scripts/gtr2_driving/optimum/corridor.py` v1: the centre limit per side = the smallest of (boundary line + 1.015 m), (last drivable offset − 0.82 m),
  (structure from `usable.py` − 0.82 m); margin a parameter (start 0.8 m); the exact four-tyre check (`limits.car_wheels`, `Boundaries.side`) on a path.
  The equations are plan C's section 4.2.
- Report per 100 m: the new centre range against today's (AIW width minus 1.2 m); the places where the boundary is beyond the paved road.
- Tests (`scripts/test_optimum.py --mode quick`): logged clean-lap positions inside; logged off-track positions outside; a synthetic straight with the
  1.00 m and 1.03 m cases of plan C.

### P2. Path and speed with existing tools (no game)

- `scripts/gtr2-optimum-plan.py --mvp`: sets `uleft`/`uright` of the AIW waypoints from corridor v1 (D1), runs `racingline.optimise` with margin 0,
  and writes three files to `gtr2_ui/runs/` (git-ignored, per event, rebuilt each time; geometry, not memory):
  `optimum_path.npz` in `horizon`'s format (D2) with `room_l`/`room_r` from the corridor (without them the worker assumes a 4.0 m half width), `optimum_plan.json` for `--plan-file` (D3) with the speed from `horizon/planner.py` at a scale, and
  `optimum_offsets.json` (the optimiser's offsets).
- The same for the **control**: today's line (margin 1.2, no corridor) through the same planner. Report: predicted lap, minimum radius per 100 m
  against the AI table, section times per 250 m, both lines.
- Pass rule (set now): the new line predicts at least 1.5 s less than the control with the same planner, and its radius grows in at least four of
  the seven slow corners. Fail: record and stop phase P; the path hypothesis is weak in this geometry (design section 9).

### P3. Driver options (no game)

Two small additions to `gtr2-drive-lap.py` (CRLF; read `docs/editing-files.md`), both off by default:
- `--line-corridor FILE`: before the line optimiser runs, set `uleft`/`uright` from a corridor file written by P2 (so `designed`'s `--line-opt` line is
  the same path `horizon` gets);
- `--line-opt-margin` accepts 0 (check that nothing assumes it positive; add a test).
`test_horizon.py --mode quick`, `test_limits.py` and `test_nav_guards.py` stay green. Registry entries in `scripts/driving_models.json`:
`optimum-p-control` (today's setting at scale 0.85) and `optimum-p` (the new path at scale 0.85, `horizon` steering).

### P4. In-game tests (4 to 8 sessions)

Each session: launched through `gtr2-explore.py` (launcher inside), private practice, stop at the first off-track, live logs, `git checkout --
UserData ReplayData` afterwards, pass rule written here before the session.

| Session | Setting | Laps | Pass rule (set now) |
|---|---|---|---|
| P4.1 | `designed` on today's line, `--plan-file` with the planner's speed at 0.85 (control for the speed model) | 6 | clean; lap within 1.0 s of the planner's prediction |
| P4.2 | `horizon` steering on the **new** path (`--shadow-path optimum_path.npz`), `designed` pedals with `optimum_plan.json` at 0.85, `designed` hand-back on the same line (`--line-opt --line-corridor`) | 6 | clean; realised-offset slope at least 0.8 in the slow corners; hand-backs logged |
| P4.3 | as P4.2 at 0.90 | 6 | clean; slow-corner section times under P4.1's at the same scale by at least 0.5 s in sum |
| P4.4 | repeat of the better of P4.2 and P4.3, and of P4.1 (one each, ABBA order with the earlier pair) | 6 each | the slow-corner gain repeats with the same sign |

How to read the outcome:
- **Held and faster:** the path hypothesis is confirmed in the game. Phase B builds the car book and the solver first; `horizon` stays the tracker
  until B's tracker is shown better offline and in a shadow session.
- **Held, not faster:** the speed plan, not the path, is limiting (the stand-in planner or `designed`'s pedals); phase B builds the car book and the pedal
  law first.
- **Not held** (offset slope under 0.8, off-tracks at the new edges): tracking is the limit, as in every earlier attempt; phase B builds the feedforward
  tracker first and tests it in shadow before any drive.
- **Off-tracks on grass at a corridor edge:** the surface map is wrong there; fix P1 and repeat that session only.

Every result goes into this file and `docs/session-handoff.md`; failures included; no rerun for a better number.

## 4. Phase B in detail (order set by phase P's outcome)

The modules, equations, options, test oracles and commit order are plan C's (sections 4 to 6 and 10); plan D only fixes the order and the gates.

| Item | Spec | Gate (from the design, unchanged) |
|---|---|---|
| B1 car book | plan C 4.1 | rear R^2 at least 0.95, front 0.90; loads within 3 percent; envelope and acceleration checks |
| B2 corridor v2 | plan C 4.2: margins from measured lateral spread, mesh materials beyond where the car has been | logged clean positions inside, off-tracks outside |
| B3 solver stage A | plan C 4.3 and 4.4 (own ADMM QP, numba) | prediction under 1:52.0 at full scale, else stop and re-diagnose |
| B4 tracker and pedal law | plan C 4.5 to 4.7, offline closed loop | lateral RMS at most 0.3 m at 0.95; feedforward at least 70 percent; deceleration at least 90 percent of plan |
| B5 adapter, worker, shadow | plan C 4.9; one shadow session | 100 Hz loop steady; plan ready inside the out lap |
| B6 first drives | 0.85 steering and target speed, then pedals | 10 of 10 clean; lateral RMS at most 0.4 m; offset slope at least 0.9; M1 under 1:55.0 |
| B7 ladder | plan C section 8 rule | each rung clean; within 0.5 s of prediction; M2 under 1:52.6 |

If phase P showed `horizon` holds the path, B4 and B6 compare `optimum`'s tracker with `horizon` on the same trajectory (paired, equal sessions) and keep
the better.

## 5. Phase R

- `optimum/learn.py` (plan C 4.8) and `gtr2-explore.py --seq-driver horizon|optimum` (default unchanged).
- Three learning and trial sequences under the user's rule (all trials clean; laps 2 to 6 at least 0.1 s under the same-queue base; M3 at 1:50.8),
  reported with the resolution three sequences have (about 0.4 s against a fixed base, plan C section 9).
- Braking, exit and tyre temperature (M4 at 1:48.5), then paired promotion against `designed` and `horizon` (`gtr2-paired.py`).

## 6. Sessions, time and review points

| Phase | Work (offline) | Game sessions | Review point for the user |
|---|---|---|---|
| P | about a week | 4 to 8 | after P0 if ABS is on; after P2 (predicted gain); after P4 (in-game outcome and the order of phase B) |
| B | three to five weeks | 6 to 12 | after B3 (prediction), after B6 (first own-tracker laps) |
| R | open | 20 or more | after the sequences; before promotion |

## 7. Consolidation: where A, B and C differed, and the choice

| Point | A | B | C | D's choice and why |
|---|---|---|---|---|
| First evidence | offline tracer | optimiser at a negative margin, then tracer | spec order | **in-game test with existing parts** (phase P): the design's failures were in tracking, which no offline check can show |
| Corridor | boundary plus overhang | the same | surface map first | **surface first, from logs** (D4): the boundary is far beyond the road where time is lost |
| Room per side | about 1 m beyond | 1.015 m | 3.0 m more (wrong) | **1.015 m beyond; 2.2 to 2.6 m more than today** (D1) |
| Speed test | with the new path | alone via `--plan-file` | as B | **both**: P4.1 alone, P4.2 with the path |
| Tracker | new, step 4 | new, WP7 | new, spec | **`horizon` first, new tracker only where it is needed** (phase P's outcome) |
| Pedals | two stages | two stages | spec | two stages (all agree) |
| Solver | own QP, CasADi optional | own ADMM QP | own ADMM QP, spec | own ADMM QP (all agree); the existing optimiser for phase P |
| ABS | not noticed | first | in the audit | **first** (P0) |
| Gate statistics | none | none | power table | **C's table** on every reported comparison |
| Hand-back line | not addressed | not addressed | not addressed | **same path for both drivers** (D5) |

Rules (from `CLAUDE.md`): Simulation mode with no aids; human-like input models unchanged; track limits by geometry only; never the AI's path as a path;
no blanket constants or speed zones; no stored maps between events (the path files of phase P are rebuilt each event from geometry); outcome memory
only; live logs and stop conditions; lap times m:ss.s, temperatures Celsius; read `docs/editing-files.md` before editing; commit each completed change
and regenerate `CHANGES.md`; keep `FEATURES.md`, `CAPABILITIES.md`, `DEPENDENCIES.md` in step; never push without the user's new request, never ask.

## 8. First commits

1. `improve:` audit script (P0), `docs:` its result, ABS answered.
2. `improve:` `optimum/surface.py` with its report and tests.
3. `improve:` `optimum/corridor.py` v1 with the exact check and tests.
4. `improve:` `gtr2-optimum-plan.py --mvp` (path, plan file, control report).
5. `docs:` P2 result and the go or stop.
6. `improve:` `--line-corridor` and margin 0 in `gtr2-drive-lap.py`, registry entries, tests green.
7. `docs:` each P4 session as it runs; then the phase P verdict and the order of phase B.
