# `optimum`, implementation plan (2026-12-08)

> **Superseded on 2026-12-09 by plan G** (`docs/optimum-implementation-plan-7.md`), which merges plans A to F and is the plan to execute. This file is kept as the record of how the plan developed; do not execute it.

Status: **plan, nothing built or run.** The design is `docs/fourth-model-plan.md` (revision 1, supplied by the user; kept unchanged). This file
says how to build it in this repository: what was checked against the code and the game's car files, the order of work, the files and
their interfaces, the tests, every game session with its stop condition, and the decisions taken for the user. Where this file and the
design differ, this file says why (section 2).

Reading order for a new session: `docs/session-handoff.md` ("Now"), the design (sections 1 to 7), this file, then the files named in the
task being done. Rules that apply to every task are in section 10.

## 1. Checked against the repository and the car files (2026-12-08, read only)

Facts (read from the files named):

| Subject | What is there | Consequence |
|---|---|---|
| Car | MC12 files in the game folder under `GameData/Teams/GT/Maserati MC12 Teams/`: `MC12_Pirelli.hdc`, `MC12_V12.eng`, `MC12.grb`, `MC12.sp`, `MC12_damage.dmg`; the `.hdc` names `TireBrand=Pirelli_GTSET2` (so `Pirelli_GTSET2.tyr`, not `Pirelli_GT.tyr`), compound setting 0 = Soft on both axles | step 0 of the design is mostly done; the car book reads these exact files |
| `.hdc` | `Mass=1250` (the model uses 1274 measured with fuel), `CGHeight=0.245`, `CGRearRange` setting 0 = 0.57 rear (the model's `REAR_SHARE`), inertia `(1121, 1230, 255)`, wing and body aero keys (`FWLiftParams`, `RWLiftParams`, `BodyDragBase`, `DiffuserBase`, ...), `BrakeTorque=3650` per wheel, `RearBrakeRange/Setting`, `BrakePressureRange/Setting`, differential keys, `SteerLockRange/Setting`, `[CONTROLS]` traction control and ABS keys | car book inputs exist; setting indexes need the `(min, step, count)` reading of the `*Range` keys (inferred, to confirm against the garage) |
| `.tyr` | not only parameters: three tabulated slip curves (`Lateral`, `Braking`, `Accel`, step 0.009, normalised to a peak of 1.0 at the 12th entry), per compound and per axle `DryLatLong`, `Radius`, `Width`, `LoadSens`, `LatPeak`, `LongPeak`, `SpeedEffects`, `CamberLatLong`, `Temperatures=(90, 20)` (optimum, cold start, Celsius), pressure and heat keys | the tyre law needs no reconstruction of the curve shape; the fit only has to correct scale, load and temperature effects. The design's section 6.1 is more pessimistic than the files |
| `AIGripMult` | Soft in `Pirelli_GTSET2.tyr`: 0.97 front, 1.05 rear (the first block of each compound is the front, the second the rear; `Pirelli_GT.tyr` has 1.01 in the front block) | the AI's tyre multiplier is roughly neutral over both axles (rear 5 percent up, front 3 percent down), which supports the design's reading that the AI gap is radius, not grip; to be re-measured in step 1, not relied on |
| `.eng` | `RPMTorque=(rpm, engine braking torque, torque)` rows to 9500 rpm, `RevLimitRange=(7200, 100, 7)` with setting 2 (7400 rpm by the same reading `cargears.py` uses), `WheelDrive=REAR`, shift delays and clutch times | `cargears.load()` already returns torque curve, gears and limit; the car book extends it, it does not replace it |
| Code that exists | `limits.py` (`car_wheels`, `Boundaries.side`: the exact judge), `usable.py` and `hitgeom.py` (structures inside the road width), `trackmap.py` (AIW), `cargears.py`, `inputs.py` (`RackModel`, `Follower`), `follower.G_TABLE` (command to wheel angle by speed), `horizon/model.py` (single-track car, 1274 kg, fitted), `horizon/planner.py` (quasi-steady speed profile, forward and backward pass), `horizon/plant.py` (the car model as a stand-in game, 100 Hz), `horizon/grip.py` (attribution), `horizon/choose.py` (per 250 m arbitration), `horizon/shadow.py` and `shadow_worker.py` (packet pipe to a worker process), `horizon/fulllog.py` (per-wheel load, lateral force, grip, temperature, surface at the loop rate) | most of the infrastructure exists; the new code is the trajectory solver, the car book, the corridor and the tracker |
| Driver | `gtr2-drive-lap.py` is one `main()` of about 2100 lines; the target speed is `plan_at_(dist)` or `corner_v`, then the guards (lines about 1575 to 1594); the steering comes from the follower dispatch (about 1455 to 1480); `horizon` overrides it at about 2089 through `Shadow.steer_at`, writing `shared["steer"]`, `shared["duty"]`, `shared["brake"]` | `optimum` plugs in at the same three places through one adapter object; no new logic goes into `main()` beyond the hooks |
| Environment | the venv has Python 3.15.2, numpy 2.5.4, numba 0.68.1, llvmlite, pillow, mss, capstone, pefile; no scipy, no CasADi, no cvxpy. A wheel of CasADi for this Python was **not** verified (the check was not completed) | stage A must work with numpy and numba only (own QP solver); stage B is optional behind a dependency probe in step 0 |
| Sequences | `gtr2-explore.py --kind none --control --offtracks 1 --learn-trial 6 --run` builds the learning session and the trial session, with the horizon flags hard-coded (`--horizon-learn/--horizon-trial`, `sequence_memory.npz`); `horizon`'s memory stores the remembered **pedals** of the fastest lap | `optimum` needs its own memory (outcomes only, design principle 5) and a `--seq-driver` switch in the explorer; the sequence rules stay as the user set them |

Not checked and still unknown (steps below close them): whether the profile has auto-blip and auto-clutch on; the surface material map of
the track meshes; whether the game itself invalidates a lap for cutting in private practice; the Windows timer jitter at 100 Hz under the
new loop; whether CasADi has a wheel for this Python.

## 2. Where this plan departs from the design, and why

1. **Tracer bullet first (new step T, before the car book).** The design's whole case rests on one claim: a minimum-time path through the full
   corridor is several seconds faster than the present line. That can be tested offline with parts that exist today: the exact judge for the
   corridor (`limits.Boundaries`), a minimum-curvature path, and `horizon/planner.py` for the speed. If that predicts no gain, the plan stops
   after about a week of work instead of after the car book (design section 9, "Step 3 predicts no gain"). The car book then replaces the
   stand-in envelope and the result is compared with the tracer's.
2. **Pedals in two stages.** The design's first drive (step 6) has `optimum` command steering and pedals. Here step 6a gives `optimum` the
   steering and the **target speed** only; `designed`'s pedal logic (gears, clutch, rack models, braking learning) executes it, as the `horizon`
   regime already does. Step 6b replaces the pedal law (feedforward braking and throttle). One variable changes per session, and a failure
   points at the path or at the pedals, not at both.
3. **The corridor depends on heading.** "All four tyres wholly beyond the same line" is judged tyre by tyre, so the lap stays legal while
   any tyre still touches the line. Parallel to the line the centre may be up to 1.015 m beyond it (the rear track-side tyre leaves last;
   wheel meshes, plan B section 1). With the car at an angle the front and rear tyres sit about 0.29 m apart sideways at 6 degrees, which
   moves one of them back towards the track: the parallel value is the smallest limit and is safe. (Corrected 2026-12-08: the first
   version said an angle makes the limit smaller.) The corridor uses the parallel value and **every candidate path is still checked with
   the exact judge** (`car_wheels` plus `Boundaries.side`) at its planned heading.
4. **Own convex solver, no new dependency for stage A.** The minimum-curvature update is a quadratic programme with a banded Hessian and
   box limits. A projected or ADMM solver in numpy and numba (about 150 lines, checked against a dense active-set solve on small cases) avoids
   a dependency on a Python that may not have wheels. CasADi stays optional for stage B.
5. **Stage B only if stage A leaves a measured gap.** The published two-step method already reached professional pace; stage B is built only
   if, after step 8, the section times show losses attributable to the quasi-steady model (entry rotation, combined slip), and only if the probe
   in step 0 finds a solver.
6. **The solve hides in the out lap.** Stage A takes seconds to minutes in Python; the out lap lasts about two minutes. The trajectory is
   solved in a separate process from the start of the session; if it is not ready at the start of the first flying lap, `designed` keeps
   driving (logged), never a half-solved plan.
7. **Scope is Imola, Maserati MC12, dry, Simulation mode** (the standing roadmap). Every module takes the car key and the track as inputs, but
   nothing else is promised or tested.

## 3. Order of work and dependencies

```
step 0  audit + probes ----------------------------------------------+
step T  tracer bullet (corridor, min-curvature path, stand-in speed) -+--> go / stop on the path hypothesis
step 1  car book  (needs 0)                 step 2  corridor proper (needs 0, T)
            \                                   /
             step 3  trajectory A (needs 1, 2) --> go / stop on the lap estimate
                         |
        step 4  tracker + pedal laws, offline closed loop (needs 1, 3)
                         |
        step 5  shadow session (game)           [early check with horizon here, optional]
                         |
        step 6a steering + target speed at scale 0.85 (game)  -->  6b pedal law (game)
                         |
        step 7  speed ladder (game)  -->  step 8  learning and trial sequences (game)
                         |
        step 9  refinements (game)  -->  step 10  promotion (paired queues)
```

Steps 0 to 4 need no game. Steps 1 and 2 are independent of each other and could be built in either order; the tracer (T) uses a stand-in
for both. The first game session is step 5. Size is given as S (a day or less of work), M (a few days), L (about a week); it is a guide to
order, not a promise.

## 4. Modules, interfaces and data contracts

New package `scripts/gtr2_driving/optimum/` (own `__init__.py`, numpy and numba only, standard library for readers). Follower plug-in
`--follower optimum` and the options below in `scripts/gtr2-drive-lap.py`; registry entries in `scripts/driving_models.json`.

| Module | Public API (arguments in SI, lap distance in metres, offsets positive to the right as `Track.lateral`) | Notes |
|---|---|---|
| `carbook.py` | `load(car_key) -> CarBook`; `CarBook.tyre_force(axle, slip, load, temp, speed)`; `.loads(speed, ay, ax)`; `.ggv(speed) -> (ax_max, ax_min, ay_max)` per axle and combined; `.drag_power(speed)`; `.handling(speed) -> understeer gradient`; `.brake_decel(speed)`; `.engine_accel(speed, gear)` | reads `.hdc`, `.tyr`, `.eng`, `.grb` as bytes (`latin1`, CRLF) the way `cargears.py` does; never writes; reports which keys it used |
| `corridor.py` | `build(track, car_key, margin_fn) -> Corridor(dist, left, right, source)`; `Corridor.check(path) -> list of violations` (the exact judge) | `left/right` are the limits for the car's centre per metre; `source` says per metre whether the limit is the judge line plus overhang, the paved edge, or a structure |
| `trajectory.py` | `solve_a(corridor, carbook, scale=1.0, iterations=5) -> Trajectory`; `solve_b(...)` optional | `Trajectory` arrays per metre: `offset, x, z, heading, curvature, v, ax, ay, beta, steer_ff, pedal_ff, gear`; also `lap_time` and `section_times(250)` |
| `qp.py` | `min_curvature(ref_path, left, right, weights) -> offsets` | the own solver (section 2, item 4); a pure function, tested against a dense solve |
| `tracker.py` | `Tracker(traj, carbook, tau, gains).step(state, now) -> steer_command` (numba) | feedforward at preview `v x tau` through `follower.steer_gain`, lookahead feedback, yaw damping; constants only where measured (section 8) |
| `longitudinal.py` | `PedalLaw(traj, carbook).step(state, now) -> (throttle, brake, gear_request)` | step 6b; threshold braking, slip governors, gear and blip plan |
| `envelope.py` | `Envelope(carbook).check(state) -> ok / reason` | sideslip and yaw-rate limits; reasons are logged |
| `learn.py` | `Memory` (per 20 m segment: grip scale, tracking spread, response error, braking scale); `update(lap_log)`; `to_scales()` | outcomes only; held in memory and in the sequence's file, expired by the explorer when the sequence ends |
| `adapter.py` | `Optimum(args, car_key, track).feed(t, tel, shared)`; `.steer_at(now)`; `.target_speed(dist)`; `.hand_back_reason()` | the only thing `main()` talks to; starts the solver process; mirrors `horizon.shadow.Shadow` |

Scripts (each with a header, `--mode quick|normal|full`, an entry in `scripts/README.md`):
`scripts/gtr2-optimum-plan.py` (builds and reports a trajectory offline), `scripts/gtr2-optimum-check.py` (closed loop against the car book and
against `horizon/plant.py`, grip and delay disturbed), `scripts/test_optimum.py` (offline unit and property tests, no game).

Logging (design section 8 plus the standing rule of real-time logs): the adapter writes `runs/optimum_<stamp>.csv` with one row per loop
(planned and actual offset, speed, lateral error, feedforward share, planned and achieved acceleration, hand-back reason) and one line per
event to `events_live.log`, flushed at least once a second; `live_status.json` carries the lap, the section and the last hand-back.

## 5. Steps, with work, tests, gates and commits

A failed gate stops the work at that step and is recorded, with its cause, in `docs/session-handoff.md` and the step's section here. A gate
number marked * is a proposal; the user may change it, and the change is recorded before the test, never after.

### Step 0: audit and probes (S, no game)

Work:
- Script `scripts/gtr2-optimum-audit.py` (`--mode quick`): prints, from the MC12 files, every key section 1 relies on and the `*Range` readings;
  prints the profile's auto-blip and auto-clutch settings (read only); lists the track's surface material names from the meshes
  (`gmt.py`, `mas.py`) and the ground names seen in the logs (`fulllog` column `*_surface`).
- Dependency probe: whether CasADi, scipy or OSQP install for this Python (`pip download --only-binary=:all:` into a scratch folder, nothing
  installed). Result decides stage B (section 2, item 5); record it in `DEPENDENCIES.md` as "probed" with the date.
- Decide the unknowns in the design's section 10 from the defaults (section 11 here).

Gate: the audit runs, every key found or its absence reported. Commit: `docs:` for the findings, `improve:` for the script.

### Step T: tracer bullet (M, offline)

Question: does a full-width minimum-curvature path with a stand-in speed profile predict a lap clearly under today's?
Work:
- `qp.py` and a first `corridor.py` (straight-ahead overhang from `car_wheels`, structures from `usable.py`, margin a single parameter, 1.0 m).
- `trajectory.solve_a` with the stand-in envelope from `horizon/planner.py` (its two axle curves and the 1274 kg model).
- `scripts/gtr2-optimum-plan.py` reports: predicted lap time, minimum radius per 100 m next to the AI table in the design (section 3.1: 63, 58, 30,
  56, 62, 39, 41 m), section times per 250 m, and the same numbers for `designed`'s own recorded path through the same planner (the control, so the
  comparison does not mix two speed models).
Tests (`test_optimum.py`, quick): circle and stadium with known optimum radius; the path never leaves the corridor; the QP agrees with a dense
solve; determinism.
Gate*: the predicted lap with the corridor margin at 1.0 m is at least 2.0 s* under the control path with the **same** speed model, and at least
60 percent* of the slow-corner minimum radii reach 80 percent* of the AI's. If not, record it and stop (design section 9, rows 2 and 3);
re-budget before building anything else.
Commit: `improve:` (new package files, script, tests); `docs:` for the result.

### Step 1: car book (L, offline)

Work: `carbook.py` per the interface in section 4. Tyre force from the `.tyr` curves with load sensitivity, peak slip by load, speed effect,
camber, temperature and pressure factors; aero from the `.hdc` coefficients at the session's wing settings (read from the garage or profile, not
assumed); brakes and engine from their keys; g-g-v per speed by quasi-steady load transfer. Then `scripts/gtr2-optimum-check.py --carbook` compares
it with the logs (the design counts 716 signal files; wheel forces and loads at the loop rate are in the full logs) on **held-out sessions**.
Gate (design step 1): rear axle force against slip and load R^2 at least 0.95*, front 0.90* (the fitted model: 0.975 and 0.829); load against
speed within 3 percent*; the 99.5th percentile of logged combined acceleration per speed band inside the envelope and the envelope at most 15
percent* above where the logs reach the limit; full-throttle acceleration within 5 percent* of logged exits. Failure: the design's section 9
row 1 (use the fitted model for the tyres, the car book for aero, brakes and engine) and say so.
Tests: key-by-key reader tests against the real files (skipped with a message when the game folder is missing); a synthetic load-transfer
case with an analytic answer; the compiled and plain paths agree.

### Step 2: corridor proper (M, offline; one exploration session only if the surface map has gaps)

Work: surface type per metre beyond each line from the track meshes and logged ground names (drivable: kerb, paint, paved run-off; not
drivable: grass, gravel, barrier); walls from `hitgeom.WallIndex`; the heading-dependent overhang (section 2, item 3) as a post-check; margin
per segment as a function (initially 1.0 m, later from measured spread); a report per 100 m of the width against the optimiser's corridor (the
current 1.2 to 1.6 m inside the lines) and against the AIW widths.
Gate (design step 2): every logged clean-lap position inside; every logged grass or off-track event at or beyond the limit; the width report
written; the AI's minimum radii fit inside it (aggregates only, the AI path is never used). If the corridor is no wider than the optimiser's
(design section 9, row 2) the path hypothesis is weakened: re-budget before step 3.
Tests: positions of recorded clean laps all pass `Corridor.check`; recorded off-track events fail it; surface classes on a few known places
(the 1156 m run-off, the 3126 m kerb block).

### Step 3: trajectory, stage A (M, offline), then stage B only if justified

Work: `solve_a` on the car book and the corridor: forward-backward speed pass on the g-g-v, convex update of the path, five iterations (the
published method; its time per iteration is measured here and recorded). Speed scale per segment (0.85 to 1.0) for the ladder. Sensitivity
runs in `gtr2-optimum-plan.py`: grip minus 5 percent*, delay plus 50 ms*, margin 0.6 to 1.4 m.
Gate (design step 3): lap estimate, radii and section times reported; with grip minus 5 percent and 50 ms more delay the offline closed loop
(step 4's tool) leaves no corridor; the predicted lap at full scale under 1:52.0*; if not, the budget in the design's section 4 is wrong: stop and
re-diagnose (section 9, row 3).
Stage B (only after step 8, section 2 item 5): `solve_b` with CasADi if the probe allowed it, same outputs, compared section by section with A.

### Step 4: tracker and pedal laws, offline closed loop (M)

Work: `tracker.py` (numba, `use_numba` switch, the plain path as reference, loud fallback per `docs/script-conventions.md`), `longitudinal.py`,
`envelope.py`, run against `horizon/plant.py` and against the car book as the plant, through `inputs.RackModel` and `Follower` (human-like input
rules unchanged), with grip, delay and noise disturbed. Steering lag re-fitted from the logs (design 6.4 uses 0.27 to 0.35 s).
Gate (design step 4) at scale 0.95: lateral error RMS at most 0.3 m* and maximum 0.8 m*; feedforward at least 70 percent* of the steering;
achieved deceleration at least 90 percent* of planned; plain and compiled tracker agree within a tolerance (frozen costs, `check_numba` style).
Tests: step response and a stability sweep (gain over speed); no output outside -1..1 or faster than the human rate limits.

### Step 5: shadow session (game, one session)

`--follower designed --optimum-shadow`: the adapter runs beside `designed`, logs what it would command. Launch only through
`scripts\gtr2-launch.ps1`; `gtr2-explore.py --kind none --laps 3 --offtracks 1 --extra="--optimum-shadow"`. Stop condition: the first off-track
or the end of three laps. Gate: loop period steady at 100 Hz (median, 99th percentile and maximum recorded), trajectory ready within the out
lap, steering lag re-measured, feedforward steering against what the car needed explained.
Optional early check (design, between steps 3 and 6): write the stage A path and speeds in the format of `horizon_path.npz` and run
`horizon` steering-only on it (`--shadow-path`); how its pedals take the new speeds must be read from the code first (`--horizon-predict-pedal`
path in `gtr2-drive-lap.py`). A failure there says little about `optimum` and does not stop the plan.

### Step 6a: first drive, steering and target speed, scale 0.85 (game, one or two learning sessions)

`--follower optimum --optimum-scale 0.85`: `Optimum.steer_at` replaces the steering from the first flying lap (`designed` drives the out lap
and any hand-back); `Optimum.target_speed(dist)` replaces `plan_at_` at the hook near line 1593 (the guards that follow it stay). Learning
session rules: private practice, 10 clean flying laps in a row, stop at the first off-track, live logs, one flying lap per session for any
lap-time reading.
Gate (design step 6): 10 of 10 flying laps clean; lateral error RMS at most 0.4 m*; realised-offset slope at least 0.9* (pursuit 0.42); M1 if
the lap is under 1:55.0. A failure at 0.4 m: design section 9 row 4 (try `horizon`'s controller as the tracker on the same trajectory before
touching the plan).

### Step 6b: pedal law (game, one or two sessions)

`--optimum-pedals`: `longitudinal.py` replaces `designed`'s speed-error braking and throttle, keeping `designed`'s gear, clutch and rack
models. Gate: 10 of 10 clean flying laps at scale 0.85; achieved approach deceleration at least 90 percent* of planned; brake time to peak
under 0.3 s*; no lap slower than 6a by more than 0.5 s* (the pedal law must not lose what the plan gained).

### Step 7: speed ladder 0.90, 0.95, 1.0 (game, screening)

Segment by segment: a segment's scale rises only where grip use and tracking at the previous rung allow (rule from measured grip use and
lateral error, not a per-place constant). Each rung is a learning session of 10 clean laps first. Gate: each rung clean; lap time within 0.5 s*
of the prediction; M2 at under 1:52.6. A rung that fails is attributed first (grip, plan, tracking, kerb) and fixed in the model or the
corridor, never by a speed zone for that place (design section 9, last row).

### Step 8: learning and trial sequences (game, three sequences)

Add `--seq-driver horizon|optimum` to `gtr2-explore.py` (default `horizon`, so nothing changes); `optimum`'s learning session writes outcome
memory (`learn.py`), the trial session only reads it; the explorer expires it when the sequence completes or is void (a crash, GTR2 closing or
any interruption), exactly the policy of 2026-12-07. Gate (the user's rule): all trials clean and the mean of laps 2 to 6 at least 0.1 s under the
same-queue base (`designed`'s 1:57.6, or the value measured in the same queue); M3 at 1:50.8.

### Step 9: braking, exit and tyre temperature (game, screening)

Per zone achieved deceleration and its release; throttle onset after the minimum-speed point; rear slip governor; tyre temperature towards 90
Celsius (the `.tyr` optimum) from the car book's factor at 70 against 90. Gate: per-zone numbers improve without a clean-lap loss; M4 at
1:48.5. Setup stays out of scope unless the user opens it.

### Step 10: promotion (paired queues)

Equal sessions per arm, every failure counted, `gtr2-paired.py` with `optimum` against `designed` and `horizon` (registry entries in
`driving_models.json`). Pass: as reliable as both and faster. Until then `designed` stays the production base and `horizon` the challenger.

## 6. Game sessions budget (an estimate, to set expectations)

| Step | Sessions | Time (each) | Stop condition |
|---|---|---|---|
| 5 | 1 | about 6 min | first off-track, or 3 laps |
| 6a, 6b | 2 to 6 | about 14 min (10 laps) | first off-track |
| 7 | 6 to 12 | about 14 min | first off-track, or the rung's 10 laps |
| 8 | 3 sequences (6 sessions) | about 40 min per sequence | first off-track in a trial; the learning rule |
| 9 | 8 to 16 | about 8 min | first off-track |
| 10 | 2 x 8 | as above | every failure counted |

About 40 to 60 sessions if nothing fails, counted against the 151 already run. Every batch sets its pass rule and run count first and does not
rerun for a better number.

## 7. Tests and checks (what runs when)

`scripts/test_optimum.py --mode quick` (under 60 s, aim 10 s): reader tests, QP against dense solve, corridor containment, circle and stadium
optimum, tracker step response, plain against compiled. `--mode normal`: the same plus the held-out car book fit, the closed loop at scale 0.95
with disturbed grip and delay, trajectory determinism over a fixed seed. `--mode full` only on the user's request. Every run prints its mode,
duration, what ran and what was skipped (a skipped numba or missing game folder is said). `test_horizon.py --mode quick` and `test_limits.py` must
stay green after any change to shared code (`limits.py`, `inputs.py`, `follower.py`, `gtr2-drive-lap.py`).

## 8. Constants and the no-blanket-fix rule

No per-place constants. The corridor margin, the grip scale per segment, the tracker's lookahead and the speed scale per segment come from
measurements made in the event (tracking spread, delivered force against the car book, achieved acceleration). Values that must start somewhere
(margin 1.0 m, scales 0.85, tracker gains) are marked as starting points in the code and the log, and the sequence that changes them is
recorded. A tool that cannot estimate a quantity live says so and falls back to `designed`, it does not guess.

## 9. Risks and how this plan answers them

| Risk | Answer |
|---|---|
| The path hypothesis is wrong | step T tests it first, offline, at the lowest cost |
| The tyre reconstruction misses the limit | the `.tyr` curves are tabulated; step 1 has a held-out gate; fall back to the fitted model |
| The solver is slow or unavailable | own solver, solve in a separate process during the out lap, `designed` drives until the plan is ready |
| Kerbs and the overhang unsettle the car | the exact judge check on every path; margins shrink only on evidence; 6a runs at 0.85 |
| An optimiser exploits a wrong model | the speed ladder and the attribution are the guards; plan versus achieved section times logged every lap |
| Lap-to-lap spread hides small gains | the big levers come first; refinements are judged over three sequences, not trials |
| Timer jitter at 100 Hz on Windows | measured in step 5 before the tracker relies on it; the loop-rate parameter is configurable |
| Shared code regressions | `designed` and `horizon` keep their paths; hooks only; tests in section 7 after every shared edit |

## 10. Rules that apply to every task (from `CLAUDE.md`, restated)

- Read `docs/editing-files.md` before editing a file; `gtr2-drive-lap.py` is CRLF (use the Edit tool or a byte-wise script, then `git diff --stat`).
- Launch the game only through `scripts\gtr2-launch.ps1`; one GTR2 at a time; a run rewrites the profile and replays (revert with
  `git checkout -- UserData ReplayData` in the game folder).
- Every in-game session logs live and has a stop condition set before the batch; no waiting for the last record.
- Judge track limits by geometry only (all four tyres wholly beyond the same boundary line); the AI line is never a path.
- Pin new dependencies in `scripts/requirements.txt`, say in the script header what each adds, update `DEPENDENCIES.md`; compile hot code with
  numba, keep the plain version as the reference, print which path ran.
- Commit each completed change on its own (tests or policy checks passed first), subjects `highlight:`, `improve:`, `fix:`, `docs:`,
  `chore:`; regenerate `CHANGES.md` after a commit that changes a tool or a user-facing document (`scripts/changelog.py --write`, commit as
  `changelog:`); add specific paths. Keep `FEATURES.md`, `CAPABILITIES.md` and `DEPENDENCIES.md` in step. Never push without the user's new
  explicit request, and never ask for it.
- Lap times as m:ss.s; temperatures in Celsius; no names, addresses or absolute user paths in the repository.
- Record every result and rejected experiment in the docs (this file's step sections and `docs/session-handoff.md`), failures included.

## 11. Decisions taken (the design's section 10, defaults applied)

| # | Decision | Taken |
|---|---|---|
| 1 | Read the car's `.tyr`, `.hdc`, `.eng`, `.grb` | yes, read only; already done for the audit above |
| 2 | Legal overhang beyond the boundary line where the surface is drivable | yes, judged exactly as today, with the heading-dependent check |
| 3 | A trajectory computed at session start from the game's files is geometry, not stored memory | yes; derived geometry (the corridor) may be cached git-ignored like `line_cache`, the trajectory is not cached across events |
| 4 | Input-level learning of the steering feedforward | no; outcomes only |
| 5 | Setup work | out of scope |
| 6 | CasADi for stage B | optional import, decided by the step 0 probe; stage A needs none |
| 7 | Order: tracer bullet first; pedals in two stages | yes (section 2) |
| 8 | Name `optimum`; flags `--follower optimum`, `--optimum-*` | yes |

These are defaults the user may overturn; a change is recorded before the step it affects.

## 12. First tasks (what the next session does)

1. `scripts/gtr2-optimum-audit.py` and the dependency probe (step 0); record the findings in this file.
2. Package skeleton, `qp.py`, `corridor.py` v1, `test_optimum.py --mode quick` (step T), then `gtr2-optimum-plan.py` and the control run.
3. The step T gate decides whether steps 1 to 10 proceed.
