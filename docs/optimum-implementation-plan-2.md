# `optimum`, implementation plan B (2026-12-08)

> **Superseded on 2026-12-09 by plan G** (`docs/optimum-implementation-plan-7.md`), which merges plans A to F and is the plan to execute. This file is kept as the record of how the plan developed; do not execute it.

Status: **plan, nothing built or run.** A second, independent implementation plan for the design in `docs/fourth-model-plan.md` (revision 1, supplied by
the user, unchanged). Plan A is `docs/optimum-implementation-plan.md`. This one is written as **work packages** (one commit or a short series each), each
with its inputs, outputs, acceptance tests and the decision it feeds. It re-checks the facts plan A relied on and adds five that plan A did not have
(section 1, marked **new**). Where the two plans differ the difference is listed in section 9, so the user can pick per point.

## 1. Facts this plan stands on (read 2026-12-08; nothing run in the game)

| # | Fact | Source | Use |
|---|---|---|---|
| F1 | The MC12 uses `MC12_Pirelli.hdc`, `MC12_V12.eng`, `MC12.grb`, tyre brand `Pirelli_GTSET2` (Soft, setting 0, both axles) | the game folder, `GameData/Teams/GT/Maserati MC12 Teams/` and `GameData/Teams/Pirelli_GTSET2.tyr` | car book inputs |
| F2 | The `.tyr` carries tabulated `Lateral`, `Braking` and `Accel` slip curves (step 0.009, peak 1.0 at the 12th entry) and, per axle, `DryLatLong` (front 1.872 / 1.909, rear 1.966 / 2.020), `LoadSens`, `LatPeak`, `LongPeak`, `SpeedEffects`, `CamberLatLong`, `Temperatures=(90, 20)` | `Pirelli_GTSET2.tyr` | the tyre law is read, not guessed |
| F3 | `AIGripMult` 0.97 front, 1.05 rear for Soft | same | the AI's grip edge is small; the gap is mainly the path |
| F4 | **new:** tyre positions from the wheel meshes: front track 1.645 m, rear 1.650 m, tyre width 0.306 m front and 0.380 m rear, axles at +1.40 m and -1.40 m from the centre | `limits.car_wheels("gt/maserati_mc12")` | legal overhang: the lap stays legal while any tyre still touches the line, so the last tyre to leave sets the limit. Parallel to the line the car's centre may be up to **1.015 m** beyond it (the rear tyre on the track side: half track 0.825 plus half width 0.190; the front would leave at 0.975 m). At a heading angle theta the front and rear tyres differ by 2.8 sin(theta) m sideways (0.29 m at 6 degrees), which only moves one of them back towards the track: the parallel value is the **smallest** limit, so using it is safe and an angled car has slightly more room |
| F5 | **new:** a speed plan can already be handed to the driver: `--plan-file` reads `{"dist": [...], "v": [...]}` and replaces the target speed on the main chain (`plan_at_`, `gtr2-drive-lap.py`); the guards after it still act | `gtr2-drive-lap.py` options and `plan_at_` | the first in-game test of a new speed plan needs no new driver code |
| F6 | **new:** the existing line optimiser (`--line-opt`, `racingline.optimise`) takes a margin (`--line-opt-margin`, default 1.2 m inside the white lines) and the structure limits (`--line-obstacles`) | `gtr2-drive-lap.py`, `racingline.py` | an offline bound on the path gain can be had with zero new code by running it with a margin of -0.9 m (beyond the line) and comparing lap estimates |
| F7 | **new:** the player profile on disk has `Antilock Brakes="2"` and `Speed Sensitive Steering="0.1"`; `gtr2-lap-check.py` sets `Speed Sensitive Steering`, `Steer Ratio Speed`, `Steering Help`, `Brake Help`, `Stability Control`, `Traction Control`, `Auto Clutch` and `Difficulty Type` for a run, but **`Antilock Brakes` is not in its list** | the profile `.PLR`, `gtr2-lap-check.py` lines 52 to 64 | whether ABS is on in our runs is **unknown** (Simulation difficulty may force it off). It matters for the braking work and for the "no aids" rule; checked first (WP0) |
| F8 | The driver is one `main()` of about 2100 lines; steering is chosen by the follower dispatch (about line 1455), the target speed at about 1575 to 1594, and `horizon` overrides steering at about 2089 via `Shadow.steer_at` | `gtr2-drive-lap.py` | three hooks, one adapter object |
| F9 | The venv: Python 3.15.2, numpy 2.5.4, numba 0.68.1; no scipy, no CasADi | `pip list` | stage A in numpy and numba; stage B optional |
| F10 | `horizon`'s learning memory stores remembered pedals; sequences are built by `gtr2-explore.py --learn-trial` with the horizon flags written into the code | `gtr2-explore.py`, `gtr2-drive-lap.py --horizon-learn` | `optimum` needs its own outcome memory and a switch in the explorer |

Unknown until checked: F7; the surface map beyond the lines; the game's own cut detection in private practice; 100 Hz timer jitter with the new loop.

## 2. Principles of this plan

1. **Cheapest falsification first.** Each work package ends in a number that can stop the program. The first three packages cost hours, not weeks.
2. **Reuse before writing.** `limits`, `usable`, `hitgeom`, `cargears`, `inputs`, `follower.steer_gain`, `horizon/planner`, `plant`, `grip`, `fulllog`,
   `shadow` and the `--plan-file` hook are used as they are; nothing is copied into the new package.
3. **One new variable per game session.** Path, speed plan, steering law and pedal law enter the game one at a time.
4. **The driver keeps working.** `designed` and `horizon` keep their code paths and defaults; `optimum` attaches through flags and an adapter, so a
   failed experiment is removed by dropping a flag.
5. **Everything is decided before it is measured.** Each package states its pass rule and run count before it runs (the lesson of the horizon plan's
   step 4).

## 3. Work packages

Size: S up to a day, M a few days, L about a week. "Game" lists in-game sessions; every session runs through `scripts\gtr2-launch.ps1`, logs live and
stops at the first off-track unless stated.

### WP0, settings and audit (S, no game except one read of the options page if needed)

- Find out whether ABS is on in our runs (F7): read what `Difficulty Type 2` does to `Antilock Brakes` in the game's own files, or log the game's brake
  input against our command at a locking brake in an existing full log (ABS shows as the game's brake pulsing under a steady command). If it is on,
  it is an aid: stop and report to the user before anything else (it changes every braking number in the repository), propose adding the key to
  `gtr2-lap-check.py`'s list.
- `scripts/gtr2-optimum-audit.py --mode quick`: every car key the car book uses, the `*Range` readings, the profile's aid keys, the dependency probe
  (CasADi, scipy, OSQP wheels for this Python, nothing installed).
- Output: a table in this file. Commit `improve:` (script), `docs:` (result).

### WP1, zero-code bound (S, offline)

- Run `racingline.optimise` (through a small script or the existing offline entry point) at margins 1.2 (today), 0.0 and -0.9 m with `--line-obstacles`,
  and report `racingline.lap_time` for each, plus the minimum radius per 100 m.
- Pass rule (set now): the -0.9 m line is at least 1.5 s faster than the 1.2 m line by the optimiser's own estimate. A smaller gain means the existing
  optimiser's simple speed model does not see it, **or** there is none: WP2 decides between them. This package never stops the program on its own.
- Output: numbers in this file. Commit `docs:`.

### WP2, tracer bullet (M, offline)

New: `scripts/gtr2_driving/optimum/__init__.py`, `qp.py`, `corridor.py` (v1), `trajectory.py` (stage A, v1), `scripts/gtr2-optimum-plan.py`,
`scripts/test_optimum.py`.

- `corridor.py` v1: per metre the left and right limit of the car's centre = boundary line (`limits.Boundaries`, the judge's own lines) plus the F4
  overhang, cut by structures (`usable.py`), minus a margin parameter. A post-check runs the exact judge (`car_wheels` plus `Boundaries.side`) on a
  path at its own heading and reports every metre where all four tyres would be beyond.
- `qp.py`: minimum-curvature offsets as a banded quadratic programme with box limits, solved by ADMM in numpy (numba for the inner loop), checked
  against a dense active-set solve on small problems.
- `trajectory.solve_a` v1: alternate (a) the speed profile from `horizon/planner.py` on the current path and (b) a curvature update weighted by where
  speed is lost, five rounds.
- Report: lap estimate, minimum radius per 100 m against the AI table of the design (63, 58, 30, 56, 62, 39, 41 m), section times per 250 m; and the
  **control**: `designed`'s recorded path (`horizon_path.npz`) through the same planner, so both numbers use one speed model.
- Pass rule (set now): at margin 1.0 m the prediction is at least 2.0 s under the control, and at least four of the seven slow corners reach 80 percent
  of the AI radius. Fail: record, stop, re-diagnose with the user (design section 9).
- Tests (`test_optimum.py --mode quick`): circle (offset zero), stadium (known radius), a synthetic chicane (the straight line through it when the
  corridor allows), corridor containment, the QP against the dense solve, determinism.

### WP3, first in-game look at the speed (S, game: one 3-lap session)

- With F5, write the WP2 speed profile scaled to 0.85 along **`designed`'s own line** as a `--plan-file` and drive `designed` with it. This tests the
  speed model on the path the car already holds, separately from the new path.
- Pass rule: clean, and the lap within 1.0 s of the planner's prediction for that line at that scale. A large miss says the stand-in speed model is
  wrong where it matters; WP4 (car book) is then the priority.
- Stop: first off-track or 3 flying laps.

### WP4, car book (L, offline)

New: `optimum/carbook.py`, `scripts/gtr2-optimum-check.py --carbook`.

- Reads F1 and F2 byte-safely; tyre force from the tabulated curves with load sensitivity, peak slip by load, speed, camber, temperature and pressure
  factors; aero from the wing and body keys at the session's settings; brakes (torque, bias, pressure) and engine (via `cargears.load`); quasi-steady
  load transfer; g-g-v per speed per axle.
- Checks on held-out logged sessions: rear R^2 at least 0.95, front at least 0.90 (fitted model 0.975 and 0.829), load against speed within 3
  percent, logged 99.5th percentile of combined acceleration per speed band inside the envelope and the envelope at most 15 percent above it,
  full-throttle acceleration within 5 percent. Failure: tyres from the fitted model, the rest from the car book (design section 9, row 1).
- Then WP2 is re-run with the car book: the prediction moves by how much, and why, is written down.

### WP5, corridor v2 (M, offline; at most one exploration session)

- Surface class beyond each line from the track meshes and the logged per-wheel ground names; walls from `hitgeom`; margin per 20 m segment as a
  function of measured lateral-error spread (start 1.0 m).
- Checks: every recorded clean-lap position inside; every recorded off-track at or beyond the limit; a width report per 100 m against today's
  optimiser corridor and the AIW widths.

### WP6, trajectory stage A final (M, offline)

- The two-step method on the car book and corridor v2; output per metre: offset, position, heading, curvature, speed, ax, ay, sideslip, steering and
  pedal feedforward, gear; speed scale per segment.
- Sensitivity: grip minus 5 percent, delay plus 50 ms, margin 0.6 to 1.4 m. Pass rule: the full-scale prediction under 1:52.0; otherwise stop and
  re-diagnose (design section 9, row 3). Solve time recorded (it must finish inside an out lap, about two minutes, in a worker process).

### WP7, tracker and pedal law offline (M)

New: `optimum/tracker.py` (numba, plain reference, loud fallback), `optimum/longitudinal.py`, `optimum/envelope.py`; closed loop in
`gtr2-optimum-check.py` against `horizon/plant.py` and against the car book, through `inputs.RackModel` and the human steering rate.

- Steering: feedforward from the handling diagram at a preview of v x tau (tau re-fitted, 0.27 to 0.35 s earlier), lookahead feedback (lateral error
  plus lookahead x heading error, sideslip in the heading term), yaw damping; command through `follower.steer_gain`.
- Pass rule at scale 0.95 with disturbed grip and delay: lateral error RMS at most 0.3 m, maximum 0.8 m; feedforward at least 70 percent of the
  steering; achieved deceleration at least 90 percent of planned.

### WP8, adapter and driver hooks (M, offline, then one shadow session)

New: `optimum/adapter.py`; options in `gtr2-drive-lap.py`: `--follower optimum`, `--optimum-shadow`, `--optimum-scale`, `--optimum-pedals`,
`--optimum-learn NAME`, `--optimum-trial NAME`; entries in `driving_models.json`.

- Hooks only: steering (beside the `horizon` override), target speed (beside `plan_at_`), hand-back reason; the solver in a worker process started at
  session start; `designed` drives the out lap and whenever the plan is not ready or the envelope trips.
- Game, one session (`--optimum-shadow`, 3 laps): loop period at 100 Hz (median, 99th, maximum), plan ready inside the out lap, lag re-measured,
  feedforward against the steering the car needed.

### WP9, drives (game)

| Stage | Flags | Sessions | Pass rule (set now) |
|---|---|---|---|
| 9a | `--follower optimum --optimum-scale 0.85` (steering and target speed; `designed`'s pedals) | 1 to 3 learning sessions | 10 of 10 clean flying laps; lateral error RMS at most 0.4 m; realised-offset slope at least 0.9; M1 under 1:55.0 |
| 9b | add `--optimum-pedals` | 1 to 3 | 10 of 10 clean; approach deceleration at least 90 percent of planned; not slower than 9a by more than 0.5 s |
| 9c | scale 0.90, 0.95, 1.0 per segment, raised only where grip use and tracking allow | 6 to 12 | each rung clean; lap within 0.5 s of prediction; M2 under 1:52.6 |

A failure in 9a at the tracking gate: try `horizon`'s controller as the tracker on the same trajectory before changing the plan (design section 9).
Off-tracks that cluster at one place: attribution first, never a speed zone for that place.

### WP10, sequences and memory (M, game: three sequences)

- `optimum/learn.py`: per 20 m segment, grip scale (delivered force against the car book), tracking spread (margin), response error (model
  correction), braking scale; the trajectory is re-solved between laps in the worker.
- `gtr2-explore.py --seq-driver horizon|optimum` (default unchanged).
- Pass rule (the user's): all trials clean; mean of laps 2 to 6 at least 0.1 s under the same-queue base; M3 at 1:50.8. Judged over three sequences.

### WP11, refinement and promotion (game)

Braking execution, exit throttle, tyre temperature towards 90 C (M4 at 1:48.5), then paired queues with `gtr2-paired.py` against `designed` and
`horizon`, equal sessions per arm, every failure counted. Until it passes, `designed` stays the base and `horizon` the challenger.

## 4. Critical path and decision points

```
WP0 -> WP1 -> WP2 ==(D1: path gain?)==> WP3 ==(D2: speed model right?)==> WP4 -> WP5 -> WP6 ==(D3: under 1:52?)==> WP7 -> WP8 -> WP9 -> WP10 -> WP11
```

| Decision | After | Stops the program when |
|---|---|---|
| D0 | WP0 | ABS is found on: the user decides before any braking work |
| D1 | WP2 | the tracer predicts under 2.0 s gain over the control |
| D2 | WP3 | the speed model misses the driven lap by more than 1.0 s (not a stop: WP4 first, then retest) |
| D3 | WP6 | the full-scale prediction is not under 1:52.0 |
| D4 | WP9a | tracking cannot hold 0.4 m RMS at 0.85 even with `horizon` as the tracker |

Offline work to D1 is about a week; to D3 about four weeks; the first game session that drives a new path (WP9a) comes after WP8.

## 5. Files

| Path | Package | Kind |
|---|---|---|
| `scripts/gtr2_driving/optimum/__init__.py`, `qp.py`, `corridor.py`, `trajectory.py` | WP2, WP5, WP6 | new |
| `scripts/gtr2_driving/optimum/carbook.py` | WP4 | new |
| `scripts/gtr2_driving/optimum/tracker.py`, `longitudinal.py`, `envelope.py` | WP7 | new |
| `scripts/gtr2_driving/optimum/adapter.py`, `learn.py` | WP8, WP10 | new |
| `scripts/gtr2-optimum-audit.py`, `gtr2-optimum-plan.py`, `gtr2-optimum-check.py`, `test_optimum.py` | WP0, WP2, WP4, WP7 | new, each with `--mode`, header, README line |
| `scripts/gtr2-drive-lap.py` (CRLF) | WP8 | hooks and options only |
| `scripts/gtr2-explore.py` | WP10 | `--seq-driver` |
| `scripts/driving_models.json` | WP8 | `optimum`, `optimum-085`, ... |
| `scripts/gtr2-lap-check.py` | WP0, only with the user's yes | `Antilock Brakes` in the aid list if F7 shows it on |
| docs: this file, `docs/session-handoff.md`, `CAPABILITIES.md`, `FEATURES.md`, `DEPENDENCIES.md`, `knowledge/` | every package | results, failures included |

## 6. Tests

`scripts/test_optimum.py`: `--mode quick` (under 60 s) runs the readers on the real files (skipped, with a message, without the game folder), the QP
against the dense solve, corridor containment and the exact-judge post-check, the circle, stadium and chicane cases, tracker step response, plain
against compiled; `--mode normal` adds the held-out car book fit, the closed loop at 0.95 with disturbances and a fixed-seed determinism check;
`--mode full` only on the user's request. After any edit to shared code: `test_horizon.py --mode quick`, `test_limits.py`, `test_nav_guards.py` when
navigation files are touched.

## 7. Game sessions and time

About 1 (WP3) + 1 (WP8) + 2 to 18 (WP9) + 6 (WP10) + 16 or more (WP11): 26 to 45 sessions if nothing fails. Each has its stop condition and pass rule
written before it runs; no rerun for a better number.

## 8. Rules (from `CLAUDE.md` and memory, applied to this work)

Simulation mode with no aids; human-like input models unchanged; track limits by geometry only; never the AI's path as a path; no per-place constants
or speed zones (estimate live); no stored maps between events (the trajectory is recomputed each session from geometry and the event's memory);
outcome memory only; private practice, learning and trial sessions as set on 2026-12-07; real-time logs and stop conditions; lap times m:ss.s,
temperatures Celsius; read `docs/editing-files.md` before editing; commit each completed package with the right prefix, regenerate `CHANGES.md`,
keep `FEATURES.md`, `CAPABILITIES.md`, `DEPENDENCIES.md` in step; never push without the user's new request, never ask.

## 9. Differences from plan A (`docs/optimum-implementation-plan.md`)

| Point | Plan A | Plan B |
|---|---|---|
| ABS setting | not noticed | checked first (F7, D0) |
| First evidence | a new tracer bullet | the existing optimiser at a negative margin first (WP1, zero new code), then the tracer |
| Speed model in the game | only with the new path | tested alone on `designed`'s line through the existing `--plan-file` (WP3) |
| Overhang | about 1 m; said a heading angle makes it smaller (wrong, corrected in plan A on 2026-12-08) | 1.015 m from the meshes, the rear track-side tyre is the last to leave; a heading angle only adds room |
| Structure | steps 0 to 10 following the design | work packages with decision points D0 to D4 |
| Session estimate | 40 to 60 | 26 to 45 |

Both plans keep the design's gates, kill rules and decisions (section 10 of the design: the defaults).
